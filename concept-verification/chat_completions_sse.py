"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE. Chat
Completions SSE lifecycle.

Order 052-a: the secondary-owned half of the coordinated Chat
Completions seam.  One SSE state per upstream response.  The HTTP
handler owns read1, byte framing (ONE complete original frame,
delimiter included, per feed() call), admission, capture/delivery
timeouts, downstream writes and cancellation, and appends any
unterminated tail after the finish/drain bytes.  The adapter owns:

* per-frame classification on the SHARED strict chat-wire primitives
  from chat_completion (one parser, one renderer, one choice-level
  logprobs stripper - never replicated here);
* the early projections: upstream reasoning streams as it arrives,
  including the mixed reasoning/content frames - a reasoning-only
  projection is written immediately and the matching residual omits
  the emitted reasoning, so it is never replayed; the projection
  carries no choice-level 'finish_reason' and no chunk-level
  'usage', so terminal fields are never repeated before the
  residual;
* the deferred records (content frames, usage-only frames, the
  finish frame, [DONE]) - usage-only frames are never forwarded
  early, keeping the wire order content -> stop -> usage -> [DONE];
* the completion/repair proof at finish(): the repair callable runs
  only after a valid one-choice 'stop' finish and [DONE] sequence
  with a nonempty assembled answer - and only because the handler
  checked its cancellation scope before the call;
* the no-repair drain() for the capture-cap fallback.

Eligibility failure at any point - malformed framing or a
repair-ineligible stream (multiple choices, tool calls, a non-'stop'
finish, content after the stop finish, an explicit non-assistant
role, nonempty delta annotations, an empty answer, an incomplete
sequence) - is one-way: every still-unsent original answer field is
preserved and the stream
becomes raw passthrough with zero review calls.  R3 choice-level token
logprobs are removed by presence at parseable choice positions in
every mode, independently of eligibility.  Changed frames are
re-encoded structurally with the shared renderer (compact separators,
original key order, lone-surrogate fallback); untouched frames keep
their raw bytes.  The details hook (when given) is consumed exactly
once - with or without an accepted edit - and the extension rides the
finish frame's chunk object (the actual choice index, logical content
index zero).

No transport, no socket, no reviewer of its own: the repair callable
and the details hook are passed to finish() by the handler.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import chat_completion
import repair_details

RepairFn = Callable[[str], str]
DetailsHook = Callable[[str, str, int | None, int | None], dict[str, object]]
DisplayHook = Callable[
    [str, dict[str, object]], tuple[str, dict[str, object]]
]

_CHUNK_OBJECT = "chat.completion.chunk"
_CONTENT_KEY = "content"
_REASONING_KEYS = ("reasoning", "reasoning_content")
_TOOL_MARKERS = ("tool_calls", "function_call")

_PENDING = "pending"
_PASSTHROUGH = "passthrough"
_TERMINAL = "terminal"


@dataclass
class _Held:
    raw: bytes
    chunk: dict[str, object]
    done: bool
    logprobs_removed: bool
    split: bool
    content: str | None
    finish: bool


def _render(chunk: dict[str, object]) -> bytes:
    return chat_completion.render_chunk_frame(chunk, False).encode("utf-8")


def _emit(chunk: dict[str, object], removed: bool, raw: bytes) -> bytes:
    if removed:
        return _render(chunk)
    return raw


def _passthrough_frame(frame: bytes) -> bytes:
    """R3-aware raw passthrough of one frame (every non-pending mode)."""
    try:
        text = frame.decode("utf-8")
    except UnicodeDecodeError:
        return frame
    if text.endswith("\r\n\r\n"):
        block = text[:-4]
    elif text.endswith("\n\n"):
        block = text[:-2]
    else:
        return frame
    try:
        chunk, done = chat_completion.parse_chunk_frame(block)
    except (ValueError, OverflowError):
        return frame
    if done or chunk is None:
        return frame
    if chat_completion.strip_chunk_logprobs(chunk):
        return _render(chunk)
    return frame


class ChatSSEState:
    """One chat.completion SSE response: feed complete frames, finish
    (or drain) at the end of the upstream body."""

    def __init__(self) -> None:
        self._state = _PENDING
        self._held: list[_Held] = []
        self._content: list[str] = []
        self._id: str | None = None
        self._finish_seen = False
        self._saw_done = False

    def feed(self, frame: bytes) -> bytes:
        """Classify ONE complete original frame (delimiter included)
        and return the early frame bytes for immediate write."""
        if self._state != _PENDING:
            return _passthrough_frame(frame)
        try:
            text = frame.decode("utf-8")
        except UnicodeDecodeError:
            return self._one_way(frame, None)
        if text.endswith("\r\n\r\n"):
            block = text[:-4]
        elif text.endswith("\n\n"):
            block = text[:-2]
        else:
            return self._one_way(frame, None)
        try:
            chunk, done = chat_completion.parse_chunk_frame(block)
        except (ValueError, OverflowError):
            return self._one_way(frame, None)
        removed = False if done else chat_completion.strip_chunk_logprobs(chunk)
        if self._saw_done:
            return self._one_way(frame, None if done else (chunk, removed))
        if done:
            self._saw_done = True
            self._held.append(_Held(frame, {}, True, False, False, None, False))
            return b""
        assert chunk is not None
        return self._classify(frame, chunk, removed)

    def finish(
        self,
        repair: RepairFn,
        details: DetailsHook | None,
        display: DisplayHook | None = None,
    ) -> tuple[bytes, bool]:
        """Completion/repair proof at the end of the upstream body.

        Returns (tail bytes, edited) where the flag reports the actual
        text edit only.  The repair callable is invoked exactly once,
        and only after a valid one-choice 'stop' finish and [DONE]
        sequence with a nonempty assembled answer; the handler checks
        cancellation before this call so the shared engine cannot run
        in a cancelled scope.  Late ineligibility flushes every
        still-unsent original answer field with zero review.

        ``display`` (order 053-a, R3) is the optional shared
        finalization hook (None unless the [display] switch is on):
        after eligibility and repair have concluded it may insert the
        documented emphasis delimiters into the exact pre-format
        delivered text and add the explicit coordinate-basis field to
        the details object attached to the finish record.  The
        returned flag stays the pre-format actual-edit comparison -
        a style-only change never counts as a linguistic edit - while
        the content delta carries the FINAL delivered text so the
        stream reconstructs it exactly.
        """
        if self._state == _TERMINAL:
            return b"", False
        if self._state == _PASSTHROUGH:
            self._state = _TERMINAL
            return b"", False
        # Assemble the tail without mutating the deferred records: if
        # repair, the details hook or a re-encode raises, the state
        # stays PENDING and drain() still delivers the original
        # answer fields (the handler's existing error semantics).
        if not (self._finish_seen and self._saw_done and self._content):
            tail = self._flush_held()
            self._state = _TERMINAL
            return tail, False
        original = "".join(self._content)
        new = repair(original)
        # Order 053-a, R3: the presentation flag is the PRE-FORMAT
        # actual-edit comparison, captured before the optional
        # display finalization may change the delivered bytes.
        linguistic = new != original
        details_obj: dict[str, object] | None = None
        if details is not None:
            # Consumed exactly once, with the PRE-FORMAT repaired
            # text (the outcome identity proof runs before the
            # display may restyle that same text).
            details_obj = details(original, new, 0, 0)
        if display is not None and details_obj is not None:
            # The bounded proof object must exist first: without the
            # complete details object the answer stays unmarked
            # (the metadata proof must accompany the answer).
            new, details_obj = display(new, details_obj)
        edited = new != original
        tail = bytearray()
        first_content = True
        for hf in self._held:
            if hf.done:
                tail += hf.raw
                continue
            chunk = hf.chunk
            render_chunk: dict[str, object] | None = None
            if hf.content is not None and edited:
                # Copy along the delta path: no in-place mutation
                # before the whole output is assembled.
                delta = {**chunk["choices"][0]["delta"]}
                if first_content:
                    first_content = False
                    delta[_CONTENT_KEY] = new
                else:
                    del delta[_CONTENT_KEY]
                choice = {**chunk["choices"][0], "delta": delta}
                render_chunk = {**chunk, "choices": [choice]}
            elif hf.logprobs_removed or hf.split:
                render_chunk = chunk
            if hf.finish and details_obj is not None:
                # The actual choice index, and the chat wire's single
                # logical text content index zero (not an SSE frame
                # ordinal); consumed exactly once, edit or not.
                base = {**render_chunk} if render_chunk is not None else {**chunk}
                repair_details.attach(base, details_obj)
                render_chunk = base
            if render_chunk is None:
                tail += hf.raw
            else:
                tail += _render(render_chunk)
        self._state = _TERMINAL
        self._held.clear()
        return bytes(tail), linguistic

    def drain(self) -> bytes:
        """No-repair drain for the capture-cap fallback: flush every
        still-unsent record without review or metadata."""
        if self._state == _TERMINAL:
            return b""
        self._state = _TERMINAL
        return self._flush_held()

    # -- internals ----------------------------------------------------

    def _classify(self, frame: bytes, chunk: dict[str, object], removed: bool) -> bytes:
        if chunk.get("object") != _CHUNK_OBJECT:
            return self._one_way(frame, (chunk, removed))
        if "id" in chunk:
            chunk_id = chunk["id"]
            if not isinstance(chunk_id, str):
                return self._one_way(frame, (chunk, removed))
            if chunk_id:
                if self._id is None:
                    self._id = chunk_id
                elif chunk_id != self._id:
                    return self._one_way(frame, (chunk, removed))
        choices = chunk.get("choices")
        if not isinstance(choices, list):
            return self._one_way(frame, (chunk, removed))
        if not choices:
            # Usage-only / empty-choices frame: HELD, never early, so
            # the wire order content -> stop -> usage -> [DONE] is
            # preserved while the answer and the finish frame are
            # deferred (R3-aware re-encode only when stripped).
            self._held.append(_Held(frame, chunk, False, removed, False, None, False))
            return b""
        if len(choices) != 1 or not isinstance(choices[0], dict):
            return self._one_way(frame, (chunk, removed))
        choice = choices[0]
        index = choice.get("index")
        if index is not None and (type(index) is not int or index != 0):
            return self._one_way(frame, (chunk, removed))
        delta = choice.get("delta")
        if delta is None:
            delta = {}
        elif not isinstance(delta, dict):
            return self._one_way(frame, (chunk, removed))
        for marker in _TOOL_MARKERS:
            if marker in delta:
                return self._one_way(frame, (chunk, removed))
        content = delta.get(_CONTENT_KEY)
        if _CONTENT_KEY in delta and not (content is None or isinstance(content, str)):
            return self._one_way(frame, (chunk, removed))
        for key in _REASONING_KEYS:
            value = delta.get(key)
            if key in delta and not (value is None or isinstance(value, str)):
                return self._one_way(frame, (chunk, removed))
        finish_reason = choice.get("finish_reason")
        is_finish = finish_reason is not None
        if is_finish:
            if not isinstance(finish_reason, str) or finish_reason != "stop":
                return self._one_way(frame, (chunk, removed))
            if self._finish_seen:
                return self._one_way(frame, (chunk, removed))
            self._finish_seen = True
        has_content = isinstance(content, str) and content != ""
        # Fail closed (one-way, zero review) on states that make the
        # answer unprovable: an explicit non-assistant role, nonempty
        # delta annotations carrying original offsets (the JSON-side
        # eligibility predicate, mirrored), and content arriving after
        # the stop finish frame (the finish frame's own delta is not
        # 'after' stop).  Usage-only frames after stop and role
        # absence stay permitted.
        role = delta.get("role")
        if "role" in delta and role != "assistant":
            return self._one_way(frame, (chunk, removed))
        annotations = delta.get("annotations")
        if annotations is not None and (not isinstance(annotations, list) or annotations):
            return self._one_way(frame, (chunk, removed))
        if self._finish_seen and has_content and not is_finish:
            return self._one_way(frame, (chunk, removed))
        reasoning = [
            (key, delta[key])
            for key in delta
            if key in _REASONING_KEYS and isinstance(delta[key], str) and delta[key] != ""
        ]
        if is_finish or has_content:
            if reasoning and has_content:
                return self._hold_split(frame, chunk, reasoning, content, removed, is_finish)
            if has_content:
                self._content.append(content)
            self._held.append(
                _Held(
                    frame,
                    chunk,
                    False,
                    removed,
                    False,
                    content if has_content else None,
                    is_finish,
                )
            )
            return b""
        return _emit(chunk, removed, frame)

    def _hold_split(
        self,
        frame: bytes,
        chunk: dict[str, object],
        reasoning: list[tuple[str, str]],
        content: str,
        removed: bool,
        is_finish: bool,
    ) -> bytes:
        """Mixed reasoning/content frame: emit the reasoning-only
        projection immediately; retain the residual (minus the emitted
        reasoning) for final delivery.  The projection carries ONLY
        the reasoning and the necessary envelope fields: it never
        carries a choice-level 'finish_reason' (stop must not be
        repeated before the residual) nor a chunk-level 'usage' (the
        terminal fields ride the held record, delivered once)."""
        # Membership by reasoning KEY only: the delta may carry nested
        # unrelated values (dicts, lists) that are unhashable and must
        # never be hashed, only preserved in the residual.
        reasoning_keys = {key for key, _value in reasoning}
        choice = chunk["choices"][0]
        delta = choice["delta"]
        projection_delta = {key: value for key, value in delta.items() if key in reasoning_keys}
        residual_delta = {key: value for key, value in delta.items() if key not in reasoning_keys}
        projection_choice = {key: value for key, value in choice.items() if key != "finish_reason"}
        projection_chunk = {key: value for key, value in chunk.items() if key != "usage"}
        projection_chunk["choices"] = [{**projection_choice, "delta": projection_delta}]
        residual_chunk = {
            **chunk,
            "choices": [{**choice, "delta": residual_delta}],
        }
        self._content.append(content)
        self._held.append(_Held(frame, residual_chunk, False, removed, True, content, is_finish))
        return _render(projection_chunk)

    def _one_way(
        self,
        frame: bytes,
        parsed: tuple[dict[str, object], bool] | None,
    ) -> bytes:
        """One-way boundary: preserve every still-unsent original
        answer field, then pass the triggering frame through (R3-aware
        when it is parseable)."""
        self._state = _PASSTHROUGH
        out = bytearray(self._flush_held())
        if parsed is None:
            out += frame
        else:
            out += _emit(parsed[0], parsed[1], frame)
        return bytes(out)

    def _flush_held(self) -> bytes:
        out = bytearray()
        for hf in self._held:
            if hf.done:
                out += hf.raw
            elif hf.logprobs_removed or hf.split:
                out += _render(hf.chunk)
            else:
                out += hf.raw
        self._held.clear()
        return bytes(out)


def transform(
    raw: bytes,
    repair: RepairFn,
    details: DetailsHook | None = None,
) -> tuple[bytes, bool]:
    """Whole-captured-body convenience (test convenience and static
    use): frame the body with the shared splitter and drive one
    ChatSSEState.  A non-UTF-8 body is returned byte-identical.  The
    final unterminated tail (if any) is appended after the state tail
    exactly as the live handler appends it."""
    state = ChatSSEState()
    try:
        blocks = chat_completion.split_chat_sse_frames(raw)
    except (ValueError, OverflowError):
        return raw, False
    out = bytearray()
    last = len(blocks) - 1
    for i, (block, delim) in enumerate(blocks):
        if i == last and not delim:
            continue
        out += state.feed((block + delim).encode("utf-8"))
    tail, edited = state.finish(repair, details)
    out += tail
    if last >= 0 and not blocks[last][1]:
        out += blocks[last][0].encode("utf-8")
    return bytes(out), edited


def normalize(raw: bytes) -> bytes:
    """R3-only normalization of a chat SSE body (any status, no
    repair, no review): the no-repair drain over the captured body."""
    state = ChatSSEState()
    try:
        blocks = chat_completion.split_chat_sse_frames(raw)
    except (ValueError, OverflowError):
        return raw
    out = bytearray()
    last = len(blocks) - 1
    for i, (block, delim) in enumerate(blocks):
        if i == last and not delim:
            continue
        out += state.feed((block + delim).encode("utf-8"))
    out += state.drain()
    if last >= 0 and not blocks[last][1]:
        out += blocks[last][0].encode("utf-8")
    return bytes(out)

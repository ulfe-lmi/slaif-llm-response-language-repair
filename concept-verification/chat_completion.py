"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE. Chat Completions.

Order 052-a: inbound POST /v1/chat/completions on the transparent
runnable proxy entry point.  This module is the primary-owned half of
the seam agreed in the 052-a coordination (interface revision 2):

* the SHARED strict chat-wire primitives (single parser, single
  renderer, single choice-level logprobs stripper) used by both the
  buffered JSON adapter here and the secondary-owned SSE lifecycle in
  chat_completions_sse (which imports them, never replicates them);
* the request classification that routes the inbound Chat route BEFORE
  the generic passthrough (response-side eligibility, no request-side
  rejection, structured output excluded);
* the buffered JSON adapter: one completed assistant string choice is
  repaired exactly once through the shared engine, the automatic
  llm_language_repair extension is attached at the JSON root (reserved
  root collision rule kept), and every unrelated field, usage, id and
  finish reason is preserved;
* the R3 logprobs-only normalization for supported JSON responses on
  the route (every status, malformed bodies byte-identical).

No transport, no socket, no reviewer of its own: repair is the
request-local engine callable passed in by the handler, and the
llm_language_repair construction is the shared repair_details contract.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Callable

import repair_details


class ChatWireError(ValueError):
    """Strict chat-wire shape violation (order 052-a).

    A ValueError so the handler's existing bounded except tuples catch
    it into the opaque byte-identical passthrough semantics, exactly
    like the Responses ProxyError paths.
    """


def _safe_dumps(obj: dict[str, object]) -> bytes:
    r"""Compact UTF-8 JSON, escaping lone surrogates (the Responses
    safe-dumps semantics, shared by both chat wire modules)."""
    try:
        return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    except UnicodeEncodeError:
        return json.dumps(obj, ensure_ascii=True, separators=(",", ":")).encode("utf-8")


#: The one inbound Chat Completions route supported by the transparent
#: proxy (order 052-a).  Strict mode stays Responses-only.
CHAT_COMPLETIONS_PATH = "/v1/chat/completions"

# Text-level chat SSE frame delimiters (same strict frame semantics as
# the Responses paths: a frame is complete only at a full delimiter).
_CHAT_SSE_DELIMITERS_TEXT = re.compile(r"\r\n\r\n|\n\n")

_DATA_PREFIX = "data:"
_DONE_PAYLOAD = "[DONE]"


def _strict_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            raise ChatWireError("chat frame contains duplicate keys")
        value[key] = item
    return value


def _strict_constant(_name: str) -> object:
    raise ChatWireError("chat frame contains a nonfinite number")


def _strict_float(text: str) -> float:
    number = float(text)
    if not math.isfinite(number):
        raise ChatWireError("chat frame contains a nonfinite number")
    return number


def _strict_chat_json_object(raw: str) -> dict[str, object]:
    try:
        value = json.loads(
            raw,
            object_pairs_hook=_strict_pairs,
            parse_constant=_strict_constant,
            parse_float=_strict_float,
        )
    except ChatWireError:
        raise
    except json.JSONDecodeError as exc:
        raise ChatWireError("chat frame is not valid JSON") from exc
    if not isinstance(value, dict):
        raise ChatWireError("chat frame is not an object")
    return value


def split_chat_sse_frames(raw: bytes) -> list[tuple[str, str]]:
    """Strict chat SSE frame split of one captured body.

    Returns (block, delimiter) pairs in stream order; the final
    unterminated tail (if any) carries an empty delimiter.  Not valid
    UTF-8 raises ChatWireError (the caller keeps raw passthrough
    semantics for malformed bodies).
    """
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ChatWireError("chat SSE body is not valid UTF-8") from exc
    result: list[tuple[str, str]] = []
    cursor = 0
    for match in _CHAT_SSE_DELIMITERS_TEXT.finditer(text):
        result.append((text[cursor : match.start()], match.group(0)))
        cursor = match.end()
    if cursor < len(text):
        result.append((text[cursor:], ""))
    return result


def parse_chunk_frame(block: str) -> tuple[dict[str, object] | None, bool]:
    """Parse ONE complete chat SSE frame block (delimiter excluded).

    The chat wire is strict: exactly one data: line, no event:/id:/
    retry:/comment fields.  The terminal frame is exactly
    'data: [DONE]' and returns (None, True); a JSON frame returns the
    strict chunk object with done False.  Any other shape raises
    ChatWireError (malformed frame: one-way raw boundary upstream of
    the repair path).
    """
    lines = block.splitlines()
    if len(lines) != 1:
        raise ChatWireError("chat frame is not a single data line")
    line = lines[0]
    if not line.startswith(_DATA_PREFIX):
        raise ChatWireError("chat frame line is not a data line")
    payload = line[len(_DATA_PREFIX):]
    if payload.startswith(" "):
        payload = payload[1:]
    if payload == _DONE_PAYLOAD:
        return None, True
    return _strict_chat_json_object(payload), False


def render_chunk_frame(chunk: dict[str, object] | None, done: bool) -> str:
    """Render one chat SSE frame (block + LF delimiter).  The terminal
    frame renders the exact 'data: [DONE]' sentinel.  Serialization is
    compact separators, ensure_ascii=False with the shared
    lone-surrogate fallback, original key order preserved.
    """
    if done:
        return "data: [DONE]\n\n"
    payload = _safe_dumps(chunk)
    return "data: " + payload.decode("utf-8") + "\n\n"


def strip_chunk_logprobs(chunk: dict[str, object]) -> bool:
    """R3: remove 'logprobs' BY PRESENCE on each choice object
    (choices[i]) of one well-formed chat chunk.

    Top-level same-named fields and same-named fields inside delta or
    message are preserved (unrelated user metadata).  Returns True iff
    a choice-level key was removed.
    """
    choices = chunk.get("choices")
    if not isinstance(choices, list):
        return False
    removed = False
    for choice in choices:
        if isinstance(choice, dict) and "logprobs" in choice:
            del choice["logprobs"]
            removed = True
    return removed


def safe_chat_dumps(obj: dict[str, object]) -> bytes:
    """Shared compact UTF-8 JSON serialization (the Responses
    safe-dumps semantics)."""
    return _safe_dumps(obj)


def chat_candidate(body: bytes) -> bool:
    """Classify an INBOUND request body for the Chat route.

    Only the shape that may carry a supported plain-text answer is
    forwarded to the response-side eligibility: a strict JSON object
    whose stream flag (absent = False) is a real boolean and whose
    response_format, when explicitly present, is the plain-text marker
    (structured output - json_object / json_schema / any other shape -
    makes the answer a structured payload, including JSON strings in
    message.content, which must never be edited).  No other
    request-side rejection: tools, n, stream_options and every other
    field are the upstream's concern and are decided on the RESPONSE
    (multiple choices and tool calls are simply repair-ineligible
    there).
    """
    try:
        request = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, OverflowError, RecursionError):
        return False
    if not isinstance(request, dict):
        return False
    if type(request.get("stream", False)) is not bool:
        return False
    if "response_format" in request and request["response_format"] is not None:
        formatting = request["response_format"]
        if not isinstance(formatting, dict) or formatting.get("type") != "text":
            return False
    return True


def chat_json_eligible(raw: bytes) -> bool:
    """Whether one buffered chat JSON RESPONSE may enter repair.

    Strict parse of the whole body: invalid UTF-8, a non-object,
    duplicate keys or nonfinite numbers raise ChatWireError (the
    handler keeps the opaque byte-identical passthrough).  A
    well-formed envelope is eligible exactly when it carries the
    single completed assistant string choice described by
    _eligible_json_choice; multi-choice, tool or legacy
    function_call, unprovable offset annotations, non-stop finish,
    non-string or empty content, and non-chat objects are False.
    """
    try:
        envelope = _strict_chat_json_object(raw.decode("utf-8"))
    except ChatWireError:
        raise
    except (UnicodeDecodeError, ValueError, OverflowError) as exc:
        raise ChatWireError("chat JSON body is malformed") from exc
    return _eligible_json_choice(envelope) is not None


def _eligible_json_choice(
    envelope: dict[str, object],
) -> tuple[int, str, dict[str, object]] | None:
    """The single completed assistant string choice, or None.

    Eligible iff the envelope is a well-formed chat.completion with
    EXACTLY ONE choice, that choice (index absent or 0) carries a
    message with role 'assistant' and a nonempty string content,
    finish_reason exactly 'stop', and no tool calls - modern
    tool_calls or legacy function_call - anywhere on the choice or the
    message.  Offset-based message annotations (citation objects
    carrying text offsets) become stale beside an edited answer and
    their alignment cannot be proved before dispatch, so a non-empty
    annotations list makes the answer ineligible; an empty list (or
    absence) is supported.  Returns (choice_index, content, message).
    """
    if envelope.get("object") != "chat.completion":
        return None
    choices = envelope.get("choices")
    if not isinstance(choices, list) or len(choices) != 1:
        return None
    choice = choices[0]
    if not isinstance(choice, dict):
        return None
    index = choice.get("index")
    if index is not None and (type(index) is not int or index != 0 or type(index) is bool):
        return None
    if choice.get("tool_calls") is not None or choice.get("function_call") is not None:
        return None
    finish = choice.get("finish_reason")
    if finish != "stop":
        return None
    message = choice.get("message")
    if not isinstance(message, dict):
        return None
    if (
        message.get("role") != "assistant"
        or message.get("tool_calls") is not None
        or message.get("function_call") is not None
    ):
        return None
    annotations = message.get("annotations")
    if annotations is not None and (not isinstance(annotations, list) or annotations):
        return None
    content = message.get("content")
    if not isinstance(content, str) or not content:
        return None
    return 0, content, message


def transform_chat_json(
    raw: bytes,
    repair: Callable[[str], str],
    details: Callable[[str, str, int | None, int | None], dict[str, object]]
    | None = None,
    display: Callable[[str, dict[str, object]], tuple[str, dict[str, object]]]
    | None = None,
) -> tuple[bytes, bool]:
    """Repair one completed JSON chat answer (order 052-a, R1).

    Malformed main JSON (invalid UTF-8, duplicate keys, nonfinite
    numbers, non-object) raises ChatWireError and never reaches repair
    - the handler keeps the opaque byte-identical passthrough
    semantics.  Choice-level token logprobs are ALWAYS removed by
    presence first (R3, zero review); without an approved edit the
    answer text stays identical and only the logprob removal and the
    automatic llm_language_repair extension may change wire data.  A
    well-formed but ineligible envelope (multiple choices, tool calls,
    legacy function_call, unprovable offset annotations, non-stop
    finish, non-string or empty content, non-chat object) gets the
    R3-only normalization with zero review calls.  Only the exact
    eligible choice's message content is mutated for text; unrelated
    metadata, usage, ids and the finish reason are preserved.  The
    details hook (when given) is consumed exactly once - with or
    without an accepted edit - and the extension is attached at the
    JSON root with the reserved-root collision rule.  The returned
    flag reports the ACTUAL text edit only.  ``display`` (order 053-a,
    R3) is the optional shared finalization hook (None unless the
    [display] switch is on): after eligibility and repair have
    concluded it may insert the documented emphasis delimiters into
    the exact pre-format delivered text and add the explicit
    coordinate-basis field to the details object; the returned flag
    stays the pre-format actual-edit comparison - a style-only
    change never counts as a linguistic edit.
    """
    try:
        envelope = _strict_chat_json_object(raw.decode("utf-8"))
    except ChatWireError:
        raise
    except (UnicodeDecodeError, ValueError, OverflowError) as exc:
        raise ChatWireError("chat JSON body is malformed") from exc
    metadata_removed = strip_chunk_logprobs(envelope)
    found = _eligible_json_choice(envelope)
    if found is None:
        if metadata_removed:
            return _safe_dumps(envelope), False
        return raw, False
    choice_index, original_text, message = found
    new_text = repair(original_text)
    # Order 053-a, R3: the presentation flag is the PRE-FORMAT
    # actual-edit comparison, captured before the optional display
    # finalization may change the delivered bytes.
    edited = new_text != original_text
    if details is not None:
        # The eligible choice is the single part: the actual choice
        # index, and the chat wire has exactly one logical content
        # part per choice, so content_index is 0 (the shared
        # build_complete proof requires both to be nonnegative ints).
        details_obj = details(original_text, new_text, choice_index, 0)
        if display is not None:
            new_text, details_obj = display(new_text, details_obj)
        repair_details.attach(envelope, details_obj)
        message["content"] = new_text
        return _safe_dumps(envelope), edited
    if new_text == original_text:
        if metadata_removed:
            return _safe_dumps(envelope), False
        return raw, False
    message["content"] = new_text
    return _safe_dumps(envelope), edited


def normalize_chat_json_body(raw: bytes) -> bytes:
    """R3-only normalization of one chat JSON response (any status).

    If the body is not valid strict JSON (including decoder overflow,
    duplicate keys, nonfinite numbers), it is returned unchanged
    (malformed error-body semantics preserved).  No repair, no review
    calls; only choice-level logprobs removal may change the bytes.
    """
    try:
        envelope = _strict_chat_json_object(raw.decode("utf-8"))
    except (ChatWireError, UnicodeDecodeError, ValueError, OverflowError):
        return raw
    if not strip_chunk_logprobs(envelope):
        return raw
    try:
        return _safe_dumps(envelope)
    except (UnicodeEncodeError, ValueError):
        return raw

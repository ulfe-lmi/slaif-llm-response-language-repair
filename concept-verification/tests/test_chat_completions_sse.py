"""Focused lifecycle tests for the Chat Completions SSE adapter (052-a).

The adapter (chat_completions_sse.ChatSSEState) is the secondary-owned
half of the 052-a seam: the handler owns read1, byte framing (one
complete original frame, delimiter included, per feed() call),
admission, capture/delivery timeouts, downstream writes and
cancellation, and appends any unterminated tail after the finish/drain
bytes.  The adapter owns per-frame classification, the early
reasoning projections, the deferred records and the completion/repair
proof at finish().  These tests drive the state on captured SSE bytes;
the actual listener, the buffered JSON path and the gateway run are
primary's (order 052-a, R4/R5).

Named fixtures per the coordination: the mixed reasoning/content
frame, the held upstream answer, stop + usage + [DONE], and the late
tool fallback.  Plus the order checks: live reasoning flush before
upstream completion, exact Unicode reconstruction, metadata placement,
finish/usage/[DONE], zero edit, tool/multichoice, malformed/incomplete,
R3 logprobs on every path, the no-repair drain, and no extra reviewer
request.
"""

from __future__ import annotations

import http.client
import json
import socket
import sys
import tempfile
import threading
import time
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import chat_completion  # noqa: E402
import proxy  # noqa: E402
import repair_details  # noqa: E402
from chat_completions_sse import (  # noqa: E402
    ChatSSEState,
    normalize,
    transform,
)
from config import MAIN_BODY_MAX_BYTES  # noqa: E402
from qwen_client import ResponsesReviewer  # noqa: E402
from tests.test_chat_completion import ChatUpstream  # noqa: E402
from tests.test_responses_contract import (  # noqa: E402
    _EDIT_T0_KEEP_T1,
    TWO_TARGET_FIXTURE_POLICY,
    _review_payload,
)
from tests.test_review_batch import (  # noqa: E402
    _build_corpus,
    _FakeUpstream,
    _real_spec,
)

DONE = b"data: [DONE]\n\n"


class _Repair:
    """Recording stand-in for owner.engine.repair (single logical call)."""

    def __init__(self, replacement: str | None = None) -> None:
        self.replacement = replacement
        self.calls: list[str] = []

    def __call__(self, text: str) -> str:
        self.calls.append(text)
        return self.replacement if self.replacement is not None else text


class _Details:
    """Recording stand-in for the _details_hook_for engine hook."""

    def __init__(self, payload: dict[str, object] | None = None) -> None:
        self.payload = payload if payload is not None else {"v": 1}
        self.calls: list[tuple[str, str, object, object]] = []

    def __call__(self, original: str, new: str, choice_index, content_index):
        self.calls.append((original, new, choice_index, content_index))
        return dict(self.payload)


def _frame(chunk: dict[str, object]) -> bytes:
    # Built with the shared renderer so an untouched frame round-trips
    # byte-identical through the adapter's re-encoder.
    return b"data: " + chat_completion.safe_chat_dumps(chunk) + b"\n\n"


def _chunk(
    delta: dict[str, object] | None = None,
    finish: str | None = None,
    index: int | None = 0,
    id: str = "chatcmpl-1",
    usage: dict[str, object] | None = None,
    choices: list[dict[str, object]] | None = None,
    **extra: object,
) -> dict[str, object]:
    chunk: dict[str, object] = {
        "id": id,
        "object": "chat.completion.chunk",
        "created": 1763000000,
        "model": "sl-test",
    }
    chunk.update(extra)
    if choices is None:
        choice: dict[str, object] = {}
        if index is not None:
            choice["index"] = index
        if delta is not None:
            choice["delta"] = delta
        if finish is not None:
            choice["finish_reason"] = finish
        choices = [choice]
    chunk["choices"] = choices
    if usage is not None:
        chunk["usage"] = usage
    return chunk


def _role() -> dict[str, object]:
    return _chunk(delta={"role": "assistant"})


def _content(text: str) -> dict[str, object]:
    return _chunk(delta={"content": text})


def _mixed(reasoning: str, content: str) -> dict[str, object]:
    return _chunk(delta={"reasoning": reasoning, "content": content})


def _finish(stop: str = "stop") -> dict[str, object]:
    return _chunk(delta={}, finish=stop)


def _usage() -> dict[str, object]:
    return _chunk(
        choices=[],
        usage={"prompt_tokens": 1, "completion_tokens": 2, "total_tokens": 3},
    )


def _frames(body: bytes) -> list[bytes]:
    """Complete frames (delimiter included) of one captured body."""
    return [
        (block + delim).encode("utf-8")
        for block, delim in chat_completion.split_chat_sse_frames(body)
        if delim
    ]


def _parse(frame: bytes) -> dict[str, object]:
    block, _delim = chat_completion.split_chat_sse_frames(frame)[0]
    chunk, done = chat_completion.parse_chunk_frame(block)
    assert not done
    assert chunk is not None
    return chunk


def _drive(frames: list[bytes]) -> tuple[ChatSSEState, list[bytes]]:
    state = ChatSSEState()
    out = [state.feed(frame) for frame in frames]
    return state, out


class MixedFrameTests(unittest.TestCase):
    def test_reasoning_streams_immediately_content_held(self) -> None:
        role = _frame(_role())
        mixed = _frame(_mixed("Premislek: ", "Zd"))
        tail_content = _frame(_content("ravo!"))
        finish = _frame(_finish())
        state, out = _drive([role, mixed, tail_content, finish, DONE])
        # The role frame is early and raw; the mixed frame emits a
        # reasoning-only projection; content, finish and [DONE] are
        # held until completion.
        self.assertEqual(out[0], role)
        self.assertEqual(out[2] + out[3] + out[4], b"")
        projection = _parse(out[1])
        self.assertEqual(projection["choices"][0]["delta"], {"reasoning": "Premislek: "})
        self.assertNotIn("content", projection["choices"][0]["delta"])
        self.assertEqual(projection["id"], "chatcmpl-1")
        self.assertEqual(projection["object"], "chat.completion.chunk")
        prefix = b"".join(out)
        repair = _Repair("Dober dan!")
        tail, edited = state.finish(repair, None)
        final = prefix + tail
        self.assertTrue(edited)
        self.assertEqual(repair.calls, ["Zdravo!"])
        # 038-a invariant, testable: the early bytes are a prefix of
        # the final output.
        self.assertTrue(final.startswith(prefix))
        tail_frames = _frames(tail)
        self.assertEqual(len(tail_frames), 4)
        first = _parse(tail_frames[0])
        self.assertEqual(first["choices"][0]["delta"], {"content": "Dober dan!"})
        self.assertNotIn("reasoning", first["choices"][0]["delta"])  # no replay
        self.assertEqual(_parse(tail_frames[1])["choices"][0]["delta"], {})
        self.assertEqual(_parse(tail_frames[2])["choices"][0]["finish_reason"], "stop")
        self.assertEqual(tail_frames[3], DONE)

    def test_mixed_frame_with_role_keeps_role_once(self) -> None:
        # First frame of a stream carrying role + reasoning + content:
        # the projection carries ONLY the reasoning, the residual keeps
        # role and content - every original field exactly once.  The
        # nested unrelated delta value (a dict - unhashable) must be
        # preserved in the residual, never hashed into the projection
        # membership.
        frame = _frame(
            _chunk(
                delta={
                    "role": "assistant",
                    "reasoning": "R",
                    "content": "C",
                    "example_metadata": {"a": 1},
                }
            )
        )
        state, out = _drive([frame, _frame(_finish()), DONE])
        projection = _parse(out[0])
        self.assertEqual(projection["choices"][0]["delta"], {"reasoning": "R"})
        tail, edited = state.finish(_Repair(), None)
        first = _parse(_frames(tail)[0])
        self.assertEqual(
            first["choices"][0]["delta"],
            {"role": "assistant", "content": "C", "example_metadata": {"a": 1}},
        )
        self.assertFalse(edited)
        self.assertIn(b'"role":"assistant"', tail)
        self.assertEqual(tail.count(b'"R"'), 0)

    def test_mixed_finish_projection_omits_stop_and_usage(self) -> None:
        # A single frame that IS the finish frame and also carries
        # reasoning + content + usage: the early projection must carry
        # ONLY the reasoning - no repeated 'stop', no early 'usage';
        # both ride the held residual and are delivered exactly once.
        frame = _frame(
            _chunk(
                delta={"reasoning": "Mislim... ", "content": "To je"},
                finish="stop",
                usage={"prompt_tokens": 1, "completion_tokens": 2, "total_tokens": 3},
            )
        )
        state, out = _drive([frame, DONE])
        projection = _parse(out[0])
        pchoice = projection["choices"][0]
        self.assertEqual(pchoice["delta"], {"reasoning": "Mislim... "})
        self.assertNotIn("finish_reason", pchoice)
        self.assertNotIn("usage", projection)
        tail, edited = state.finish(_Repair(), None)
        self.assertFalse(edited)
        tail_frames = _frames(tail)
        self.assertEqual(len(tail_frames), 2)
        residual = _parse(tail_frames[0])
        rchoice = residual["choices"][0]
        self.assertEqual(rchoice["delta"], {"content": "To je"})
        self.assertEqual(rchoice["finish_reason"], "stop")
        self.assertEqual(
            residual["usage"],
            {"prompt_tokens": 1, "completion_tokens": 2, "total_tokens": 3},
        )
        self.assertEqual(tail_frames[1], DONE)
        final = out[0] + tail
        self.assertEqual(final.count(b'"stop"'), 1)
        self.assertEqual(final.count(b'"usage"'), 1)
        self.assertEqual(final.count(b"Mislim... "), 1)


class HeldUpstreamTests(unittest.TestCase):
    def test_no_answer_bytes_leak_before_completion(self) -> None:
        role = _frame(_role())
        c1 = _frame(_content("Nis"))
        c2 = _frame(_content("te"))
        finish = _frame(_finish())
        state, out = _drive([role, c1, c2, finish, DONE])
        self.assertEqual(out[0], role)
        self.assertEqual(out[1] + out[2] + out[3] + out[4], b"")
        repair = _Repair()
        tail, edited = state.finish(repair, None)
        self.assertFalse(edited)
        self.assertEqual(repair.calls, ["Niste"])
        self.assertEqual(tail, c1 + c2 + finish + DONE)

    def test_edit_lands_whole_in_first_content_frame(self) -> None:
        c1 = _frame(_content("Pozdrav,"))
        c2 = _frame(_content(" svet."))
        role = _frame(_role())
        finish = _frame(_finish())
        state, out = _drive([role, c1, c2, finish, DONE])
        repair = _Repair("Dober dan, svet!")
        tail, edited = state.finish(repair, None)
        self.assertTrue(edited)
        self.assertEqual(repair.calls, ["Pozdrav, svet."])
        tail_frames = _frames(tail)
        self.assertEqual(len(tail_frames), 4)
        self.assertEqual(
            _parse(tail_frames[0])["choices"][0]["delta"],
            {"content": "Dober dan, svet!"},
        )
        self.assertEqual(_parse(tail_frames[1])["choices"][0]["delta"], {})
        self.assertEqual(_parse(tail_frames[2])["choices"][0]["delta"], {})
        self.assertEqual(tail_frames[3], DONE)


class StopUsageDoneTests(unittest.TestCase):
    def test_terminal_sequence_content_stop_usage_done(self) -> None:
        role = _frame(_role())
        content = _frame(_content("Vse"))
        finish = _frame(_finish())
        usage = _frame(_usage())
        state, out = _drive([role, content, finish, usage, DONE])
        self.assertEqual(out[0], role)
        # content, finish, usage and [DONE] are ALL held: usage must
        # not precede the held answer/finish on the wire.
        self.assertEqual(out[1] + out[2] + out[3] + out[4], b"")
        details = _Details({"v": 1})
        tail, edited = state.finish(_Repair(), details)
        self.assertFalse(edited)
        self.assertEqual(details.calls, [("Vse", "Vse", 0, 0)])
        tail_frames = _frames(tail)
        self.assertEqual(len(tail_frames), 4)
        first = _parse(tail_frames[0])
        self.assertEqual(first["choices"][0]["delta"], {"content": "Vse"})
        self.assertNotIn(repair_details.FIELD_NAME, first)
        terminal = _parse(tail_frames[1])
        self.assertEqual(terminal[repair_details.FIELD_NAME], {"v": 1})
        self.assertEqual(terminal["choices"][0]["finish_reason"], "stop")
        # usage after the actual finish record, then [DONE].
        self.assertEqual(tail_frames[2], usage)
        self.assertEqual(tail_frames[3], DONE)

    def test_usage_frame_held_preserves_upstream_order(self) -> None:
        # Nonstandard order (usage before finish) still comes out in
        # upstream order: zero edit means the whole body stays raw.
        frames = [
            _frame(_role()),
            _frame(_content("X")),
            _frame(_usage()),
            _frame(_finish()),
            DONE,
        ]
        state, out = _drive(frames)
        tail, edited = state.finish(_Repair(), None)
        self.assertFalse(edited)
        self.assertEqual(b"".join(out) + tail, b"".join(frames))


class LateToolFallbackTests(unittest.TestCase):
    def test_tool_after_held_content_preserves_unsent_answer(self) -> None:
        role = _frame(_role())
        content = _frame(_content("Odgovor"))
        tool = _frame(
            _chunk(
                delta={
                    "tool_calls": [
                        {
                            "id": "call_1",
                            "type": "function",
                            "function": {"name": "f", "arguments": "{}"},
                        }
                    ],
                    "content": None,
                }
            )
        )
        finish = _frame(_finish("tool_calls"))
        state, out = _drive([role, content, tool, finish, DONE])
        self.assertEqual(out[0], role)
        self.assertEqual(out[1], b"")
        # The late tool frame flips the stream one-way: the still-unsent
        # answer frame is preserved, and the tool frame passes raw.
        self.assertEqual(out[2], content + tool)
        self.assertEqual(out[3], finish)
        self.assertEqual(out[4], DONE)
        repair = _Repair()
        details = _Details()
        tail, edited = state.finish(repair, details)
        self.assertEqual((tail, edited), (b"", False))
        self.assertEqual(repair.calls, [])
        self.assertEqual(details.calls, [])


class ZeroEditTests(unittest.TestCase):
    def test_zero_edit_is_byte_identical(self) -> None:
        frames = [
            _frame(_role()),
            _frame(_content("Številka živali človek.")),
            _frame(_finish()),
            DONE,
        ]
        state, out = _drive(frames)
        repair = _Repair()
        tail, edited = state.finish(repair, None)
        self.assertFalse(edited)
        self.assertEqual(b"".join(out) + tail, b"".join(frames))
        self.assertEqual(len(repair.calls), 1)

    def test_crlf_delimiters_stay_raw_on_zero_edit(self) -> None:
        def crlf(chunk: dict[str, object]) -> bytes:
            return b"data: " + chat_completion.safe_chat_dumps(chunk) + b"\r\n\r\n"

        frames = [crlf(_role()), crlf(_content("Crlf")), crlf(_finish())]
        done = b"data: [DONE]\r\n\r\n"
        state, out = _drive(frames + [done])
        tail, edited = state.finish(_Repair(), None)
        self.assertFalse(edited)
        self.assertEqual(b"".join(out) + tail, b"".join(frames) + done)


class UnicodeTests(unittest.TestCase):
    def test_lone_surrogate_round_trip_and_reencode_fallback(self) -> None:
        original = "a\ud800b"
        repaired = "a\ud800c"
        c1 = _frame(_content(original))
        c2 = _frame(_content(" žvirec"))
        role = _frame(_role())
        finish = _frame(_finish())
        state, out = _drive([role, c1, c2, finish, DONE])
        self.assertEqual(out[0], role)
        self.assertEqual(b"".join(out[1:]), b"")
        repair = _Repair(repaired + " žvirec")
        tail, edited = state.finish(repair, None)
        self.assertTrue(edited)
        self.assertEqual(repair.calls, [original + " žvirec"])
        tail_frames = _frames(tail)
        self.assertEqual(len(tail_frames), 4)
        # The lone surrogate forces the shared renderer's
        # ensure_ascii fallback on the changed frame only.
        expected_chunk = _content(repaired + " žvirec")
        self.assertEqual(tail_frames[0], _frame(expected_chunk))
        self.assertIn(b"\\ud800", tail_frames[0])
        self.assertEqual(
            _parse(tail_frames[0])["choices"][0]["delta"]["content"],
            repaired + " žvirec",
        )
        # The later content frame is re-encoded with its content dropped
        # (the whole repaired text sits in the first frame); the raw
        # multibyte zero-edit case is covered separately.
        self.assertEqual(_parse(tail_frames[1])["choices"][0]["delta"], {})

    def test_multibyte_zero_edit_keeps_raw_utf8(self) -> None:
        text = "Še žvečim češnji."
        frames = [
            _frame(_role()),
            _frame(_content(text)),
            _frame(_finish()),
            DONE,
        ]
        state, out = _drive(frames)
        tail, edited = state.finish(_Repair(), None)
        self.assertFalse(edited)
        self.assertEqual(b"".join(out) + tail, b"".join(frames))
        self.assertIn(text.encode("utf-8"), tail)


class MetadataTests(unittest.TestCase):
    def test_details_rides_finish_frame_with_choice_and_content_zero(self) -> None:
        frames = [
            _frame(_role()),
            _frame(_content("Original")),
            _frame(_finish()),
            DONE,
        ]
        state, out = _drive(frames)
        details = _Details({"proof": True})
        tail, edited = state.finish(_Repair("Popravljeno"), details)
        self.assertTrue(edited)
        self.assertEqual(details.calls, [("Original", "Popravljeno", 0, 0)])
        tail_frames = _frames(tail)
        self.assertEqual(len(tail_frames), 3)
        content_frame = _parse(tail_frames[0])
        self.assertNotIn(repair_details.FIELD_NAME, content_frame)
        terminal = _parse(tail_frames[1])
        self.assertEqual(terminal[repair_details.FIELD_NAME], {"proof": True})
        self.assertEqual(terminal["choices"][0]["finish_reason"], "stop")
        self.assertEqual(tail_frames[2], DONE)

    def test_reserved_root_collision_rule_kept(self) -> None:
        finish = _finish()
        finish["llm_language_repair"] = {"upstream": 1}
        frames = [
            _frame(_content("X")),
            _frame(finish),
            DONE,
        ]
        state, _out = _drive(frames)
        details = _Details()
        tail, edited = state.finish(_Repair(), details)
        self.assertFalse(edited)
        terminal = _parse(_frames(tail)[1])
        self.assertEqual(terminal[repair_details.FIELD_NAME], repair_details.collision())


class IneligibleTests(unittest.TestCase):
    def run_ineligible(self, frames: list[bytes]) -> None:
        state, out = _drive(frames)
        repair = _Repair()
        details = _Details()
        tail, edited = state.finish(repair, details)
        self.assertEqual(edited, False)
        self.assertEqual(repair.calls, [])
        self.assertEqual(details.calls, [])
        self.assertEqual(b"".join(out) + tail, b"".join(frames))

    def test_multichoice_frame(self) -> None:
        multi = _chunk(
            choices=[
                {"index": 0, "delta": {"content": "A"}},
                {"index": 1, "delta": {"content": "B"}},
            ]
        )
        self.run_ineligible([_frame(_role()), _frame(multi), _frame(_finish()), DONE])

    def test_nonzero_choice_index(self) -> None:
        self.run_ineligible(
            [
                _frame(_role()),
                _frame(_chunk(delta={"content": "A"}, index=2)),
                _frame(_finish()),
                DONE,
            ]
        )

    def test_tool_before_content(self) -> None:
        tool = _chunk(delta={"tool_calls": [], "content": None})
        self.run_ineligible([_frame(_role()), _frame(tool), _frame(_content("A")), DONE])

    def test_non_stop_finish(self) -> None:
        self.run_ineligible(
            [
                _frame(_role()),
                _frame(_content("A")),
                _frame(_finish("length")),
                DONE,
            ]
        )

    def test_content_after_stop_finish(self) -> None:
        # Content arriving AFTER the stop finish frame fails closed:
        # the answer is already complete, the late frame is preserved
        # and the stream passes through with zero review.
        self.run_ineligible(
            [
                _frame(_role()),
                _frame(_content("A")),
                _frame(_finish()),
                _frame(_content("B")),
                DONE,
            ]
        )

    def test_explicit_non_assistant_role(self) -> None:
        for role in ("user", 5):
            with self.subTest(role=role):
                self.run_ineligible(
                    [
                        _frame(_chunk(delta={"role": role, "content": "A"})),
                        _frame(_finish()),
                        DONE,
                    ]
                )

    def test_nonempty_delta_annotations(self) -> None:
        for annots in (
            [{"type": "url_citation", "start_index": 0, "end_index": 1}],
            7,
        ):
            with self.subTest(annots=annots):
                self.run_ineligible(
                    [
                        _frame(_chunk(delta={"content": "A", "annotations": annots})),
                        _frame(_finish()),
                        DONE,
                    ]
                )
        # An EMPTY annotations list stays permitted (the JSON-side
        # predicate): the stream remains eligible, byte-identical on
        # the zero edit.
        frames = [
            _frame(_chunk(delta={"content": "A", "annotations": []})),
            _frame(_finish()),
            DONE,
        ]
        state, out = _drive(frames)
        repair = _Repair()
        tail, edited = state.finish(repair, None)
        self.assertFalse(edited)
        self.assertEqual(repair.calls, ["A"])
        self.assertEqual(b"".join(out) + tail, b"".join(frames))

    def test_usage_only_after_stop_permitted(self) -> None:
        # Usage-only after stop must NOT fail closed: the stream stays
        # eligible (review happens, zero edit, wire order kept,
        # byte-identical).
        frames = [
            _frame(_role()),
            _frame(_content("A")),
            _frame(_finish()),
            _frame(_usage()),
            DONE,
        ]
        state, out = _drive(frames)
        repair = _Repair()
        tail, edited = state.finish(repair, None)
        self.assertFalse(edited)
        self.assertEqual(repair.calls, ["A"])
        self.assertEqual(b"".join(out) + tail, b"".join(frames))


class IncompleteTests(unittest.TestCase):
    def run_incomplete(self, frames: list[bytes]) -> None:
        state, out = _drive(frames)
        repair = _Repair()
        tail, edited = state.finish(repair, None)
        self.assertEqual(edited, False)
        self.assertEqual(repair.calls, [])
        self.assertEqual(b"".join(out) + tail, b"".join(frames))

    def test_no_finish_frame(self) -> None:
        self.run_incomplete([_frame(_role()), _frame(_content("A")), DONE])

    def test_no_done_frame(self) -> None:
        self.run_incomplete([_frame(_role()), _frame(_content("A")), _frame(_finish())])

    def test_empty_assembled_content(self) -> None:
        self.run_incomplete([_frame(_role()), _frame(_finish()), DONE])


class MalformedTests(unittest.TestCase):
    def _check_raw(self, body: bytes) -> None:
        repair = _Repair()
        final, edited = transform(body, repair, None)
        self.assertEqual(final, body)
        self.assertFalse(edited)
        self.assertEqual(repair.calls, [])

    def test_malformed_bodies_are_byte_identical(self) -> None:
        role = _frame(_role())
        content = _frame(_content("A"))
        cases = [
            b"event: delta\ndata: " + chat_completion.safe_chat_dumps(_role()) + b"\n\n",
            b"data: " + chat_completion.safe_chat_dumps(_role()) + b"\ndata: {}\n\n",
            b"data: [1,2]\n\n",
            b'data: {"id":1,"id":2}\n\n',
            b'data: {"created": Infinity}\n\n',
            b'data: {"object":"chat.completion.chunk","choices":'
            b'[{"index":0,"delta":{"content":[1]}}]}\n\n',
            b'data: {"object":"chat.completion.chunk","choices":[{"index":0,"delta":"x"}]}\n\n',
            b'data: {"object":"chat.completion.chunk","choices":'
            b'[{"index":0,"delta":{},"finish_reason":3}]}\n\n',
            b'data: {"object":"chat.completion","choices":'
            b'[{"index":0,"delta":{"content":"A"}}]}\n\n',
            b"data: \xff\n\n",
            role + DONE + DONE,
            role + DONE + content,
            _frame(_chunk(id="a")) + _frame(_chunk(id="b", delta={"content": "A"})),
            b'data: {"object":"chat.completion.chunk","choices":[]}',  # unterminated
        ]
        for body in cases:
            with self.subTest(body=body[:48]):
                self._check_raw(body)


class LogprobsTests(unittest.TestCase):
    def test_choice_logprobs_stripped_on_eligible_reencode(self) -> None:
        content = _content("Besedilo")
        content["choices"][0]["logprobs"] = {"content": []}
        content["logprobs"] = "top"
        content["choices"][0]["delta"]["logprobs"] = "delta"
        frames = [_frame(_role()), _frame(content), _frame(_finish()), DONE]
        state, out = _drive(frames)
        tail, edited = state.finish(_Repair(), None)
        self.assertFalse(edited)
        first = _parse(_frames(tail)[0])
        choice = first["choices"][0]
        self.assertNotIn("logprobs", choice)
        self.assertEqual(first["logprobs"], "top")
        self.assertEqual(choice["delta"]["logprobs"], "delta")

    def test_choice_logprobs_stripped_on_zero_review_tool_path(self) -> None:
        tool = _chunk(delta={"tool_calls": [], "content": None})
        tool["choices"][0]["logprobs"] = {"content": []}
        body = _frame(_role()) + _frame(tool) + DONE
        repair = _Repair()
        final, edited = transform(body, repair, None)
        self.assertEqual(repair.calls, [])
        self.assertFalse(edited)
        frames = _frames(final)
        self.assertEqual(frames[0], _frame(_role()))
        self.assertNotIn("logprobs", _parse(frames[1])["choices"][0])
        self.assertEqual(frames[2], DONE)

    def test_normalize_strips_only_and_keeps_malformed_raw(self) -> None:
        chunk = _chunk(delta={"content": "A"})
        chunk["choices"][0]["logprobs"] = {"content": []}
        body = _frame(chunk)
        result = normalize(body)
        self.assertNotIn(b'"logprobs"', result)
        expected = _chunk(delta={"content": "A"})
        self.assertEqual(_frames(result), [_frame(expected)])
        self.assertEqual(normalize(b"data: \xff\n\n"), b"data: \xff\n\n")
        self.assertEqual(normalize(b"data: [1]\n\n"), b"data: [1]\n\n")


class ExceptionFallbackTests(unittest.TestCase):
    """A failed repair or details hook must not consume the deferred
    records: the stream stays drainable with the original answer
    fields, and no held chunk is mutated before successful assembly."""

    class _Boom:
        def __init__(self) -> None:
            self.calls = 0

        def __call__(self, text: str) -> str:
            self.calls += 1
            raise RuntimeError("review failed")

    class _BoomHook:
        def __init__(self) -> None:
            self.calls = 0

        def __call__(self, original, new, choice_index, content_index):
            self.calls += 1
            raise RuntimeError("ledger failed")

    def test_failed_repair_keeps_records_drainable(self) -> None:
        frames = [
            _frame(_role()),
            _frame(_content("Original")),
            _frame(_finish()),
            DONE,
        ]
        state, out = _drive(frames)
        boom = self._Boom()
        with self.assertRaises(RuntimeError):
            state.finish(boom, None)
        self.assertEqual(boom.calls, 1)
        # No success, no consumption: drain delivers the ORIGINAL held
        # frames byte-identical, and the stream is complete.
        tail = state.drain()
        self.assertEqual(tail, frames[1] + frames[2] + DONE)
        self.assertEqual(b"".join(out) + tail, b"".join(frames))
        self.assertEqual(state.finish(_Repair(), None), (b"", False))

    def test_failed_details_hook_keeps_records_drainable(self) -> None:
        frames = [
            _frame(_content("X")),
            _frame(_finish()),
            DONE,
        ]
        state, out = _drive(frames)
        hook = self._BoomHook()
        with self.assertRaises(RuntimeError):
            state.finish(_Repair(), hook)
        self.assertEqual(hook.calls, 1)
        # The finish frame was not mutated by the failed attach: drain
        # returns the raw original frames.
        tail = state.drain()
        self.assertEqual(tail, frames[0] + frames[1] + DONE)
        self.assertEqual(b"".join(out) + tail, b"".join(frames))

    def test_retry_after_failed_finish_still_repairs_correctly(self) -> None:
        frames = [
            _frame(_role()),
            _frame(_content("A")),
            _frame(_content("B")),
            _frame(_finish()),
            DONE,
        ]
        state, _out = _drive(frames)
        with self.assertRaises(RuntimeError):
            state.finish(self._Boom(), None)
        # A successful finish afterwards sees the untouched records:
        # whole text in the first content frame, the rest dropped,
        # metadata on the finish frame.
        tail, edited = state.finish(_Repair("AB-fixed"), _Details({"v": 1}))
        self.assertTrue(edited)
        tail_frames = _frames(tail)
        self.assertEqual(len(tail_frames), 4)
        self.assertEqual(
            _parse(tail_frames[0])["choices"][0]["delta"],
            {"content": "AB-fixed"},
        )
        self.assertEqual(_parse(tail_frames[1])["choices"][0]["delta"], {})
        self.assertEqual(_parse(tail_frames[2])[repair_details.FIELD_NAME], {"v": 1})
        self.assertEqual(tail_frames[3], DONE)


class DrainTests(unittest.TestCase):
    def test_drain_flushes_held_without_review(self) -> None:
        role = _frame(_role())
        mixed = _frame(_mixed("R", "C"))
        state, out = _drive([role, mixed])
        self.assertEqual(out[0], role)
        residual = b"data: " + chat_completion.safe_chat_dumps(_content("C")) + b"\n\n"
        self.assertEqual(state.drain(), residual)
        # No replay of the projected reasoning; feed after drain is a
        # plain R3-aware passthrough; finish after drain is a no-op.
        self.assertNotIn(b'"R"', residual)
        finish = _frame(_finish())
        self.assertEqual(state.feed(finish), finish)
        self.assertEqual(state.finish(_Repair(), None), (b"", False))

    def test_drain_after_one_way_passthrough_is_empty(self) -> None:
        tool = _chunk(delta={"tool_calls": [], "content": None})
        frames = [_frame(_role()), _frame(tool), DONE]
        state, _out = _drive(frames)
        self.assertEqual(state.drain(), b"")


class ConvenienceTests(unittest.TestCase):
    def test_transform_matches_incremental_state(self) -> None:
        frames = [
            _frame(_role()),
            _frame(_mixed("Premislek: ", "Zd")),
            _frame(_content("ravo!")),
            _frame(_finish()),
            DONE,
        ]
        body = b"".join(frames)
        state = ChatSSEState()
        prefix = b"".join(state.feed(frame) for frame in frames)
        manual_tail, manual_edited = state.finish(_Repair("Dober dan!"), None)
        self.assertEqual(
            transform(body, _Repair("Dober dan!"), None),
            (prefix + manual_tail, manual_edited),
        )

    def test_transform_appends_unterminated_tail_after_state_tail(self) -> None:
        body = _frame(_role()) + _frame(_content("A")) + _frame(_finish()) + DONE + b"truncated"
        final, edited = transform(body, _Repair(), None)
        self.assertFalse(edited)
        self.assertEqual(final, body)

    def test_normalize_equals_no_repair_drain(self) -> None:
        frames = [_frame(_role()), _frame(_content("A")), _frame(_finish()), DONE]
        state, out = _drive(frames)
        expected = b"".join(out) + state.drain()
        self.assertEqual(normalize(b"".join(frames)), expected)


class _ChatListenerBase(unittest.TestCase):
    """Actual-listener bootstrap reusing the primary's harness parts
    (tests.test_chat_completion.ChatUpstream + the scripted reviewer
    transport): real proxy server, real upstream HTTP server, scripted
    real reviewer, real corpus.  No primary file is edited."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        ChatUpstream.source = b"chat upstream body"
        ChatUpstream.status = 200
        ChatUpstream.content_type = "text/event-stream"
        ChatUpstream.recorded = []
        ChatUpstream.stream_gate = None
        ChatUpstream.chunk_written = None
        ChatUpstream.extra_headers = []
        _FakeUpstream.recorded = []
        _FakeUpstream.status = 200
        _FakeUpstream.delay = 0.0
        _FakeUpstream.payload = _review_payload(_EDIT_T0_KEEP_T1)
        self.main = ThreadingHTTPServer(("127.0.0.1", 0), ChatUpstream)
        self.review = ThreadingHTTPServer(("127.0.0.1", 0), _FakeUpstream)
        reviewer = ResponsesReviewer(
            f"http://127.0.0.1:{self.review.server_port}/v1",
            "synthetic",
            api_key="review-key",
            policy=TWO_TARGET_FIXTURE_POLICY,
        )
        self.engine = proxy.RepairEngine(
            _build_corpus(Path(self.temp.name)),
            reviewer,
            pandoc=_real_spec(),
            policy=TWO_TARGET_FIXTURE_POLICY,
        )
        self.proxy = proxy.ConceptProxy(
            ("127.0.0.1", 0),
            f"http://127.0.0.1:{self.main.server_port}/v1",
            self.engine,
            passthrough_mode=True,
        )
        self.servers = [self.proxy, self.main, self.review]
        self.threads = []
        for server in self.servers:
            thread = threading.Thread(target=server.serve_forever)
            thread.start()
            self.threads.append(thread)

    def tearDown(self):
        for server in self.servers:
            server.shutdown()
            server.server_close()
        for thread in self.threads:
            thread.join(5)
            self.assertFalse(thread.is_alive())
        self.temp.cleanup()

    def chunk(self, index=None, delta=None, finish=None, **extra) -> str:
        value = {
            "id": "chatcmpl-9",
            "object": "chat.completion.chunk",
            "created": 123,
            "model": "synthetic",
            "choices": [
                {
                    "index": index if index is not None else 0,
                    "delta": delta if delta is not None else {},
                    **({"finish_reason": finish} if finish is not None else {}),
                }
            ],
        }
        value.update(extra)
        return "data: " + json.dumps(value, ensure_ascii=False) + "\n\n"

    def chat_body(self, **extra) -> bytes:
        payload = {
            "model": "synthetic",
            "messages": [{"role": "user", "content": "Pozdrav."}],
        }
        payload.update(extra)
        return json.dumps(payload, ensure_ascii=False).encode()


class CaptureCapListenerTests(_ChatListenerBase):
    """PR43 capture-cap at the actual listener: beyond
    MAIN_BODY_MAX_BYTES the answer continuation is RAW with an exact
    no-loss tail (every upstream byte reaches the client) and zero
    review."""

    def test_cap_raw_continuation_exact_no_loss_tail(self) -> None:
        # The single content frame spans the cap: the cap trips MID
        # frame, so no re-encoding can happen after the cap - the
        # client must receive the exact upstream body.
        padding = "x" * (MAIN_BODY_MAX_BYTES + 65_536)
        source = (
            self.chunk(delta={"role": "assistant"})
            + self.chunk(delta={"reasoning": "Premislek: "})
            + self.chunk(delta={"content": padding})
            + self.chunk(delta={}, finish="stop")
            + "data: [DONE]\n\n"
        ).encode("utf-8")
        self.assertLess(MAIN_BODY_MAX_BYTES, len(source))
        ChatUpstream.source = source
        client = http.client.HTTPConnection("127.0.0.1", self.proxy.server_port, timeout=60)
        client.request("POST", "/v1/chat/completions", body=self.chat_body(stream=True))
        response = client.getresponse()
        self.assertEqual(response.status, 200)
        received = b""
        while True:
            piece = response.read1(65536)
            if not piece:
                break
            received += piece
        client.close()
        # Exact no loss: byte-identical to the upstream body.
        self.assertEqual(received, source)
        # No review on the cap path; exactly one upstream request.
        self.assertEqual(_FakeUpstream.recorded, [])
        self.assertEqual(len(ChatUpstream.recorded), 1)


class CancellationListenerTests(_ChatListenerBase):
    """Downstream cancellation before review at the actual listener:
    a client FIN while the upstream is still held open must suppress
    the shared engine entirely (the handler checks the cancellation
    scope before finish(), so the engine never starts)."""

    def test_downstream_cancellation_before_review(self) -> None:
        first = (
            self.chunk(delta={"role": "assistant"}) + self.chunk(delta={"reasoning": "Premislek: "})
        ).encode("utf-8")
        rest = (
            self.chunk(delta={"content": "Odgovor"})
            + self.chunk(delta={}, finish="stop")
            + "data: [DONE]\n\n"
        ).encode("utf-8")
        ChatUpstream.source = first + rest
        gate = threading.Event()
        ChatUpstream.stream_gate = gate
        ChatUpstream.chunk_written = threading.Event()
        # The pre-gate slice covers the role + reasoning frames.
        ChatUpstream.chunk_split = len(first)
        client = socket.create_connection(("127.0.0.1", self.proxy.server_port), timeout=30)
        try:
            body = self.chat_body(stream=True)
            head = (
                b"POST /v1/chat/completions HTTP/1.1\r\n"
                b"Host: 127.0.0.1\r\n"
                b"Content-Type: application/json\r\n"
                + f"Content-Length: {len(body)}\r\n".encode("ascii")
                + b"\r\n"
            )
            client.sendall(head + body)
            self.assertTrue(ChatUpstream.chunk_written.wait(15))
            # Wait until the client has actually received the early
            # reasoning (live streaming happened before cancellation).
            received = b""
            client.settimeout(20)
            deadline = time.monotonic() + 20
            while b"Premislek: " not in received and time.monotonic() < deadline:
                try:
                    piece = client.recv(65536)
                except (TimeoutError, OSError):
                    continue
                if not piece:
                    break
                received += piece
            self.assertIn(b"Premislek: ", received)
            # Downstream cancellation while the upstream is still open:
            client.shutdown(socket.SHUT_WR)
            # The disconnect watcher (50 ms slice) plus margin: the
            # cancelled scope must be observed before any review.
            time.sleep(1.5)
            self.assertEqual(_FakeUpstream.recorded, [])
            gate.set()  # the upstream now completes the answer
            time.sleep(1.0)
            # Still no review: the engine never started on this
            # request, even though the answer eventually completed.
            self.assertEqual(_FakeUpstream.recorded, [])
            # The proxy closes the cancelled connection.
            client.settimeout(10)
            while True:
                try:
                    piece = client.recv(65536)
                except TimeoutError:
                    self.fail("proxy did not close the cancelled connection")
                except OSError:
                    break
                if not piece:
                    break
        finally:
            client.close()


if __name__ == "__main__":
    unittest.main()

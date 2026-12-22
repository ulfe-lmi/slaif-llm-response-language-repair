"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE.

Order 053-a focused tests: the opt-in Markdown marking of the
delivered repair spans.

Unit layer: the pure marking module - the three styles, exact
original-to-delivered coordinate mapping (Unicode, length changes,
partial overlap), the conservative boundary guards (adjacent and
interior delimiters, whitespace edges, newlines), the gap and
abutting-different-style regressions from the independent review,
the coordinate-basis metadata copy semantics and the bounded
worst-case size input.

Integration layer: the actual runnable chain (real TCP client -> real
ConceptProxy, strict-JSON Responses route and transparent Chat route,
real RepairEngine with the pinned Pandoc 3.7.0.2, real read-only tiny
SQLite corpus, real runtime detection and acceptance, real reviewer
transport) covering: the config default (off keeps the wire
identical), detection without review (cap-truncated and rejected
spans -> italic), accepted edit/overlap (bold italic), the detection-
only cap-truncation in the same answer, Unicode, protected code-span
text and the guard fail-closed fallback (unmarked, metadata intact).
No live model calls: synthetic text only, fake keys only.
"""

from __future__ import annotations

import http.client
import json
import socket
import sqlite3
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import markdown_marking  # noqa: E402
import proxy  # noqa: E402
import repair_details as rd  # noqa: E402
from qwen_client import ResponsesReviewer  # noqa: E402
from tests.test_chat_completion import ChatUpstream  # noqa: E402
from tests.test_responses_contract import (  # noqa: E402
    _EDIT_T0_KEEP_T1,
    TWO_TARGET_FIXTURE_POLICY,
    _review_payload,
)
from tests.test_review_batch import (  # noqa: E402
    TEXT,
    _build_corpus,
    _contract_body,
    _FakeUpstream,
    _real_spec,
)
from tests.test_scaled_review_integration import (  # noqa: E402
    _Harness,
    _post_to_proxy,
    _read_http_response,
)

#: The standard two-occurrence fixture answer (test_review_batch TEXT).
_MARKED_BOTH_KEPT = (
    "To je *presenetliv* zapisano, to je *presenetliv* zapisano."
)
#: t0 accepted (bold on the edited word, detection + edit overlap =
#: bold italic), t1 detected but never reviewed (cap-truncated, italic).
_MARKED_EDIT_T0 = (
    "To je ***tako*** zapisano, to je *presenetliv* zapisano."
)


def _edits(*items: tuple[int, int, str, int]) -> list[dict[str, object]]:
    """Built-details edit dicts from (original_start, original_end,
    replacement, repaired_start) tuples."""
    return [
        {
            "original_start": ost,
            "original_end": oen,
            "replacement": rep,
            "repaired_start": rst,
            "repaired_end": rst + len(rep),
        }
        for ost, oen, rep, rst in items
    ]


class MarkingUnitTests(unittest.TestCase):
    """The pure module: styles, mapping, guards, metadata."""

    def test_italic_detection_only(self) -> None:
        self.assertEqual(markdown_marking.mark("foo bar baz", [(0, 3)], []), "*foo* bar baz")

    def test_bold_edit_only(self) -> None:
        # An accepted edit with NO detection span on the same region:
        # bold on the exact delivered replacement interval.  Original
        # "abb": edit (2,3) "b" -> "bb" (delivered "abbb"; the
        # replacement sits at delivered (2,4)).
        result = markdown_marking.mark("abbb", [], _edits((2, 3, "bb", 2)))
        self.assertEqual(result, "ab**bb**")

    def test_bold_italic_overlap(self) -> None:
        # Detection span exactly covering the accepted edit: bold
        # italic on the same interval.  The detection span is in
        # ORIGINAL coordinates (the 11-codepoint original word).
        result = markdown_marking.mark(
            "tako", [(0, 11)], _edits((0, 11, "tako", 0))
        )
        self.assertEqual(result, "***tako***")

    def test_gap_between_spans_never_marked(self) -> None:
        # Independent review regression: a gap between two styled
        # regions stays exact (the merge never bridges it).
        result = markdown_marking.mark("foo gap bar", [(0, 3), (8, 11)], [])
        self.assertEqual(result, "*foo* gap *bar*")

    def test_recurrent_membership_after_gap_starts_new_interval(self) -> None:
        result = markdown_marking.mark("a b a", [(0, 1), (4, 5)], [])
        self.assertEqual(result, "*a* b *a*")

    def test_abutting_different_styles_skip_both(self) -> None:
        # Independent review regression: abutting differently styled
        # intervals would concatenate 4-5 delimiter stars at the
        # shared boundary - not proved, so both are skipped and the
        # exact boundary text is preserved.
        result = markdown_marking.mark(
            "foobar", [(0, 3)], _edits((3, 6, "bar", 3))
        )
        self.assertIsNone(result)

    def test_abutting_same_style_merges(self) -> None:
        # Same membership abutting: one maximal interval, one pair of
        # delimiters around the union.
        result = markdown_marking.mark("foobar", [(0, 3), (3, 6)], [])
        self.assertEqual(result, "*foobar*")

    def test_partial_overlap_with_edit_drops_span(self) -> None:
        # Original "a zz q" (a0, ' '1, z2, z3, ' '4, q5): edit
        # (2,4) "zz" -> "xy" (delivered "a xy q").  Span (1,3) " z"
        # PARTIALLY overlaps the edit -> no provable delivered image
        # -> dropped; the clean spans (0,1) "a" and (5,6) "q" still
        # mark, and the edit interval marks bold.
        result = markdown_marking.mark(
            "a xy q", [(0, 1), (1, 3), (5, 6)], _edits((2, 4, "xy", 2))
        )
        self.assertEqual(result, "*a* **xy** *q*")

    def test_span_inside_replaced_region_dropped(self) -> None:
        # Original "azzt": edit (1,3) "zz" -> "xy" (delivered
        # "axyt").  Span (1,2) "z" sits INSIDE the replaced region ->
        # dropped; only the edit interval marks (bold, no detection
        # coverage, so no bold italic).
        result = markdown_marking.mark("axyt", [(1, 2)], _edits((1, 3, "xy", 1)))
        self.assertEqual(result, "a**xy**t")

    def test_length_change_mapping(self) -> None:
        # Original "xx zz wxy yy": edit (6,9) "wxy" -> "bbbb"
        # (delivered "xx zz bbbb yy"); the disjoint detection span
        # maps by the exact length delta and both intervals mark.
        result = markdown_marking.mark(
            "xx zz bbbb yy", [(3, 5)], _edits((6, 9, "bbbb", 6))
        )
        self.assertEqual(result, "xx *zz* **bbbb** yy")

    def test_edits_after_span_shift_only_end(self) -> None:
        # A contained edit moves the delivered end, a following edit
        # moves nothing: the union of both deltas must be exact.
        # Original "a zz ww": edit (5,7) "ww" -> "xxxx" (delivered
        # "a zz xxxx"); the disjoint span (2,4) "zz" maps unchanged
        # and the delivered edit interval marks bold.
        result = markdown_marking.mark(
            "a zz xxxx", [(2, 4)], _edits((5, 7, "xxxx", 5))
        )
        self.assertEqual(result, "a *zz* **xxxx**")

    def test_unicode_preserved(self) -> None:
        # "Občina" is 6 code points (č is one): the word sits at
        # (10, 22).
        result = markdown_marking.mark("Občina je presenetljiv", [(10, 22)], [])
        self.assertEqual(result, "Občina je *presenetljiv*")

    def test_adjacent_existing_delimiter_guard(self) -> None:
        # The character immediately before the span is a delimiter:
        # the insertion is ambiguous -> the span is skipped.
        self.assertIsNone(markdown_marking.mark("foo *bar*", [(4, 7)], []))
        self.assertIsNone(markdown_marking.mark("foo *bar", [(4, 7)], []))
        self.assertIsNone(markdown_marking.mark("foo _bar_", [(4, 7)], []))

    def test_interior_delimiter_guard(self) -> None:
        # A delimiter inside the span text means the region already
        # participates in emphasis parsing -> skipped.
        self.assertIsNone(markdown_marking.mark("a b*c d", [(2, 5)], []))
        self.assertIsNone(markdown_marking.mark("a b`c d", [(2, 5)], []))
        self.assertIsNone(markdown_marking.mark("a b[c d", [(2, 5)], []))
        self.assertIsNone(markdown_marking.mark("a b]c d", [(2, 5)], []))

    def test_whitespace_edge_guard(self) -> None:
        # Whitespace at a span edge would change the emphasis
        # boundary -> skipped.  "a bar x": (1,4) " ba" starts with
        # whitespace; (3,6) "ar " ends with whitespace.
        self.assertIsNone(markdown_marking.mark("a bar x", [(1, 4)], []))
        self.assertIsNone(markdown_marking.mark("a bar x", [(3, 6)], []))
        self.assertIsNone(markdown_marking.mark("a bar x", [(1, 3)], []))

    def test_newline_guard(self) -> None:
        self.assertIsNone(markdown_marking.mark("ab\ncd", [(0, 4)], []))
        self.assertIsNone(markdown_marking.mark("ab\r\ncd", [(0, 5)], []))

    def test_empty_and_degenerate_spans(self) -> None:
        self.assertIsNone(markdown_marking.mark("", [(0, 1)], []))
        self.assertIsNone(markdown_marking.mark("abc", [], []))
        self.assertIsNone(markdown_marking.mark("abc", [(2, 2)], []))
        self.assertIsNone(markdown_marking.mark("abc", [(3, 1)], []))
        self.assertIsNone(markdown_marking.mark("abc", [(0, 9)], []))
        self.assertIsNone(markdown_marking.mark(123, [(0, 1)], []))

    def test_unavailable_details_fail_closed(self) -> None:
        # Any incomplete ledger (missing, wrong shape, non-int
        # coordinate, non-str replacement) disables the marking.
        self.assertIsNone(markdown_marking.mark("abc", [(0, 3)], None))
        self.assertIsNone(markdown_marking.mark("abc", [(0, 3)], "complete"))
        self.assertIsNone(markdown_marking.mark("abc", [(0, 3)], {"bad": 1}))
        self.assertIsNone(
            markdown_marking.mark("abc", [(0, 3)], [{"original_start": "0"}])
        )
        self.assertIsNone(
            markdown_marking.mark(
                "abc", [(0, 3)], [{"original_start": True, "original_end": 1,
                                    "replacement": "b", "repaired_start": 0,
                                    "repaired_end": 1}]
            )
        )

    def test_with_coordinate_basis_copy_semantics(self) -> None:
        base: dict[str, object] = {"status": "complete", "edits": []}
        marked = markdown_marking.with_coordinate_basis(base, True)
        self.assertIsNot(marked, base)
        self.assertEqual(base, {"status": "complete", "edits": []})
        self.assertEqual(
            marked["coordinate_basis"], markdown_marking.COORDINATE_BASIS_PRE_FORMAT
        )
        self.assertIs(
            markdown_marking.with_coordinate_basis(base, False), base
        )

    def test_worst_case_bytes_monotonic(self) -> None:
        small = rd.worst_case_bytes({"status": "complete", "edits": []})
        big = rd.worst_case_bytes(
            {"status": "complete", "edits": [{"replacement": "ž" * 500}]}
        )
        self.assertGreater(small, 0)
        self.assertGreater(big, small)


class ResponsesDisplayIntegrationTests(unittest.TestCase):
    """The actual strict-JSON Responses chain with the real engine,
    real pinned Pandoc, real corpus and real detection."""

    def setUp(self) -> None:
        self.records: list[dict[str, object]] = []
        self.observed = threading.Event()
        self.harness: _Harness | None = None

    def tearDown(self) -> None:
        if self.harness is not None:
            self.harness.close()

    def _answer_and_details(
        self, body: bytes
    ) -> tuple[str, dict[str, object] | None]:
        value = json.loads(body.decode("utf-8"))
        text = value["output"][0]["content"][0]["text"]
        return text, value.get("llm_language_repair")

    def test_default_display_off_keeps_wire_unchanged(self) -> None:
        # Config default: no [display] selection on the engine - the
        # accepted edit is delivered WITHOUT any delimiter insertion
        # and the metadata carries no coordinate-basis field.
        self.harness = _Harness(TEXT, self.records, self.observed)
        status, _headers, body = self.harness.exchange()
        self.assertEqual(status, 200)
        text, details = self._answer_and_details(body)
        self.assertEqual(
            text, "To je tako zapisano, to je presenetliv zapisano."
        )
        self.assertNotIn("*", text)
        self.assertEqual(cast_details(details)["status"], "complete")
        self.assertNotIn("coordinate_basis", details)

    def test_detection_without_review_marks_italic(self) -> None:
        # Both targets reviewed, both REJECTED (keep-true): zero
        # accepted edits, the answer text stays exact, and every
        # detection span is marked italic (detection-only coverage).
        self.harness = _Harness(
            TEXT,
            self.records,
            self.observed,
            policy=TWO_TARGET_FIXTURE_POLICY,
            display_mark_spans=True,
        )
        self.harness.reviewer.keep = True
        status, _headers, body = self.harness.exchange()
        self.assertEqual(status, 200)
        text, details = self._answer_and_details(body)
        self.assertEqual(text, _MARKED_BOTH_KEPT)
        cast = cast_details(details)
        self.assertEqual(cast["status"], "complete")
        self.assertEqual(cast["edits"], [])
        self.assertEqual(cast["coordinate_basis"], "pre_format_delivered")
        self.assertEqual(len(self.harness.reviewer.requests), 1)

    def test_accepted_edit_overlap_and_cap_truncated_detection(self) -> None:
        # Display on with the DEFAULT policy: the length-scaled cap
        # admits ONE target (t0), so exactly one review call happens;
        # t0 is accepted (detection + edit overlap -> bold italic on
        # the exact delivered replacement) while t1 - detected but
        # never reviewed (cap-truncated) - is italic.  The repaired_*
        # coordinates stay the pre-format proof.
        self.harness = _Harness(
            TEXT, self.records, self.observed, display_mark_spans=True
        )
        status, _headers, body = self.harness.exchange()
        self.assertEqual(status, 200)
        text, details = self._answer_and_details(body)
        self.assertEqual(text, _MARKED_EDIT_T0)
        cast = cast_details(details)
        self.assertEqual(cast["status"], "complete")
        self.assertEqual(cast["original_text"], TEXT)
        self.assertEqual(cast["coordinate_basis"], "pre_format_delivered")
        self.assertEqual(len(cast["edits"]), 1)
        edit = cast["edits"][0]
        start = TEXT.find("presenetliv")
        self.assertEqual(edit["original_start"], start)
        self.assertEqual(edit["original_end"], start + len("presenetliv"))
        # The repaired coordinates refer to the PRE-FORMAT delivered
        # text (the unformatted repaired answer), not the marked wire
        # bytes: "tako" at (6, 10) of the unformatted text.
        self.assertEqual(edit["repaired_start"], start)
        self.assertEqual(edit["repaired_end"], start + len("tako"))
        # No extra detector or reviewer call: the marking reuses the
        # actual pre-selection observation of the one detection pass.
        self.assertEqual(len(self.harness.reviewer.requests), 1)

    def test_unicode_answer_marked(self) -> None:
        # A Unicode answer with a corpus-known Unicode filler: the
        # exact span maps and marks while every grapheme outside the
        # inserted delimiter runs is preserved.
        def unicode_corpus(root: Path) -> Path:
            db = _build_corpus(root)
            connection = sqlite3.connect(db)
            connection.execute("INSERT INTO unigram VALUES ('čudno', 100)")
            connection.commit()
            connection.close()
            return db

        answer = "To je presenetliv zapisano, čudno je."
        self.harness = _Harness(
            answer,
            self.records,
            self.observed,
            display_mark_spans=True,
            corpus_factory=unicode_corpus,
        )
        status, _headers, body = self.harness.exchange()
        self.assertEqual(status, 200)
        text, details = self._answer_and_details(body)
        self.assertEqual(text, "To je ***tako*** zapisano, čudno je.")
        cast = cast_details(details)
        self.assertEqual(cast["status"], "complete")
        self.assertEqual(cast["original_text"], answer)
        self.assertEqual(cast["coordinate_basis"], "pre_format_delivered")

    def test_protected_code_span_stays_unmarked(self) -> None:
        # The suspicious word inside a protected code span is never
        # detected (pandoc structure interval): zero review calls,
        # zero spans, the answer and its metadata are unchanged.
        answer = "To je `presenetliv` zapisano."
        self.harness = _Harness(
            answer, self.records, self.observed, display_mark_spans=True
        )
        status, _headers, body = self.harness.exchange()
        self.assertEqual(status, 200)
        text, details = self._answer_and_details(body)
        self.assertEqual(text, answer)
        cast = cast_details(details)
        self.assertEqual(cast["status"], "complete")
        self.assertEqual(cast["edits"], [])
        self.assertNotIn("coordinate_basis", details)
        self.assertEqual(len(self.harness.reviewer.requests), 0)

    def test_guard_skip_fails_closed_to_unmarked(self) -> None:
        # The detected span abuts an existing delimiter in the
        # delivered text: the insertion is ambiguous, the span is
        # skipped (never a whole-answer failure) and the metadata
        # stays the unmarked complete object (no coordinate basis).
        def x_known_corpus(root: Path) -> Path:
            db = _build_corpus(root)
            connection = sqlite3.connect(db)
            connection.execute("INSERT INTO unigram VALUES ('x', 100)")
            connection.commit()
            connection.close()
            return db

        answer = "To je presenetliv*x zapisano."
        self.harness = _Harness(
            answer,
            self.records,
            self.observed,
            policy=TWO_TARGET_FIXTURE_POLICY,
            display_mark_spans=True,
            corpus_factory=x_known_corpus,
        )
        self.harness.reviewer.keep = True
        status, _headers, body = self.harness.exchange()
        self.assertEqual(status, 200)
        text, details = self._answer_and_details(body)
        self.assertEqual(text, answer)
        cast = cast_details(details)
        self.assertEqual(cast["status"], "complete")
        self.assertEqual(cast["edits"], [])
        self.assertNotIn("coordinate_basis", details)
        self.assertEqual(len(self.harness.reviewer.requests), 1)


def cast_details(details: object) -> dict[str, object]:
    assert isinstance(details, dict), f"no details object: {details!r}"
    return details


class ChatDisplayIntegrationTests(unittest.TestCase):
    """The transparent Chat route at the actual listener: buffered
    JSON and the held-SSE lifecycle, both with the real engine."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        ChatUpstream.source = b"chat upstream body"
        ChatUpstream.status = 200
        ChatUpstream.content_type = "application/json"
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
            display_mark_spans=True,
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

    def tearDown(self) -> None:
        for server in self.servers:
            server.shutdown()
            server.server_close()
        for thread in self.threads:
            thread.join(5)
            self.assertFalse(thread.is_alive())
        self.temp.cleanup()

    def request(self, body: bytes) -> tuple[int, bytes]:
        client = http.client.HTTPConnection("127.0.0.1", self.proxy.server_port, timeout=20)
        client.request("POST", "/v1/chat/completions", body=body)
        response = client.getresponse()
        result = response.status, response.read()
        client.close()
        return result

    def chat_body(self, **extra: object) -> bytes:
        payload: dict[str, object] = {
            "model": "synthetic",
            "messages": [{"role": "user", "content": "Pozdrav."}],
        }
        payload.update(extra)
        return json.dumps(payload, ensure_ascii=False).encode()

    def upstream_chat_json(self, content: str) -> bytes:
        return json.dumps(
            {
                "id": "chatcmpl-1",
                "object": "chat.completion",
                "created": 123,
                "model": "synthetic",
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": content},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 5, "completion_tokens": 6,
                          "total_tokens": 11},
            },
            ensure_ascii=False,
        ).encode()

    def chunk(self, delta: dict[str, object], finish: str | None = None) -> str:
        choice: dict[str, object] = {"index": 0, "delta": delta}
        if finish is not None:
            choice["finish_reason"] = finish
        value = {
            "id": "chatcmpl-9",
            "object": "chat.completion.chunk",
            "created": 123,
            "model": "synthetic",
            "choices": [choice],
        }
        return "data: " + json.dumps(value, ensure_ascii=False) + "\n\n"

    def test_chat_json_marked_with_pre_format_proof(self) -> None:
        ChatUpstream.source = self.upstream_chat_json(TEXT)
        status, body = self.request(self.chat_body())
        self.assertEqual(status, 200)
        value = json.loads(body)
        # The FINAL delivered content carries the documented styles:
        # t0 accepted (bold italic), t1 kept (detection-only italic).
        self.assertEqual(
            value["choices"][0]["message"]["content"], _MARKED_EDIT_T0
        )
        # The metadata proof stays pre-format: original_text is the
        # EXACT original and the repaired_* coordinates refer to the
        # unformatted repaired answer (the marked wire bytes are not
        # re-proven).
        ext = value["llm_language_repair"]
        self.assertEqual(ext["status"], "complete")
        self.assertEqual(ext["original_text"], TEXT)
        self.assertEqual(ext["coordinate_basis"], "pre_format_delivered")
        edit = ext["edits"][0]
        start = TEXT.find("presenetliv")
        self.assertEqual(edit["repaired_start"], start)
        self.assertEqual(edit["repaired_end"], start + len("tako"))
        # Unrelated fields preserved.
        self.assertEqual(value["id"], "chatcmpl-1")
        self.assertEqual(value["choices"][0]["finish_reason"], "stop")
        self.assertEqual(len(_FakeUpstream.recorded), 1)

    def test_chat_sse_marked_finish_metadata(self) -> None:
        usage_chunk = (
            'data: {"id":"chatcmpl-9","object":"chat.completion.chunk",'
            '"created":123,"model":"synthetic","choices":[],'
            '"usage":{"prompt_tokens":5,"completion_tokens":6,'
            '"total_tokens":11}}\n\n'
        )
        ChatUpstream.content_type = "text/event-stream"
        ChatUpstream.source = (
            self.chunk({"role": "assistant", "content": "To je presenetliv"})
            + self.chunk({"content": " zapisano, to je presenetliv zapisano."})
            + self.chunk({}, finish="stop")
            + usage_chunk
            + "data: [DONE]\n\n"
        ).encode()
        status, body = self.request(self.chat_body(stream=True))
        self.assertEqual(status, 200)
        # Reconstruct the delivered answer from the content deltas:
        # the first content delta carries the FINAL (marked) text and
        # the later content delta is emptied, so the stream
        # reconstructs the marked answer exactly once.
        parts: list[str] = []
        frames: list[dict[str, object] | None] = []
        for line in body.split(b"\n"):
            if not line.startswith(b"data: "):
                continue
            payload = line[6:]
            if payload == b"[DONE]":
                frames.append(None)
                continue
            value = json.loads(payload)
            frames.append(value)
            for choice in value.get("choices", []):
                delta = choice.get("delta")
                if isinstance(delta, dict) and isinstance(delta.get("content"), str):
                    parts.append(delta["content"])
        self.assertEqual("".join(parts), _MARKED_EDIT_T0)
        # The finish record carries the metadata with the explicit
        # pre-format coordinate basis, BEFORE the usage-only chunk
        # and the single [DONE].
        done_positions = [i for i, f in enumerate(frames) if f is None]
        self.assertEqual(len(done_positions), 1)
        finish_positions = [
            i
            for i, f in enumerate(frames)
            if f is not None
            and any(
                isinstance(c, dict) and c.get("finish_reason") == "stop"
                for c in f.get("choices", [])
            )
        ]
        self.assertEqual(len(finish_positions), 1)
        finish_frame = frames[finish_positions[0]]
        self.assertIsNotNone(finish_frame)
        assert finish_frame is not None
        ext = finish_frame.get("llm_language_repair")
        self.assertIsInstance(ext, dict)
        cast = cast_details(ext)
        self.assertEqual(cast["status"], "complete")
        self.assertEqual(cast["original_text"], TEXT)
        self.assertEqual(cast["coordinate_basis"], "pre_format_delivered")
        usage_positions = [
            i
            for i, f in enumerate(frames)
            if f is not None and f.get("usage") is not None and not f.get("choices")
        ]
        self.assertEqual(len(usage_positions), 1)
        self.assertLess(finish_positions[0], usage_positions[0])
        self.assertLess(usage_positions[0], done_positions[0])
        self.assertEqual(len(_FakeUpstream.recorded), 1)


#: Order 053-b (draft): the documented example runtime directive token.
_RUNTIME_TOKEN = "MA77RK66DO55WN"


class RuntimeTriggerIngressTests(unittest.TestCase):
    """Order 053-b (private draft): the request-scoped runtime trigger
    at the actual strict-JSON Responses listener with the real engine."""

    def setUp(self) -> None:
        self.records: list[dict[str, object]] = []
        self.observed = threading.Event()
        self.harness: _Harness | None = None

    def tearDown(self) -> None:
        if self.harness is not None:
            self.harness.close()

    def _post(self, body: bytes) -> tuple[int, dict[str, str], bytes]:
        assert self.harness is not None
        client = socket.create_connection(
            ("127.0.0.1", self.harness.proxy_server.server_port), timeout=20
        )
        try:
            _post_to_proxy(client, body)
            return _read_http_response(client)
        finally:
            client.close()

    def _answer_and_details(
        self, body: bytes
    ) -> tuple[str, dict[str, object] | None]:
        value = json.loads(body.decode("utf-8"))
        text = value["output"][0]["content"][0]["text"]
        return text, value.get("llm_language_repair")

    def _upstream_input(self, index: int = -1) -> object:
        assert self.harness is not None
        recorded = self.harness.main_requests[index]
        return json.loads(recorded["body"].decode("utf-8"))["input"]

    def test_runtime_trigger_stripped_upstream_and_marks_alone(self) -> None:
        # The permanent switch is EXPLICITLY false: the standalone
        # directive line alone activates marking for exactly this
        # request, and the exact token is absent from the forwarded
        # upstream payload.
        self.harness = _Harness(
            TEXT,
            self.records,
            self.observed,
            display_mark_spans=False,
            display_runtime_token=_RUNTIME_TOKEN,
        )
        prompt = "Odgovori v slovenščini.\n" + _RUNTIME_TOKEN
        status, _headers, body = self._post(_contract_body(False, prompt))
        self.assertEqual(status, 200)
        text, details = self._answer_and_details(body)
        self.assertEqual(text, _MARKED_EDIT_T0)
        cast = cast_details(details)
        self.assertEqual(cast["status"], "complete")
        self.assertEqual(cast["coordinate_basis"], "pre_format_delivered")
        self.assertEqual(len(self.harness.reviewer.requests), 1)
        # The forwarded input is the prompt WITHOUT the directive line
        # (line plus its preceding separator newline removed).
        self.assertEqual(self._upstream_input(), "Odgovori v slovenščini.")
        self.assertNotIn(
            _RUNTIME_TOKEN,
            self.harness.main_requests[-1]["body"].decode("utf-8"),
        )

    def test_stock_codex_message_list_trigger_marks(self) -> None:
        # The stock Codex-shaped request, not the string shortcut:
        # the latest role:"user" message carries an input_text part
        # with a MULTILINE prompt and the exact token on an interior
        # line - stripped upstream, answer marked (permanent switch
        # false).
        self.harness = _Harness(
            TEXT,
            self.records,
            self.observed,
            display_mark_spans=False,
            display_runtime_token=_RUNTIME_TOKEN,
        )
        prompt = (
            "Odgovori v sloven\u0161cini.\n"
            + _RUNTIME_TOKEN
            + "\nNato pojasni v dveh stavkih."
        )
        body = json.dumps(
            {
                "model": "m",
                "input": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "input_text", "text": prompt},
                        ],
                    }
                ],
                "store": False,
                "stream": False,
            },
            separators=(",", ":"),
        ).encode()
        status, _headers, resp = self._post(body)
        self.assertEqual(status, 200)
        text, details = self._answer_and_details(resp)
        self.assertEqual(text, _MARKED_EDIT_T0)
        cast = cast_details(details)
        self.assertEqual(cast["status"], "complete")
        self.assertEqual(cast["coordinate_basis"], "pre_format_delivered")
        self.assertEqual(len(self.harness.reviewer.requests), 1)
        # Upstream: the input_text part is the prompt WITHOUT the
        # directive line (interior line removed, both surrounding
        # lines exact); message structure and order preserved.
        upstream = json.loads(
            self.harness.main_requests[-1]["body"].decode("utf-8")
        )
        self.assertEqual(
            upstream["input"],
            [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": (
                                "Odgovori v sloven\u0161cini.\n"
                                "Nato pojasni v dveh stavkih."
                            ),
                        },
                    ],
                }
            ],
        )
        self.assertNotIn(
            _RUNTIME_TOKEN,
            self.harness.main_requests[-1]["body"].decode("utf-8"),
        )

    def test_next_request_unmarked_and_bytes_unchanged(self) -> None:
        # The runtime decision cannot persist across requests: the
        # next request on the same owned proxy, without the directive,
        # is delivered unmarked and forwarded byte-identical.
        self.harness = _Harness(
            TEXT,
            self.records,
            self.observed,
            display_mark_spans=False,
            display_runtime_token=_RUNTIME_TOKEN,
        )
        prompt = "Odgovori v slovenščini.\n" + _RUNTIME_TOKEN
        status, _headers, body = self._post(_contract_body(False, prompt))
        self.assertEqual(status, 200)
        self.assertEqual(self._answer_and_details(body)[0], _MARKED_EDIT_T0)
        plain_body = _contract_body(False, "Odgovori v slovenščini.")
        status, _headers, body = self._post(plain_body)
        self.assertEqual(status, 200)
        text, details = self._answer_and_details(body)
        self.assertEqual(
            text, "To je tako zapisano, to je presenetliv zapisano."
        )
        self.assertNotIn("*", text)
        self.assertNotIn("coordinate_basis", details or {})
        # main_requests accumulates across exchanges: index 1 is the
        # second upstream payload - byte-identical (no rewrite path).
        self.assertEqual(self.harness.main_requests[1]["body"], plain_body)

    def test_older_user_message_token_preserved(self) -> None:
        # The directive counts only in the LATEST user message: a
        # token line in an older user message is plain content - no
        # strip, no marking, byte-identical forward.
        self.harness = _Harness(
            TEXT,
            self.records,
            self.observed,
            display_mark_spans=False,
            display_runtime_token=_RUNTIME_TOKEN,
        )
        body = json.dumps(
            {
                "model": "m",
                "input": [
                    {"role": "user", "content": "Staro.\n" + _RUNTIME_TOKEN},
                    {"role": "user", "content": "Noben token tu."},
                ],
                "store": False,
                "stream": False,
            },
            separators=(",", ":"),
        ).encode()
        status, _headers, resp = self._post(body)
        self.assertEqual(status, 200)
        text, _details = self._answer_and_details(resp)
        self.assertNotIn("*", text)
        self.assertEqual(self.harness.main_requests[-1]["body"], body)

    def test_fenced_and_quoted_token_preserved(self) -> None:
        # A token line inside a fenced code block, or a blockquoted
        # token line, is quoted literal content: no strip, no
        # marking, byte-identical forward.  Includes the parser
        # regression subcase: a 4-backtick opening fence, a
        # 3-backtick line INSIDE it (which must not close the
        # longer fence), the standalone token, then the 4-backtick
        # closing fence - the token must stay protected in the
        # recorded upstream prompt.
        self.harness = _Harness(
            TEXT,
            self.records,
            self.observed,
            display_mark_spans=False,
            display_runtime_token=_RUNTIME_TOKEN,
        )
        prompt = (
            "Poglej blok:\n"
            "```\n"
            + _RUNTIME_TOKEN
            + "\n```\n"
            "> "
            + _RUNTIME_TOKEN
            + "\nDolgi blok:\n"
            + "````\n"
            + "```\n"
            + _RUNTIME_TOKEN
            + "\n````\n"
            "Nadaljuj."
        )
        body = _contract_body(False, prompt)
        status, _headers, resp = self._post(body)
        self.assertEqual(status, 200)
        text, _details = self._answer_and_details(resp)
        self.assertNotIn("*", text)
        self.assertEqual(self.harness.main_requests[-1]["body"], body)
    def test_runtime_disabled_token_is_plain_content(self) -> None:
        # allow_markdown_runtime disabled (the fixture kwarg omitted,
        # i.e. display_runtime_token=None): the token line is ordinary
        # content - no strip, no marking, forwarded byte-identical.
        self.harness = _Harness(TEXT, self.records, self.observed)
        body = _contract_body(
            False, "Odgovori v sloven\u0161cini.\n" + _RUNTIME_TOKEN
        )
        status, _headers, resp = self._post(body)
        self.assertEqual(status, 200)
        text, details = self._answer_and_details(resp)
        self.assertNotIn("*", text)
        self.assertNotIn("coordinate_basis", details or {})
        self.assertEqual(self.harness.main_requests[-1]["body"], body)



class ChatRuntimeTriggerStreamTests(unittest.TestCase):
    """Order 053-b (private draft): the runtime trigger on the
    transparent Chat SSE route, reusing the existing Chat fixture
    (ChatUpstream + _FakeUpstream + real engine + passthrough
    proxy): the exact token line is removed from the latest user
    message before upstream forwarding, the marked answer is
    delivered on the held stream with the permanent switch false,
    and the ordinary next request is unaffected."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        ChatUpstream.source = b"chat upstream body"
        ChatUpstream.status = 200
        ChatUpstream.content_type = "application/json"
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
            display_mark_spans=False,
            # 053-b runtime settings (primary-owned engine names).
            display_runtime_enabled=True,
            display_runtime_token=_RUNTIME_TOKEN,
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

    def tearDown(self) -> None:
        for server in self.servers:
            server.shutdown()
            server.server_close()
        for thread in self.threads:
            thread.join(5)
            self.assertFalse(thread.is_alive())
        self.temp.cleanup()

    def request(self, body: bytes) -> tuple[int, bytes]:
        client = http.client.HTTPConnection(
            "127.0.0.1", self.proxy.server_port, timeout=20
        )
        client.request("POST", "/v1/chat/completions", body=body)
        response = client.getresponse()
        result = response.status, response.read()
        client.close()
        return result

    def chat_body(self, content: str, stream: bool = False) -> bytes:
        return json.dumps(
            {
                "model": "synthetic",
                "messages": [{"role": "user", "content": content}],
                "stream": stream,
            },
            ensure_ascii=False,
        ).encode()

    def chunk(self, delta: dict[str, object], finish: str | None = None) -> str:
        choice: dict[str, object] = {"index": 0, "delta": delta}
        if finish is not None:
            choice["finish_reason"] = finish
        value = {
            "id": "chatcmpl-9",
            "object": "chat.completion.chunk",
            "created": 123,
            "model": "synthetic",
            "choices": [choice],
        }
        return "data: " + json.dumps(value, ensure_ascii=False) + "\n\n"

    def _stream_text(self, body: bytes) -> str:
        parts: list[str] = []
        for line in body.split(b"\n"):
            if not line.startswith(b"data: "):
                continue
            payload = line[6:]
            if payload == b"[DONE]":
                continue
            value = json.loads(payload)
            for choice in value.get("choices", []):
                delta = choice.get("delta")
                if (
                    isinstance(delta, dict)
                    and isinstance(delta.get("content"), str)
                ):
                    parts.append(delta["content"])
        return "".join(parts)

    def test_chat_sse_runtime_trigger_strips_marks_next_untouched(self) -> None:
        usage_chunk = (
            'data: {"id":"chatcmpl-9","object":"chat.completion.chunk",'
            '"created":123,"model":"synthetic","choices":[],'
            '"usage":{"prompt_tokens":5,"completion_tokens":6,'
            '"total_tokens":11}}\n\n'
        )
        ChatUpstream.content_type = "text/event-stream"
        ChatUpstream.source = (
            self.chunk({"role": "assistant", "content": "To je presenetliv"})
            + self.chunk({"content": " zapisano, to je presenetliv zapisano."})
            + self.chunk({}, finish="stop")
            + usage_chunk
            + "data: [DONE]\n\n"
        ).encode()
        # (1) Triggered streaming request: the exact token line is
        # removed from the latest user message upstream (surrounding
        # text exact) and the marked answer is delivered once.
        triggered = self.chat_body(
            "Odgovori v sloven\u0161cini.\n" + _RUNTIME_TOKEN, stream=True
        )
        status, body = self.request(triggered)
        self.assertEqual(status, 200)
        recorded = ChatUpstream.recorded[-1][2]
        self.assertNotIn(_RUNTIME_TOKEN.encode("utf-8"), recorded)
        upstream = json.loads(recorded.decode("utf-8"))
        self.assertEqual(
            upstream["messages"],
            [{"role": "user", "content": "Odgovori v sloven\u0161cini."}],
        )
        self.assertIs(upstream["stream"], True)
        self.assertEqual(self._stream_text(body), _MARKED_EDIT_T0)
        # (2) Ordinary next request on the same proxy: unaffected -
        # forwarded byte-identical and delivered unmarked.
        plain = self.chat_body("Odgovori v sloven\u0161cini.", stream=True)
        status, body = self.request(plain)
        self.assertEqual(status, 200)
        self.assertEqual(ChatUpstream.recorded[-1][2], plain)
        self.assertEqual(
            self._stream_text(body),
            "To je tako zapisano, to je presenetliv zapisano.",
        )


if __name__ == "__main__":
    unittest.main()

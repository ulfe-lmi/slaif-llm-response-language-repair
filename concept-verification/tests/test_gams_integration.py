"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE.

Order 049-a primary integration regressions: the actual runnable chain
with the optional GaMS reviewer - real TCP client -> real ConceptProxy
(strict JSON and SSE modes, real admission/intake/setup/capture) ->
real RepairEngine (pinned Pandoc via CONCEPT_PANDOC, real read-only
tiny SQLite corpus, real runtime detection, real acceptance, real
composed validation) -> real GamsReviewer with its real owned
transport child -> fake main upstream and fake GaMS Chat Completions
endpoint, both synthetic loopback servers OUTSIDE the boundary.
No live model calls: synthetic text only, fake keys only.

Ordered evidence (requirement 5, primary): actual entrypoint
selection (the main() wiring boundary is proven in
test_review_policy.GamsEntrypointWiringTests; this file drives the
SAME constructed object through the full real chain), no Qwen
credential sent even with the GaMS key absent, null and failure
preserve the text, the valid edit lands only on the second repeated
occurrence near Unicode/protected content, and JSON/SSE consistency.
"""

from __future__ import annotations

import contextlib
import json
import os
import socket
import sqlite3
import sys
import tempfile
import threading
import unittest
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import cast

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import proxy  # noqa: E402
import review_policy  # noqa: E402
from batch_review import prepare_targets  # noqa: E402
from gams_reviewer import GamsReviewer, trim_gams_context  # noqa: E402
from tests.test_responses_contract import _json_completed  # noqa: E402
from tests.test_review_batch import (  # noqa: E402
    _contract_body,
    _real_spec,
    _tc_delta,
    _tc_item_done,
    _tc_part_done,
    _tc_raw,
)
from tests.test_scaled_review_integration import (  # noqa: E402
    _hold_until_close,
    _LoopbackServer,
    _post_to_proxy,
    _read_http_request,
    _read_http_response,
    _send_http_response,
)

# ---------------------------------------------------------------------------
# Fixtures (synthetic; every filler word is corpus-known, the only
# legacy-unknown word is the repeated target).
# ---------------------------------------------------------------------------
_TARGET = "presenetliv"
_REPLACEMENT = "tako"
_FILLER_UNIT = "tako je tako zapisano"
_SENTENCE1 = "To je žlahtno presenetliv https://example.com/ž, "
_SENTENCE2 = "to je presenetliv zapisano."


def _two_occurrence_answer() -> str:
    """Deterministic answer with EXACTLY two eligible occurrences and
    total length EXACTLY 1025 original Unicode code points (B = 2,
    two single-target batches at the shipped targets_per_call = 1).

    The first occurrence sits next to multibyte Unicode (``žlahtno``,
    the URL tail ``/ž``) and a protected URL span; the second sits in
    the clean proven corpus context ``je presenetliv zapisano``.
    """
    base = _SENTENCE1 + " " + _SENTENCE2
    gap = 1025 - len(base)
    step = 1 + len(_FILLER_UNIT)  # 22 cp
    fine = 1 + len("tako")  # 5 cp
    if gap <= 0:
        raise AssertionError("fixture base is not below the target length")
    solution = None
    for b in range(0, step):
        rem = gap - fine * b
        if rem >= 0 and rem % step == 0:
            solution = (rem // step, b)
            break
    if solution is None:
        raise AssertionError("fixture tiling cannot reach exactly 1025 code points")
    a, b = solution
    text = _SENTENCE1 + (" " + _FILLER_UNIT) * a + (" tako") * b + " " + _SENTENCE2
    assert len(text) == 1025
    assert text.count(_TARGET) == 2
    return text


def _expected_repaired(answer: str) -> str:
    """Only the SECOND occurrence is edited (the first is rejected at
    acceptance: no supporting replacement-context pair near the
    protected/multibyte site)."""
    first = answer.find(_TARGET)
    second = answer.find(_TARGET, first + 1)
    return answer[:second] + _REPLACEMENT + answer[second + len(_TARGET):]


def _gams_corpus(root: Path) -> Path:
    """Owned tiny real SQLite corpus: the proven acceptance rows plus
    the known multibyte word ``žlahtno`` so it never adds a detection
    candidate; no replacement-context rows exist for the first
    occurrence's neighbors, so its proposal cannot be supported."""
    db = root / "tiny-gams.sqlite"
    connection = sqlite3.connect(db)
    connection.executescript(
        """
        CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE unigram (word TEXT PRIMARY KEY, count INTEGER NOT NULL);
        CREATE TABLE bigram (phrase TEXT PRIMARY KEY, count INTEGER NOT NULL);
        CREATE TABLE trigram (phrase TEXT PRIMARY KEY, count INTEGER NOT NULL);
        CREATE TABLE middle (left_word TEXT, right_word TEXT, middle_word TEXT, count INTEGER,
            PRIMARY KEY(left_word,right_word,middle_word));
        INSERT INTO unigram VALUES
            ('to',100),('je',100),('tako',100),('presenetljiv',50),('zapisano',50),
            ('\u017el\u0061htno',100);
        INSERT INTO bigram VALUES
            ('je tako',20),('tako zapisano',20),('je presenetljiv',20),('je zapisano',20),
            ('je presenetliv',10);
        INSERT INTO trigram VALUES ('to je tako',20),('je tako zapisano',20);
        INSERT INTO middle VALUES ('je','zapisano','tako',20);
        """
    )
    connection.commit()
    connection.close()
    return db


def _gams_content(replacement: str | None) -> str:
    return json.dumps({"replacement": replacement}, ensure_ascii=False)


def _gams_envelope(replacement: str | None, *, finish_reason: str = "stop",
                   refusal: str | None = None) -> bytes:
    message: dict[str, object] = {
        "role": "assistant",
        "content": _gams_content(replacement),
    }
    if refusal is not None:
        message["refusal"] = refusal
    return json.dumps(
        {
            "id": "gams-1",
            "object": "chat.completion",
            "created": 1,
            "model": "gams-12b",
            "choices": [
                {"index": 0, "message": message, "finish_reason": finish_reason}
            ],
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 3,
                "total_tokens": 13,
            },
        },
        ensure_ascii=False,
    ).encode("utf-8")


class _MainState:
    def __init__(self, payload: bytes, content_type: str) -> None:
        self.payload = payload
        self.content_type = content_type
        self.request_event = threading.Event()
        self.released = threading.Event()


def _main_handler(requests: list[dict[str, object]],
                  state: _MainState) -> Callable[[socket.socket], None]:
    def handle(client: socket.socket) -> None:
        line, _headers, body = _read_http_request(client)
        requests.append({"line": line, "body": body})
        state.request_event.set()
        _send_http_response(client, state.payload, state.content_type)
        if _hold_until_close(client, state.released):
            pass

    return handle


class _GamsHarness:
    """One real ConceptProxy (strict mode) with the answer bound to the
    fake main upstream and the REAL GamsReviewer pointed at the dynamic
    fake GaMS Chat Completions endpoint (owned transport child inside
    the boundary, both fakes outside it)."""

    def __init__(
        self,
        answer: str,
        *,
        gams_key: str | None,
        gams_payloads: list[bytes] | bytes,
        stream: bool = False,
    ) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.db = _gams_corpus(Path(self.temp.name))
        if stream:
            completed = _json_completed(answer)
            sse = _tc_raw(
                _tc_delta("m", answer),
                _tc_part_done(text=answer),
                _tc_item_done(parts=[{"type": "output_text", "text": answer}]),
                _sse_completed_event(json.loads(completed.decode("utf-8"))),
            )
            payload, content_type = sse, "text/event-stream"
        else:
            payload, content_type = _json_completed(answer), "application/json"
        self.source = payload
        self.gams_requests: list[dict[str, object]] = []
        self.gams_calls = threading.Event()
        self.gams_payloads = (
            list(gams_payloads) if isinstance(gams_payloads, list) else [gams_payloads]
        )
        self.gams_index = 0
        self.released = threading.Event()
        self.main_requests: list[dict[str, object]] = []
        self.main_state = _MainState(payload, content_type)
        self.main_server = _LoopbackServer(
            "main-upstream", _main_handler(self.main_requests, self.main_state)
        )
        self.gams_server = _LoopbackServer("gams-endpoint", self._gams_handle)
        self.main_server.start()
        self.gams_server.start()
        # The 049-a acceptance regression documents the STRICT corpus
        # approval: explicit true since the shipped default became
        # false under the owner direction of order 050-a.
        self.policy = replace(
            review_policy.DEFAULT_POLICY, post_llm_verification=True
        )
        self.reviewer = GamsReviewer(
            f"http://127.0.0.1:{self.gams_server.port}/v1",
            "gams-12b",
            api_key=gams_key,
            policy=self.policy,
        )
        engine = proxy.RepairEngine(
            self.db, self.reviewer, pandoc=_real_spec(), policy=self.policy
        )
        self.proxy_server = proxy.ConceptProxy(
            ("127.0.0.1", 0),
            f"http://127.0.0.1:{self.main_server.port}",
            engine,
        )
        self.thread = threading.Thread(
            target=self.proxy_server.serve_forever, name="proxy-serve", daemon=False
        )
        self.thread.start()

    def _gams_handle(self, client: socket.socket) -> None:
        line, headers, body = _read_http_request(client)
        self.gams_requests.append({"line": line, "headers": headers, "body": body})
        index = min(self.gams_index, len(self.gams_payloads) - 1)
        self.gams_index += 1
        self.gams_calls.set()
        _send_http_response(client, self.gams_payloads[index], "application/json")
        _hold_until_close(client, self.released)

    def wait_gams_calls(self, count: int) -> bool:
        self.gams_calls.wait(15.0)
        for _ in range(count):
            self.gams_calls.wait(15.0)
        return len(self.gams_requests) >= count

    def exchange(self, stream: bool) -> tuple[int, dict[str, str], bytes]:
        client = socket.create_connection(
            ("127.0.0.1", self.proxy_server.server_port), timeout=30
        )
        try:
            _post_to_proxy(client, _contract_body(stream))
            return _read_http_response(client)
        finally:
            client.close()

    def close(self) -> None:
        self.main_state.released.set()
        self.released.set()
        with contextlib.suppress(Exception):
            self.proxy_server.shutdown()
        with contextlib.suppress(Exception):
            self.proxy_server.server_close()
        for server in (self.main_server, self.gams_server):
            with contextlib.suppress(Exception):
                server.close()
        self.thread.join(8.0)
        self.temp.cleanup()


def _sse_completed_event(response: dict[str, object]) -> bytes:
    return (
        b'{"type":"response.completed","response":'
        + json.dumps(response, ensure_ascii=False).encode("utf-8")
        + b"}"
    )


class GamsContextEdgeTests(unittest.TestCase):
    """R3 context edges at the ORIGINAL 240-boundary window cut: the
    exact coordinate slice may land inside a grapheme-joining sequence
    that only the ACTUAL original resolves (a mark exactly at the
    boundary whose base sits outside, or a base at the boundary whose
    tail sits outside).  The GaMS edge trim inspects the original at
    the cut: incomplete clusters are trimmed inward, complete clusters
    are preserved, and the batch-v1 (no-flag) slices stay byte-
    identical."""

    COMBINING = "\u0301"  # combining acute accent

    def test_before_edge_dangling_mark_dropped(self) -> None:
        target = "bbbbbbb"
        # base char immediately before the window edge, combining mark
        # exactly AT the edge (240 code points before the target).
        before = self.COMBINING + "a" * 239
        text = "e" + before + target + "c" * 300
        start = len("e") + len(before)
        default = prepare_targets(
            text, ((start, start + len(target), target),), (),
            review_policy.DEFAULT_POLICY,
        )
        # batch-v1 (no flag): the raw coordinate slice is unchanged.
        prepared_default = cast(tuple, default)
        self.assertEqual(prepared_default[0].before_target[0], self.COMBINING)
        gams = prepare_targets(
            text, ((start, start + len(target), target),), (),
            review_policy.DEFAULT_POLICY, gams_edge_trim=True,
        )
        prepared = cast(tuple, gams)
        self.assertNotEqual(prepared[0].before_target[0], self.COMBINING)
        self.assertFalse(
            bool(prepared[0].before_target)
            and prepared[0].before_target[0] == self.COMBINING
        )
        self.assertTrue(prepared[0].before_target.endswith("a" * 5))
        pred, _za = trim_gams_context(
            prepared[0].before_target,
            prepared[0].after_target,
            240,
            prepared[0].target,
        )
        self.assertFalse(pred == "" or pred[0] == self.COMBINING)

    def test_after_edge_incomplete_cluster_trimmed_inward(self) -> None:
        from pandoc_protection import grapheme_boundary_sensitive

        target = "bbbbbbb"
        # after window of exactly 240 ending at the bare base "e"; the
        # combining acute sits at 241, OUTSIDE the window.
        after = " " * 239 + "e"
        text = "a" * 300 + target + after + self.COMBINING + " " * 10
        start = 300
        gams = prepare_targets(
            text, ((start, start + len(target), target),), (),
            review_policy.DEFAULT_POLICY, gams_edge_trim=True,
        )
        prepared = cast(tuple, gams)
        # The incomplete cluster is trimmed inward: no bare base at the
        # window edge.
        self.assertFalse(
            bool(prepared[0].after_target)
            and not grapheme_boundary_sensitive(prepared[0].after_target[-1])
            and prepared[0].after_target[-1] == "e"
            and text[start + len(target) + len(prepared[0].after_target)]
            == self.COMBINING,
            "sent za ends with a bare base whose tail is outside",
        )
        self.assertTrue(prepared[0].after_target.endswith(" " * 5))
        _pred, za = trim_gams_context(
            prepared[0].before_target,
            prepared[0].after_target,
            240,
            prepared[0].target,
        )
        self.assertTrue(za.endswith(" "))

    def test_after_edge_complete_cluster_preserved(self) -> None:
        target = "bbbbbbb"
        # complete cluster e+acute at the window edge, space outside.
        after = " " * 238 + "e" + self.COMBINING
        text = "a" * 300 + target + after + " " * 10
        start = 300
        gams = prepare_targets(
            text, ((start, start + len(target), target),), (),
            review_policy.DEFAULT_POLICY, gams_edge_trim=True,
        )
        prepared = cast(tuple, gams)
        self.assertEqual(prepared[0].after_target, after)
        _pred, za = trim_gams_context(
            prepared[0].before_target,
            prepared[0].after_target,
            240,
            prepared[0].target,
        )
        self.assertEqual(za, after)

    def test_cap_cut_inside_cluster_trims_inward(self) -> None:
        from gams_reviewer import trim_gams_context

        # a 500-code-point window (context_codepoints=500) capped at
        # 240, with the cluster straddling the cap cut.
        after = "x" * 239 + "e" + self.COMBINING + "y" * 259
        pred, za = trim_gams_context("p" * 10, after, 240, "bbbbbbb")
        self.assertEqual(za, "x" * 239)
        # a complete cluster strictly inside the kept prefix survives.
        after2 = "x" * 100 + "e" + self.COMBINING + "y" * 398
        _pred, za2 = trim_gams_context("p" * 10, after2, 240, "bbbbbbb")
        self.assertEqual(za2, after2[:240])

    def test_window_edge_clean_windows_unchanged(self) -> None:
        from gams_reviewer import trim_gams_context

        before = "x " * 120  # 240 code points, no sentence end
        target = "bbbbbbb"
        after = "y " * 120
        pred, za = trim_gams_context(before, after, 240, target)
        self.assertEqual(pred, before)
        self.assertEqual(za, after)


    def test_gams_window_capped_at_240_when_configured_larger(self) -> None:
        # Order 049-a R3: on the GaMS route the per-side window is
        # min(240, configured); the batch-v1 slices (no flag) keep the
        # configured window unchanged.
        policy = replace(review_policy.DEFAULT_POLICY, context_codepoints=500)
        target = "bbbbbbb"
        before = "x" * 500
        after = "y" * 500
        text = before + target + after
        start = len(before)
        prepared_default = cast(
            tuple,
            prepare_targets(text, ((start, start + len(target), target),), (), policy),
        )
        self.assertEqual(len(prepared_default[0].before_target), 500)
        self.assertEqual(len(prepared_default[0].after_target), 500)
        prepared = cast(
            tuple,
            prepare_targets(
                text,
                ((start, start + len(target), target),),
                (),
                policy,
                gams_edge_trim=True,
            ),
        )
        self.assertEqual(len(prepared[0].before_target), 240)
        self.assertEqual(len(prepared[0].after_target), 240)
        self.assertTrue(prepared[0].truncated_before)
        self.assertTrue(prepared[0].truncated_after)


class GamsIntegrationTests(unittest.TestCase):
    """Real-chain GaMS regressions (order 049-a, requirement 5)."""

    def setUp(self) -> None:
        configured = os.environ.get("CONCEPT_PANDOC", "").strip()
        if not configured:
            raise unittest.SkipTest("qualified CONCEPT_PANDOC not configured")
        self.harness: _GamsHarness | None = None

    def tearDown(self) -> None:
        if self.harness is not None:
            self.harness.close()

    @staticmethod
    def _answer_text(body: bytes) -> str:
        envelope = json.loads(body.decode("utf-8"))
        return envelope["output"][0]["content"][0]["text"]

    @staticmethod
    def _assert_wire(case: unittest.TestCase, record: dict[str, object], answer: str,
                     occurrence: int) -> None:
        """Exact GaMS wire contract on one actual request record."""
        line = str(record["line"])
        case.assertEqual(line.split(" ")[0], "POST")
        case.assertEqual(line.split(" ")[1], "/v1/chat/completions")
        headers = dict(record["headers"])  # type: ignore[arg-type]
        case.assertEqual(headers.get("content-type"), "application/json")
        body = json.loads(bytes(record["body"]).decode("utf-8"))
        # Exactly the ordered GaMS wire fields, nothing else.
        case.assertEqual(
            list(body.keys()), ["model", "messages", "temperature", "max_tokens", "stream"]
        )
        case.assertEqual(body["model"], "gams-12b")
        case.assertEqual(body["temperature"], 0)
        case.assertEqual(body["max_tokens"], 128)
        case.assertIs(body["stream"], False)
        case.assertEqual(len(body["messages"]), 1)
        message = body["messages"][0]
        case.assertEqual(list(message.keys()), ["role", "content"])
        case.assertEqual(message["role"], "user")
        case.assertIsInstance(message["content"], str)
        pairs = json.loads(
            message["content"], object_pairs_hook=lambda p: p
        )
        # Inner keys in the exact order pred, izraz, za, moznosti.
        case.assertEqual([key for key, _ in pairs], ["pred", "izraz", "za", "moznosti"])
        inner = dict(pairs)
        case.assertEqual(inner["moznosti"], [])
        start = answer.find(_TARGET)
        for _ in range(occurrence):
            start = answer.find(_TARGET, start + 1)
        end = start + len(_TARGET)
        case.assertEqual(inner["izraz"], answer[start:end])
        # pred is a suffix of the before window, za a prefix of the
        # after window, both exact original slices adjacent to the target.
        case.assertTrue(answer.startswith(inner["pred"], start - len(inner["pred"])))
        case.assertEqual(answer[start - len(inner["pred"]):start].endswith(inner["pred"]), True)
        case.assertEqual(answer[end:end + len(inner["za"])], inner["za"])

    def test_edit_only_second_occurrence_near_unicode_and_protected(self) -> None:
        """R5: two repeated eligible occurrences; the valid edit lands
        ONLY on the second one (the first, next to the multibyte
        Unicode word and the protected URL span, is rejected at
        acceptance); the exact GaMS wire is proven on every call."""
        answer = _two_occurrence_answer()
        self.harness = _GamsHarness(
            answer,
            gams_key="fake-gams-key",
            gams_payloads=_gams_envelope(_REPLACEMENT),
        )
        status, _headers, body = self.harness.exchange(stream=False)
        self.assertEqual(status, 200)
        repaired = self._answer_text(body)
        self.assertEqual(repaired, _expected_repaired(answer))
        self.assertEqual(repaired.count(_TARGET), 1)
        # Exactly one edit, at the SECOND occurrence's exact span.
        details = json.loads(body.decode("utf-8"))["llm_language_repair"]
        edits = details["edits"]
        self.assertEqual(len(edits), 1)
        second = answer.find(_TARGET, answer.find(_TARGET) + 1)
        self.assertEqual(
            edits[0],
            {
                "original_start": second,
                "original_end": second + len(_TARGET),
                "repaired_start": second,
                "repaired_end": second + len(_REPLACEMENT),
                "replacement": _REPLACEMENT,
            },
        )
        # Two sequential single-target GaMS calls (B = 2, T = 1).
        self.assertTrue(self.harness.wait_gams_calls(2))
        self.assertEqual(len(self.harness.gams_requests), 2)
        self._assert_wire(self, self.harness.gams_requests[0], answer, 0)
        self._assert_wire(self, self.harness.gams_requests[1], answer, 1)
        # No reviewer instruction text anywhere on the wire.
        for record in self.harness.gams_requests:
            raw = bytes(record["body"]).decode("utf-8")
            self.assertNotIn("naravna izbira", raw)
        # The forwarded main request is untouched.
        self.assertEqual(len(self.harness.main_requests), 1)

    def test_null_replacement_preserves_original(self) -> None:
        """R5: replacement null keeps the original - zero edits, exact
        completed original, zero-edit details, both calls completed."""
        answer = _two_occurrence_answer()
        self.harness = _GamsHarness(
            answer,
            gams_key=None,
            gams_payloads=_gams_envelope(None),
        )
        status, _headers, body = self.harness.exchange(stream=False)
        self.assertEqual(status, 200)
        self.assertEqual(self._answer_text(body), answer)
        details = json.loads(body.decode("utf-8"))["llm_language_repair"]
        self.assertEqual(details["edits"], [])
        self.assertEqual(
            details["original_text"],
            details.get("repaired_text", answer),
        )
        self.assertTrue(self.harness.wait_gams_calls(2))
        self.assertEqual(len(self.harness.gams_requests), 2)

    def test_failure_preserves_original_and_stops_later_batches(self) -> None:
        """R5: a non-stop finish reason fails the first batch safely -
        the completed original is delivered with zero edits and no
        later batch is dispatched."""
        answer = _two_occurrence_answer()
        self.harness = _GamsHarness(
            answer,
            gams_key=None,
            gams_payloads=_gams_envelope(_REPLACEMENT, finish_reason="length"),
        )
        status, _headers, body = self.harness.exchange(stream=False)
        self.assertEqual(status, 200)
        self.assertEqual(self._answer_text(body), answer)
        details = json.loads(body.decode("utf-8"))["llm_language_repair"]
        self.assertEqual(details["edits"], [])
        self.assertTrue(self.harness.wait_gams_calls(1))
        # Give a late second call time to (incorrectly) appear.
        import time

        time.sleep(1.0)
        self.assertEqual(len(self.harness.gams_requests), 1)

    def test_refusal_preserves_original(self) -> None:
        """R5: a refusal message is unsupported - completed original,
        zero edits, one attempted call."""
        answer = _two_occurrence_answer()
        self.harness = _GamsHarness(
            answer,
            gams_key=None,
            gams_payloads=_gams_envelope(_REPLACEMENT, refusal="cannot-help"),
        )
        status, _headers, body = self.harness.exchange(stream=False)
        self.assertEqual(status, 200)
        self.assertEqual(self._answer_text(body), answer)
        details = json.loads(body.decode("utf-8"))["llm_language_repair"]
        self.assertEqual(details["edits"], [])
        self.assertTrue(self.harness.wait_gams_calls(1))
        self.assertEqual(len(self.harness.gams_requests), 1)

    def test_no_qwen_credential_sent_without_gams_key(self) -> None:
        """R1/R5: with the GaMS key ABSENT and the Qwen key present in
        the environment, the GaMS wire carries no Authorization header
        at all - no Qwen/profile/client key is inherited or forwarded."""
        answer = _two_occurrence_answer()
        self.harness = _GamsHarness(
            answer,
            gams_key=None,
            gams_payloads=_gams_envelope(None),
        )
        old = os.environ.get("QWEN_API_KEY")
        os.environ["QWEN_API_KEY"] = "fake-qwen-key"
        try:
            status, _headers, body = self.harness.exchange(stream=False)
        finally:
            if old is None:
                os.environ.pop("QWEN_API_KEY", None)
            else:
                os.environ["QWEN_API_KEY"] = old
        self.assertEqual(status, 200)
        self.assertEqual(self._answer_text(body), answer)
        self.assertTrue(self.harness.wait_gams_calls(2))
        for record in self.harness.gams_requests:
            headers = dict(record["headers"])  # type: ignore[arg-type]
            self.assertNotIn("authorization", headers)
            self.assertNotIn("fake-qwen-key", bytes(record["body"]).decode("utf-8"))

    def test_gams_key_sent_as_bearer_only(self) -> None:
        """R1: the ONLY credential on the GaMS wire is the explicitly
        supplied GAMS key (Bearer), never the Qwen key."""
        answer = _two_occurrence_answer()
        self.harness = _GamsHarness(
            answer,
            gams_key="fake-gams-key",
            gams_payloads=_gams_envelope(None),
        )
        old = os.environ.get("QWEN_API_KEY")
        os.environ["QWEN_API_KEY"] = "fake-qwen-key"
        try:
            status, _headers, body = self.harness.exchange(stream=False)
        finally:
            if old is None:
                os.environ.pop("QWEN_API_KEY", None)
            else:
                os.environ["QWEN_API_KEY"] = old
        self.assertEqual(status, 200)
        self.assertTrue(self.harness.wait_gams_calls(2))
        for record in self.harness.gams_requests:
            headers = dict(record["headers"])  # type: ignore[arg-type]
            self.assertEqual(headers.get("authorization"), "Bearer fake-gams-key")
            self.assertNotIn("fake-qwen-key", bytes(record["body"]).decode("utf-8"))

    def test_json_and_sse_consistency(self) -> None:
        """R5: the same fixture through the JSON and the SSE main
        modes ends with the same repaired text and consistent
        zero-plus-one edit details in both."""
        answer = _two_occurrence_answer()
        expected = _expected_repaired(answer)
        observed: list[str] = []
        for stream in (False, True):
            # Close the previous owned harness before replacing it so
            # no non-daemon serve/server thread outlives the loop.
            if self.harness is not None:
                self.harness.close()
            self.harness = _GamsHarness(
                answer,
                gams_key="fake-gams-key",
                gams_payloads=_gams_envelope(_REPLACEMENT),
                stream=stream,
            )
            status, headers, body = self.harness.exchange(stream=stream)
            self.assertEqual(status, 200)
            if not stream:
                envelope = json.loads(body.decode("utf-8"))
                self.assertEqual(self._answer_text(body), expected)
                observed.append(self._answer_text(body))
                details = envelope["llm_language_repair"]
                self.assertEqual(len(details["edits"]), 1)
            else:
                self.assertIn("text/event-stream", headers.get("content-type", ""))
                events = [
                    line[len("data: "):]
                    for chunk in body.decode("utf-8").split("\n\n")
                    for line in chunk.split("\n")
                    if line.startswith("data: ")
                ]
                terminal = [
                    event
                    for event in events
                    if json.loads(event).get("type") == "response.completed"
                ]
                self.assertEqual(len(terminal), 1)
                response = json.loads(terminal[0])["response"]
                text = response["output"][0]["content"][0]["text"]
                self.assertEqual(text, expected)
                observed.append(text)
                second = answer.find(_TARGET, answer.find(_TARGET) + 1)
                self.assertEqual(
                    response["llm_language_repair"]["edits"],
                    [
                        {
                            "original_start": second,
                            "original_end": second + len(_TARGET),
                            "repaired_start": second,
                            "repaired_end": second + len(_REPLACEMENT),
                            "replacement": _REPLACEMENT,
                        }
                    ],
                )
            self.assertTrue(self.harness.wait_gams_calls(2))
            self.assertEqual(len(self.harness.gams_requests), 2)
        self.assertEqual(observed, [expected, expected])


if __name__ == "__main__":
    unittest.main()

"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE.

Order 051-a, R4: process-wide external reviewer concurrency.

The slot pool is unit-proved (release on success, error and
cancellation; a third may never start while two are held; the
post-slot pre-dispatch check).  The in-response dispatch is proved
through the ACTUAL runnable transport: real TCP client -> real
ConceptProxy (strict JSON, real admission/intake/setup/capture) ->
real RepairEngine (pinned Pandoc via CONCEPT_PANDOC, real read-only
tiny SQLite corpus, real detection/acceptance) -> a FAKE structural
reviewer wrapped with the SAME ``wrap_reviewer`` the proxy startup
applies.  One completed answer carries THREE independent suspicious
words (shipped one target per call -> three batches); with
``review_max_concurrency = 2`` the reviewer gates on a two-at-a-time
admission proof, so two are observed in flight simultaneously, the
third is observed QUEUED (never a third in flight), and the
coordinator reassembles the records in original order with the
per-exchange attempt attribution (no double-counting of the shared
request-wide ledger).  The default 1 keeps the strictly-sequential
control (peak 1).
"""

from __future__ import annotations

import contextlib
import os
import socket
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import proxy  # noqa: E402
import review_policy  # noqa: E402
from batch_review import BatchProposal, BatchResult, BatchTarget, BatchUsage  # noqa: E402
from review_concurrency import (  # noqa: E402
    ReviewerSlotPool,
    SlotLimitedReviewer,
    wrap_reviewer,
)
from tests.test_gams_integration import (  # noqa: E402
    _main_handler,
    _MainState,
)
from tests.test_responses_contract import _json_completed  # noqa: E402
from tests.test_review_batch import _contract_body, _real_spec  # noqa: E402
from tests.test_scaled_review_integration import (  # noqa: E402
    _LoopbackServer,
    _post_to_proxy,
    _read_http_response,
)

# Three corpus-unknown words (legacy unknown signal, score 1.0 each)
# plus corpus-known filler: one target each at the shipped
# one-target-per-call policy -> three independent batches.
ANSWER = "To je alpha bravo charlie konec."


def _corpus_db(root: Path) -> Path:
    db = root / "tiny-concurrency.sqlite"
    connection = sqlite3.connect(db)
    connection.executescript(
        """
        CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE unigram (word TEXT PRIMARY KEY, count INTEGER NOT NULL);
        CREATE TABLE bigram (phrase TEXT PRIMARY KEY, count INTEGER NOT NULL);
        CREATE TABLE trigram (phrase TEXT PRIMARY KEY, count INTEGER NOT NULL);
        CREATE TABLE middle (left_word TEXT, right_word TEXT, middle_word TEXT, count INTEGER,
            PRIMARY KEY(left_word,right_word,middle_word));
        INSERT INTO unigram VALUES ('to',100),('je',100),('konec',100);
        """
    )
    connection.commit()
    connection.close()
    return db


class _Gate:
    """The two-at-a-time admission proof for the fake reviewer."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.in_flight = 0
        self.peak = 0
        self.admitted_two = threading.Event()
        self.entered = threading.Event()
        self.release = threading.Event()
        self.violation = False
        self.call_count = 0

    def enter(self, engine) -> None:
        with self.lock:
            self.in_flight += 1
            self.call_count += 1
            self.peak = max(self.peak, self.in_flight)
            if self.in_flight >= 3:
                self.violation = True
            if self.in_flight == 1:
                self.entered.set()
            if self.in_flight == 2:
                self.admitted_two.set()
        self.release.wait(15.0)
        # The parent side of the owned exchange marks ONE actual
        # attempt per exchange (mirrored here on the engine's real
        # request scope so the ledger proof runs end to end).
        scope = engine._scope
        if scope is not None:
            scope.mark_review_dispatch_attempted()

    def exit(self) -> None:
        with self.lock:
            self.in_flight -= 1


class _GateReviewer:
    """The fake structural reviewer (the engine only calls
    ``review_batch``); it gates on the admission proof."""

    def __init__(self, gate: _Gate, usage: tuple[int, int, int] | None) -> None:
        self.gate = gate
        self.usage = usage
        self.engine = None  # type: ignore[assignment]

    def review_batch(
        self, sentence: str, targets: tuple[BatchTarget, ...]
    ) -> BatchResult:
        self.gate.enter(self.engine)
        try:
            time.sleep(0.05)
        finally:
            self.gate.exit()
        proposals = {t.id: BatchProposal(t.id, True, None, False) for t in targets}
        return BatchResult(
            proposals, BatchUsage(*self.usage) if self.usage is not None else None
        )


class _ConcurrencyHarness:
    """One real ConceptProxy + real RepairEngine with the wrapped fake
    reviewer (the same ``wrap_reviewer`` wiring as proxy startup)."""

    def __init__(self, max_concurrency: int) -> None:
        configured = os.environ.get("CONCEPT_PANDOC", "").strip()
        if not configured:
            raise unittest.SkipTest("CONCEPT_PANDOC is required")
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.db = _corpus_db(root)
        payload, content_type = _json_completed(ANSWER), "application/json"
        self.gate = _Gate()
        self.main_requests: list[dict[str, object]] = []
        self.main_state = _MainState(payload, content_type)
        self.main_server = _LoopbackServer(
            "main-upstream", _main_handler(self.main_requests, self.main_state)
        )
        self.main_server.start()
        raw = _GateReviewer(self.gate, (3, 4, 7))
        self.wrapped = wrap_reviewer(raw, max_concurrency)
        policy = replace(
            review_policy.DEFAULT_POLICY,
            review_max_concurrency=max_concurrency,
            targets_per_call=1,
            # The 30-code-point fixture answer must permit all THREE
            # independent targets (B = ceil(30 / 10) = 3).
            characters_per_call=10,
        )
        self.engine = proxy.RepairEngine(
            self.db,
            self.wrapped,
            pandoc=_real_spec(),
            policy=policy,
        )
        raw.engine = self.engine
        self.proxy_server = proxy.ConceptProxy(
            ("127.0.0.1", 0),
            f"http://127.0.0.1:{self.main_server.port}",
            self.engine,
        )
        # The handler drains the engine details after the transform;
        # capture what it drains so the per-batch ledger proof runs on
        # the exact request-local records (test-local seam only).
        self.details_captured: list[list[dict[str, object]]] = []
        original_take_details = self.engine.take_details

        def _capturing_take_details() -> list[dict[str, object]]:
            details = original_take_details()
            self.details_captured.append(details)
            return details

        self.engine.take_details = _capturing_take_details  # type: ignore[method-assign]
        self.thread = threading.Thread(
            target=self.proxy_server.serve_forever,
            name="proxy-serve",
            daemon=False,
        )
        self.thread.start()

    def request(self) -> tuple[int, dict[str, str], bytes]:
        client = socket.create_connection(
            ("127.0.0.1", self.proxy_server.server_port), timeout=30
        )
        try:
            _post_to_proxy(client, _contract_body(False))
            return _read_http_response(client)
        finally:
            client.close()

    def close(self) -> None:
        self.main_state.released.set()
        with contextlib.suppress(Exception):
            self.proxy_server.shutdown()
        with contextlib.suppress(Exception):
            self.proxy_server.server_close()
        with contextlib.suppress(Exception):
            self.main_server.close()
        self.thread.join(8.0)
        self.temp.cleanup()


class InResponseConcurrencyTransportTests(unittest.TestCase):
    """The focused REAL proxy transport proof (order 051-a, R4)."""

    def test_one_answer_three_batches_at_most_two_in_flight(self) -> None:
        harness = _ConcurrencyHarness(max_concurrency=2)
        try:
            result: list[tuple[int, dict[str, str], bytes]] = []
            client = threading.Thread(
                target=lambda: result.append(harness.request()),
                name="client",
                daemon=False,
            )
            client.start()
            self.assertTrue(
                harness.gate.admitted_two.wait(15.0),
                "two independent targets never ran at once",
            )
            # While gated: exactly two in flight - the third is QUEUED
            # (worker pool and process-wide slot both full), never a
            # third simultaneously.
            self.assertEqual(harness.gate.in_flight, 2)
            self.assertFalse(harness.gate.violation)
            harness.gate.release.set()
            client.join(20)
            self.assertFalse(harness.gate.violation)
            self.assertEqual(harness.gate.peak, 2)
            self.assertEqual(harness.gate.call_count, 3)
            self.assertEqual(harness.wrapped.pool.peak_in_flight, 2)
            self.assertEqual(harness.wrapped.pool.in_flight, 0)
            status, _headers, body = result[0]
            self.assertEqual(status, 200)
            self.assertIn(ANSWER, body.decode("utf-8"))
            self.assertEqual(len(harness.details_captured), 1)
            details = harness.details_captured[0]
            self.assertEqual(len(details), 1)
            review = details[0]["review_batch"]
            self.assertIsInstance(review, dict)
            self.assertEqual(review["outcome"], "ok")
            # The request-level count is the actual attempted-dispatch
            # ledger: three real exchanges.
            self.assertEqual(review["calls"], 3)
            # The per-batch records are in ORIGINAL submission order
            # with the per-exchange attribution: each batch counted
            # exactly ONE attempt (a shared snapshot read late would
            # double-count concurrent exchanges).
            records = details[0]["review_batches"]
            self.assertEqual(len(records), 3)
            for record in records:
                self.assertIsInstance(record, dict)
                self.assertEqual(record["outcome"], "ok")
                self.assertEqual(record["calls"], 1)
                self.assertEqual(record["targets"], 1)
            # Every exchange supplied validated usage: the known
            # aggregate is the exact sum.
            self.assertEqual(
                review["usage"],
                {"input_tokens": 9, "output_tokens": 12, "total_tokens": 21},
            )
        finally:
            harness.close()

    def test_default_one_stays_strictly_sequential(self) -> None:
        harness = _ConcurrencyHarness(max_concurrency=1)
        try:
            result: list[tuple[int, dict[str, str], bytes]] = []
            client = threading.Thread(
                target=lambda: result.append(harness.request()),
                name="client",
                daemon=False,
            )
            client.start()
            self.assertTrue(harness.gate.entered.wait(15.0), "no dispatch observed")
            self.assertEqual(harness.gate.in_flight, 1)
            harness.gate.release.set()
            client.join(20)
            self.assertFalse(harness.gate.admitted_two.is_set())
            self.assertEqual(harness.gate.peak, 1)
            self.assertEqual(harness.gate.call_count, 3)
            self.assertEqual(harness.wrapped.pool.peak_in_flight, 1)
            self.assertEqual(harness.wrapped.pool.in_flight, 0)
            status, _headers, body = result[0]
            self.assertEqual(status, 200)
            self.assertIn(ANSWER, body.decode("utf-8"))
            self.assertEqual(len(harness.details_captured), 1)
            details = harness.details_captured[0]
            self.assertEqual(len(details), 1)
            review = details[0]["review_batch"]
            self.assertIsInstance(review, dict)
            self.assertEqual(review["outcome"], "ok")
            self.assertEqual(review["calls"], 3)
            records = details[0]["review_batches"]
            self.assertEqual(len(records), 3)
            for record in records:
                self.assertIsInstance(record, dict)
                self.assertEqual(record["outcome"], "ok")
                self.assertEqual(record["calls"], 1)
        finally:
            harness.close()


class SlotPoolUnitTests(unittest.TestCase):
    def test_release_on_success_error_and_cancellation(self) -> None:
        pool = ReviewerSlotPool(2)
        with pool.slot():
            self.assertEqual(pool.in_flight, 1)
        self.assertEqual(pool.in_flight, 0)
        with self.assertRaises(RuntimeError), pool.slot():
            raise RuntimeError("simulated exchange failure")
        self.assertEqual(pool.in_flight, 0)
        import request_lifecycle

        with self.assertRaises(request_lifecycle.RequestCancelled), pool.slot():
            raise request_lifecycle.RequestCancelled()
        self.assertEqual(pool.in_flight, 0)
        self.assertEqual(pool.peak_in_flight, 1)

    def test_third_never_starts_while_two_are_held(self) -> None:
        pool = ReviewerSlotPool(2)
        acquired: list[int] = []
        with pool.slot(), pool.slot():
            self.assertEqual(pool.in_flight, 2)
            self.assertEqual(pool.peak_in_flight, 2)

            def third() -> None:
                with pool.slot():
                    acquired.append(1)

            waiter = threading.Thread(target=third, name="third", daemon=False)
            waiter.start()
            time.sleep(0.2)
            self.assertEqual(acquired, [])
            self.assertEqual(pool.in_flight, 2)
        waiter.join(5)
        self.assertEqual(acquired, [1])
        self.assertEqual(pool.in_flight, 0)

    def test_limit_must_be_a_positive_int(self) -> None:
        for bad in (0, -1, 2.5, True):
            with self.assertRaises(ValueError):
                ReviewerSlotPool(bad)


class SlotLimitedReviewerUnitTests(unittest.TestCase):
    def test_pre_dispatch_check_runs_after_slot_gain(self) -> None:
        pool = ReviewerSlotPool(1)
        inner = _PassthroughReviewer()
        wrapped = SlotLimitedReviewer(inner, pool)
        events: list[tuple[str, int]] = []

        def check() -> None:
            events.append(("check", pool.in_flight))
            raise RuntimeError("simulated cancellation")

        wrapped.set_pre_dispatch_check(check)
        with self.assertRaises(RuntimeError):
            wrapped.review_batch("text", ())
        self.assertEqual(events, [("check", 1)])  # the slot is HELD at the check
        self.assertEqual(pool.in_flight, 0)  # released on the raised check
        self.assertEqual(inner.calls, 0)  # transport never started
        wrapped.set_pre_dispatch_check(None)
        wrapped.review_batch("text", ())
        self.assertEqual(inner.calls, 1)

    def test_pre_dispatch_check_is_thread_local(self) -> None:
        pool = ReviewerSlotPool(1)
        inner = _PassthroughReviewer()
        wrapped = SlotLimitedReviewer(inner, pool)
        observed: list[int] = []
        wrapped.set_pre_dispatch_check(lambda: observed.append(threading.get_ident()))
        started = threading.Event()

        def other() -> None:
            started.set()
            wrapped.review_batch("text", ())

        worker = threading.Thread(target=other, name="other", daemon=False)
        worker.start()
        started.wait(5)
        worker.join(5)
        wrapped.review_batch("text", ())
        # Only THIS thread's dispatch ran the check.
        self.assertEqual(observed, [threading.get_ident()])
        wrapped.set_pre_dispatch_check(None)


class _PassthroughReviewer:
    def __init__(self) -> None:
        self.calls = 0
        self.other = "passthrough"

    def review_batch(self, sentence: str, targets):  # type: ignore[no-untyped-def]
        self.calls += 1
        return ("ok", sentence, targets)


if __name__ == "__main__":
    unittest.main()

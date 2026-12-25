"""Focused integration checks for the order 057-a teacher queue and
trainer export (secondary pane).

Hermetic: synthetic ledgers, injected capture (no network, no live
provider, no private paths).  Covers the single integration path from
paired answer to trainer loader: keep, valid correction, malformed
retry, split isolation, resume - plus the fail-closed identity,
sealed-separation, balance and recheck gates.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gams_dataset import (  # noqa: E402
    SPLITS,
    group_split,
    stable_id,
    utf8_sha256,
)
from gams_dataset import export as E  # noqa: E402
from gams_dataset import teacher as T  # noqa: E402

# ----------------------------------------------------------------------
# shared helpers
#

def _groups_for_bands(counts: dict[str, int]) -> dict[str, list[str]]:
    """Search deterministic group IDs per split band (train 0-79,
    validation 80-89, sealed 90-99)."""
    found: dict[str, list[str]] = {split: [] for split in SPLITS}
    n = 0
    while any(len(found[s]) < counts.get(s, 0) for s in SPLITS):
        group_id = f"grp-{n:04d}"
        n += 1
        split = group_split(group_id)
        if len(found[split]) < counts.get(split, 0):
            found[split].append(group_id)
    return found


def _recheck_due(item_id: str) -> bool:
    return int(stable_id("recheck", item_id), 16) % 10 == 0


def _find_item_ids(due: bool, count: int) -> list[str]:
    ids = []
    n = 0
    while len(ids) < count:
        item_id = f"item-{n:04d}"
        n += 1
        if _recheck_due(item_id) == due:
            ids.append(item_id)
    return ids


def _payload_string(item_no: int, slice_text: str, moznosti: list[str]) -> str:
    return json.dumps(
        {
            "pred": f" Pred {item_no} ",
            "izraz": slice_text,
            "za": f" za {item_no} ",
            "moznosti": list(moznosti),
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )


class Ledgers:
    """Synthetic shared ledgers with exact production row shapes."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.tasks: list[dict] = []
        self.answers: list[dict] = []
        self.targets: list[dict] = []
        self.decisions: list[dict] = []
        self.excluded: list[dict] = []
        self._task_no = 0

    # -- row builders ------------------------------------------------
    def add_item(
        self,
        *,
        group_id: str,
        item_id: str,
        slice_text: str | None = None,
        item_no: int = 0,
        moznosti: list[str] | None = None,
        verdict: str = "KEEP",
        replacement: str | None = None,
        verifier: str | None = None,
        exclusion: str | None = None,
        original: str | None = None,
        provenance: object = (
            "Original experimental task authored for this project. No source document."
        ),
        backend: str = "qwen3.8-27b",
        task_split: str | None = None,
        answer_split: str | None = None,
        answer_group_id: str | None = None,
        slice_offset: int | None = None,
        target_slice: str | None = None,
        selection_reason: str = "selected",
        payload: str | None = "auto",
        attempt_count: int = 1,
        label_exchange: str | None = "label-ex",
        verify_exchange: str | None = None,
    ) -> dict:
        moznosti = list(moznosti or [])
        if slice_text is None:
            slice_text = f"oblika{item_no}"
        if original is None:
            original = f"Aaa bbb {slice_text} ccc ddd"
        start = original.index(slice_text) if slice_offset is None else slice_offset
        end = start + len(slice_text)
        if payload == "auto":
            payload = _payload_string(item_no, slice_text, moznosti)
        elif payload is None:
            payload = None
        else:
            payload = str(payload)

        self._task_no += 1
        task_id = f"{group_id}:t{self._task_no}"
        task_split = task_split or group_split(group_id)
        task = {
            "domain": "test",
            "group_id": group_id,
            "prompt": f"prompt {self._task_no}",
            "provenance": provenance,
            "schema": 1,
            "split": task_split,
            "task_id": task_id,
        }
        digest = utf8_sha256(original)
        answer_id = stable_id(
            "answer", task_id, backend, "rev1", "reasoning:low", digest
        )
        answer = {
            "schema": 1,
            "task_id": task_id,
            "answer_id": answer_id,
            "group_id": answer_group_id if answer_group_id is not None else group_id,
            "split": answer_split if answer_split is not None else task_split,
            "domain": "test",
            "backend": backend,
            "backend_revision": "rev1",
            "decoding_profile": "reasoning:low",
            "original": original,
            "digest": digest,
            "attempt_number": 1,
            "attempt_id": stable_id("attempt", task_id, backend, 1),
        }
        target = {
            "schema": 1,
            "item_id": item_id,
            "answer_id": answer_id,
            "start": start,
            "end": end,
            "slice": target_slice if target_slice is not None else slice_text,
            "payload": payload,
            "route": "spelling",
            "selection_reason": selection_reason,
            "supplemental": selection_reason != "selected",
            "group_dependency": None,
            "view_revision": 1,
        }
        decision = {
            "item_id": item_id,
            "verdict": verdict,
            "replacement": replacement,
            "verifier_verdict": verifier,
            "instruction_revision": "gams-teacher-1",
            "attempt_count": attempt_count,
            "exclusion_reason": exclusion,
            "label_exchange_id": label_exchange,
            "verify_exchange_id": verify_exchange,
        }
        self.tasks.append(task)
        self.answers.append(answer)
        self.targets.append(target)
        self.decisions.append(decision)
        return {
            "task": task,
            "answer": answer,
            "target": target,
            "decision": decision,
            "slice_text": slice_text,
            "start": start,
            "end": end,
        }

    def exclude_group(self, group_id: str, blocked: list[str], reason: str) -> None:
        self.excluded.append(
            {
                "blocked_splits": blocked,
                "group_id": group_id,
                "reason": reason,
                "schema": 1,
            }
        )

    # -- writing ------------------------------------------------------
    def write(self, root: Path) -> dict[str, Path]:
        root.mkdir(parents=True, exist_ok=True)

        def dump(name: str, rows: list[dict]) -> Path:
            path = root / name
            path.write_text(
                "".join(
                    json.dumps(row, ensure_ascii=False, separators=(",", ":"))
                    + "\n"
                    for row in rows
                ),
                encoding="utf-8",
            )
            return path

        return {
            "tasks": dump("tasks.jsonl", self.tasks),
            "answers": dump("answers.jsonl", self.answers),
            "targets": dump("targets.jsonl", self.targets),
            "decisions": dump("decisions.jsonl", self.decisions),
            "excluded": dump("excluded.jsonl", self.excluded),
        }


PARTIAL = b'event: response.output_text.delta\ndata: {"del'


class FakeCapture:
    """Item-aware scripted capture mirroring the real persistence:
    exclusive request.json + response.raw per attempt from metadata."""

    def __init__(self, per_item: dict, on_exchange=None):
        self.per_item = per_item
        self.calls: list[tuple] = []
        self.on_exchange = on_exchange

    def __call__(self, messages, model, effort, metadata):
        key = (metadata["item_id"], metadata["stage"], metadata["attempt_number"])
        self.calls.append(key + (metadata["exchange_id"],))
        if self.on_exchange is not None:
            self.on_exchange(metadata, key)
        request_path = Path(metadata["request_path"])
        raw_path = Path(metadata["raw_path"])
        request_path.parent.mkdir(parents=True, exist_ok=True)
        body = {
            "model": model,
            "input": messages,
            "reasoning": {"effort": effort},
            "store": False,
            "stream": True,
        }
        with open(request_path, "xb") as handle:
            handle.write(
                json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()
            )
        spec = self.per_item.get(key)
        with open(raw_path, "xb") as handle:
            if key not in self.per_item:
                raise AssertionError(f"unexpected exchange {key}")
            if spec is None:
                handle.write(PARTIAL)
                raw = PARTIAL
            else:
                raw = ("event: x\ndata: " + spec + "\n").encode("utf-8")
                handle.write(raw)
        if spec is None:
            return T.CapturedExchange(
                request_body=body,
                http_status=None,
                response_status=None,
                reasoning=None,
                usage=None,
                extracted=None,
                error="ConnectionResetError",
                raw_sha256=hashlib.sha256(PARTIAL).hexdigest(),
                raw_length=len(PARTIAL),
            )
        return T.CapturedExchange(
            request_body=body,
            http_status=200,
            response_status="completed",
            reasoning="r",
            usage={"input_tokens": 1, "output_tokens": 1},
            extracted=spec,
            error=None,
            raw_sha256=hashlib.sha256(raw).hexdigest(),
            raw_length=len(raw),
        )


def _label_json(decision: str, replacement: str | None) -> str:
    return json.dumps(
        {"decision": decision, "replacement": replacement}, separators=(",", ":")
    )


def _verify_json(verdict: str, index: int | None = None) -> str:
    return json.dumps(
        {"verdict": verdict, **({"index": index} if index is not None else {})},
        separators=(",", ":"),
    )


def _make_target(
    item_id: str, group_id: str, slice_text: str, payload: str, split: str = "train"
) -> T.TargetRecord:
    return T.TargetRecord(
        item_id=item_id,
        answer_id=f"ans-{item_id}",
        task_id=f"task-{item_id}",
        group_id=group_id,
        split=split,
        slice_text=slice_text,
        payload=payload,
        route="spelling",
        selection_reason="selected",
        group_dependency=None,
        view_revision=1,
    )


def _exchange_id(queue: T.TeacherQueue, item_id: str, stage: str, number: int) -> str:
    """The stable exchange ID the queue allocates for
    (item, stage, attempt number) - mirrors TeacherQueue._attempt."""
    revision = (
        queue.label_instruction_revision
        if stage in ("label", "recheck")
        else queue.verify_instruction_revision
    )
    return T.stable_id(
        "exchange", T.stable_id("job", item_id, stage, revision), number
    )


class TeacherBase(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="gams057-test-"))

    def tearDown(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def queue(self, per_item: dict, on_exchange=None, name: str = ""):
        """One queue with FRESH archive/state (``name`` separates
        scenarios in one test)."""
        archive = self.root / f"archive-{name}" / "exchanges.jsonl"
        state = self.root / f"state-{name}" / "teacher-state.jsonl"
        sleeps: list[float] = []
        capture = FakeCapture(per_item, on_exchange)
        queue = T.TeacherQueue(
            capture=capture,
            archive=T.ExchangeArchive(archive),
            state=T.TeacherState(state),
            sleep=sleeps.append,
        )
        return queue, capture, sleeps, archive, state


class TeacherQueueTests(TeacherBase):
    def test_identical_replacement_is_keep(self) -> None:
        item_id, slice_text = "t-identical", "osebni"
        payload = _payload_string(1, slice_text, [])
        queue, capture, _, _, _ = self.queue(
            {(item_id, "label", 1): _label_json("REPLACE", slice_text)}
        )
        decision = queue.run_target(_make_target(item_id, "grp-0001", slice_text, payload))
        self.assertEqual(decision.verdict, T.DECISION_KEEP)
        self.assertEqual(decision.verifier_verdict, "identical-as-keep")
        self.assertIsNone(decision.exclusion_reason)

    def test_malformed_once_retries_then_valid(self) -> None:
        item_id = "t-malformed-once"
        queue, capture, _, _, _ = self.queue(
            {
                (item_id, "label", 1): "not json at all",
                (item_id, "label", 2): _label_json("KEEP", None),
            }
        )
        decision = queue.run_target(
            _make_target(item_id, "grp-0001", "x", _payload_string(2, "x", []))
        )
        self.assertEqual(decision.verdict, T.DECISION_KEEP)
        self.assertEqual(decision.attempt_count, 2)
        # The stored pointer is the LATER successful retry, not the
        # first (malformed) attempt.
        self.assertEqual(
            decision.label_exchange_id, _exchange_id(queue, item_id, "label", 2)
        )
        self.assertNotEqual(
            decision.label_exchange_id, _exchange_id(queue, item_id, "label", 1)
        )

    def test_later_successful_retry_is_stored_pointer_both_stages(self) -> None:
        """A successful LATER retry determines the stage result: both
        the label and verification pointers must name the retry that
        produced the parsed result, and the archived bytes (every
        attempt plus the ledger) must stay unchanged when the
        recorded final decision is re-read on the next resume."""
        item_id = "t-later-retry"
        slice_text, replacement = "osebni", "osebnih"
        payload = _payload_string(14, slice_text, [])
        verify_at = T._corrected_position("verify", item_id)
        per_item = {
            (item_id, "label", 1): "not json at all",
            (item_id, "label", 2): _label_json("REPLACE", replacement),
            (item_id, "verify", 1): "{broken",
            (item_id, "verify", 2): _verify_json("necessary", verify_at),
        }
        queue, capture, _, archive, _ = self.queue(per_item)
        target = _make_target(item_id, "grp-0001", slice_text, payload)
        decision = queue.run_target(target)
        self.assertEqual(decision.verdict, T.DECISION_REPLACE)
        self.assertEqual(decision.verifier_verdict, "verified")
        self.assertEqual(decision.attempt_count, 4)
        self.assertEqual(
            decision.label_exchange_id, _exchange_id(queue, item_id, "label", 2)
        )
        self.assertEqual(
            decision.verify_exchange_id, _exchange_id(queue, item_id, "verify", 2)
        )
        # Every archived attempt's raw bytes match its ledger record.
        rows = list(T.ExchangeArchive(archive).rows())
        completions = [r for r in rows if r.get("outcome") != "dispatched"]
        self.assertEqual(len(completions), 4)
        for row in completions:
            raw = (
                archive.parent / "attempts" / "train" / row["exchange_id"]
                / "response.raw"
            ).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), row["raw_sha256"])
            self.assertEqual(len(raw), row["raw_length"])
        # Snapshot every durable byte, then re-run: the recorded final
        # decision is a no-op that rewrites NOTHING.
        attempt_root = archive.parent / "attempts" / "train"
        snapshot = {
            str(path): path.read_bytes()
            for path in sorted(attempt_root.rglob("*"))
            if path.is_file()
        }
        archive_bytes = archive.read_bytes()
        self.assertEqual(queue.run_target(target), decision)
        self.assertEqual(archive.read_bytes(), archive_bytes)
        self.assertEqual(len(list(T.ExchangeArchive(archive).rows())), len(rows))
        for path in sorted(attempt_root.rglob("*")):
            if path.is_file():
                self.assertEqual(path.read_bytes(), snapshot[str(path)])

    def test_malformed_twice_quarantined(self) -> None:
        item_id = "t-malformed-twice"
        queue, capture, _, archive, _ = self.queue(
            {
                (item_id, "label", 1): "garbage",
                (item_id, "label", 2): "{broken",
            }
        )
        decision = queue.run_target(
            _make_target(item_id, "grp-0001", "x", _payload_string(3, "x", []))
        )
        self.assertEqual(decision.verdict, T.DECISION_QUARANTINED)
        self.assertEqual(decision.exclusion_reason, "malformed-teacher-response")
        self.assertEqual(decision.attempt_count, 2)
        rows = list(T.ExchangeArchive(archive).rows())
        completions = [r for r in rows if r.get("outcome") != "dispatched"]
        self.assertEqual(len(completions), 2)
        # Exhausted stage: the pointer is the FINAL attempt that
        # established the failure, and every raw attempt stays intact
        # under its ledger record with the retry link preserved.
        completions.sort(key=lambda r: r["attempt_number"])
        self.assertEqual(
            decision.label_exchange_id, completions[-1]["exchange_id"]
        )
        self.assertEqual(
            completions[-1]["exchange_id"], _exchange_id(queue, item_id, "label", 2)
        )
        self.assertIsNone(completions[0]["retry_of"])
        self.assertEqual(
            completions[-1]["retry_of"], completions[0]["exchange_id"]
        )
        for row in completions:
            raw = (
                archive.parent / "attempts" / "train" / row["exchange_id"]
                / "response.raw"
            ).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), row["raw_sha256"])
            self.assertEqual(len(raw), row["raw_length"])

    def test_transport_failure_never_keep_with_backoff(self) -> None:
        item_id = "t-transport"
        queue, capture, sleeps, _, _ = self.queue(
            {
                (item_id, "label", 1): None,
                (item_id, "label", 2): None,
                (item_id, "label", 3): None,
            }
        )
        decision = queue.run_target(
            _make_target(item_id, "grp-0001", "x", _payload_string(4, "x", []))
        )
        self.assertEqual(decision.verdict, T.DECISION_QUARANTINED)
        self.assertEqual(decision.exclusion_reason, "transport-failure")
        # Two durable attempts (the bounded malformed loop) with the
        # bounded backoffs between them.
        self.assertEqual(decision.attempt_count, 2)
        self.assertEqual(sleeps, [1.0, 4.0])
        # Exhausted transport retries: pointer at the final attempt.
        self.assertEqual(
            decision.label_exchange_id, _exchange_id(queue, item_id, "label", 2)
        )

    def test_rendered_corrected_position_verify_and_adjudicate(self) -> None:
        """The decision mapping compares against the ACTUAL rendered
        position: a vote for the index where the corrected version is
        really rendered must be the one accepted."""
        item_id = "t-position"
        slice_text, replacement = "osebni", "osebnih"
        payload = _payload_string(5, slice_text, [])
        verify_at = T._corrected_position("verify", item_id)
        adj_at = T._corrected_position("adjudicate", item_id)
        per_item = {
            (item_id, "label", 1): _label_json("REPLACE", replacement),
            (item_id, "verify", 1): _verify_json("necessary", verify_at),
            (item_id, "adjudicate", 1): _verify_json("necessary", adj_at),
        }
        queue, capture, _, _, _ = self.queue(per_item, name="pos-verify")

        # Prove the renderer really placed the corrected version at
        # _corrected_position for both stages.
        target = _make_target(item_id, "grp-0001", slice_text, payload)
        payload_obj = json.loads(payload)
        for stage in ("verify", "adjudicate"):
            content = T._verification_messages(
                payload_obj, target, replacement, stage
            )[0]["content"]
            a, b = content.split("\n\nVERZIJA B:\n")
            version_a = json.loads(a.split("\n\nVERZIJA A:\n", 1)[1])
            version_b = json.loads(b)
            corrected_at = T._corrected_position(stage, item_id)
            if corrected_at == 0:
                self.assertEqual(version_a["izraz"], replacement)
            else:
                self.assertEqual(version_b["izraz"], replacement)

        # A vote for the OTHER index (the original) conflicts and must
        # go to adjudication; an adjudicate vote for the original too
        # must NOT yield a verified replacement.
        per_item_conflict = {
            (item_id, "label", 1): _label_json("REPLACE", replacement),
            (item_id, "verify", 1): _verify_json("necessary", 1 - verify_at),
            (item_id, "adjudicate", 1): _verify_json("necessary", 1 - adj_at),
        }
        queue2, _, _, _, _ = self.queue(per_item_conflict, name="pos-conflict")
        decision_conflict = queue2.run_target(target)
        self.assertEqual(decision_conflict.verdict, T.DECISION_REPLACE)
        self.assertIsNone(decision_conflict.verifier_verdict)
        self.assertEqual(decision_conflict.exclusion_reason, "adjudication-unresolved")

        decision = queue.run_target(target)
        self.assertEqual(decision.verdict, T.DECISION_REPLACE)
        self.assertEqual(decision.verifier_verdict, "verified")

    def test_verification_mappings_including_adjudication(self) -> None:
        cases = {
            "both-acceptable": (
                "t-map-both",
                {
                    ("t-map-both", "label", 1): _label_json("REPLACE", "osebnih"),
                    ("t-map-both", "verify", 1): _verify_json("both_acceptable"),
                },
                T.DECISION_KEEP,
                "both-acceptable",
                None,
            ),
            "neither-safe": (
                "t-map-neither",
                {
                    ("t-map-neither", "label", 1): _label_json("REPLACE", "osebnih"),
                    ("t-map-neither", "verify", 1): _verify_json("neither_safe"),
                },
                T.DECISION_REPLACE,
                None,
                "neither-safe",
            ),
            "verify-uncertain": (
                "t-map-uncertain",
                {
                    ("t-map-uncertain", "label", 1): _label_json("REPLACE", "osebnih"),
                    ("t-map-uncertain", "verify", 1): _verify_json("uncertain"),
                },
                T.DECISION_REPLACE,
                None,
                "verify-uncertain",
            ),
            "adjudicated-keep": (
                "t-map-adj-keep",
                {
                    ("t-map-adj-keep", "label", 1): _label_json("REPLACE", "osebnih"),
                    (
                        "t-map-adj-keep",
                        "verify",
                        1,
                    ): _verify_json(
                        "necessary", 1 - T._corrected_position("verify", "t-map-adj-keep")
                    ),
                    (
                        "t-map-adj-keep",
                        "adjudicate",
                        1,
                    ): _verify_json("both_acceptable"),
                },
                T.DECISION_KEEP,
                "adjudicated-both-acceptable",
                None,
            ),
            "wider": (
                "t-map-wider",
                {
                    ("t-map-wider", "label", 1): _label_json("WIDER", "osebnih dokumentov"),
                },
                T.DECISION_WIDER,
                None,
                "wider-abstention",
            ),
            "uncertain": (
                "t-map-uncertain-decision",
                {
                    ("t-map-uncertain-decision", "label", 1): _label_json("UNCERTAIN", None),
                },
                T.DECISION_UNCERTAIN,
                None,
                "uncertain",
            ),
        }
        combined: dict = {}
        for key in cases.values():
            combined.update(key[1])
        for _name, per_item, verdict, verifier, exclusion in cases.values():
            item_id = list(per_item)[0][0]
            queue, _, _, _, _ = self.queue(per_item)
            decision = queue.run_target(
                _make_target(item_id, "grp-0001", "osebni", _payload_string(6, "osebni", []))
            )
            self.assertEqual(decision.verdict, verdict, item_id)
            self.assertEqual(decision.verifier_verdict, verifier, item_id)
            self.assertEqual(decision.exclusion_reason, exclusion, item_id)

    def test_keep_recheck_sample(self) -> None:
        due = _find_item_ids(True, 1)[0]
        not_due = _find_item_ids(False, 1)[0]
        per_item = {
            (due, "label", 1): _label_json("KEEP", None),
            (due, "recheck", 1): _label_json("KEEP", None),
            (not_due, "label", 1): _label_json("KEEP", None),
        }
        queue, capture, _, _, _ = self.queue(per_item, name="rc-keep")
        decision = queue.run_target(_make_target(due, "grp-0001", "x", _payload_string(7, "x", [])))
        self.assertEqual(decision.verdict, T.DECISION_KEEP)
        self.assertEqual(decision.verifier_verdict, "rechecked")
        self.assertEqual(decision.attempt_count, 2)
        # A recheck that finds a valid missed error excludes the row.
        per_item_miss = {
            (due, "label", 1): _label_json("KEEP", None),
            (due, "recheck", 1): _label_json("REPLACE", "y"),
        }
        # slice must be single-token and replacement same width.
        queue2, _, _, _, _ = self.queue(per_item_miss, name="rc-miss")
        decision2 = queue2.run_target(
            _make_target(due, "grp-0001", "x", _payload_string(8, "x", []))
        )
        self.assertEqual(decision2.verdict, T.DECISION_KEEP)
        self.assertEqual(decision2.exclusion_reason, "recheck-missed-error")
        # No recheck exchange for a non-due item.
        queue3, capture3, _, _, _ = self.queue(per_item, name="rc-nodue")
        decision3 = queue3.run_target(
            _make_target(not_due, "grp-0001", "x", _payload_string(9, "x", []))
        )
        self.assertEqual(decision3.attempt_count, 1)
        self.assertEqual(capture3.calls, [(not_due, "label", 1, capture3.calls[0][3])])

    def test_slot_pool_max_two_concurrent(self) -> None:
        # Items outside the deterministic 10% KEEP recheck sample.
        items = _find_item_ids(False, 4)
        per_item: dict = {}
        for item_id in items:
            per_item[(item_id, "label", 1)] = _label_json("KEEP", None)
        state = {"in_flight": 0, "max": 0}
        lock = threading.Lock()

        def on_exchange(metadata, key):
            with lock:
                state["in_flight"] += 1
                state["max"] = max(state["max"], state["in_flight"])
            import time

            time.sleep(0.02)
            with lock:
                state["in_flight"] -= 1

        queue, capture, _, _, _ = self.queue(per_item, on_exchange=on_exchange)
        errors = []

        def run(item_id):
            try:
                queue.run_target(
                    _make_target(item_id, "grp-0001", "x", _payload_string(10, "x", []))
                )
            except Exception as exc:  # noqa: BLE001
                errors.append(exc)

        threads = [threading.Thread(target=run, args=(i,)) for i in items]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(errors, [])
        self.assertLessEqual(state["max"], 2)
        self.assertGreaterEqual(state["max"], 2)  # pool was actually shared

    def test_sealed_exchange_records_carry_split(self) -> None:
        sealed_group = _groups_for_bands({"sealed": 1})["sealed"][0]
        item_id = "t-sealed"
        payload = _payload_string(11, "x", [])
        queue, _, _, archive, _ = self.queue({(item_id, "label", 1): _label_json("KEEP", None)})
        target = _make_target(item_id, sealed_group, "x", payload, split="sealed")
        self.assertEqual(target.split, "sealed")
        queue.run_target(target)
        rows = [
            r
            for r in T.ExchangeArchive(archive).rows()
            if r.get("record") == "exchange"
        ]
        self.assertTrue(rows)
        for row in rows:
            self.assertEqual(row["split"], "sealed")
        attempt_dirs = list(
            (archive.parent / "attempts" / "sealed").iterdir()
        )
        self.assertTrue(attempt_dirs)

    def test_resume_final_noop_and_transient_redrive(self) -> None:
        item_id, keep_id = "t-resume", "t-resume-keep"
        slice_text, replacement = "spornega", "sporne"
        payload = _payload_string(12, slice_text, [])
        correct_idx = T._corrected_position("verify", item_id)
        per_item1 = {
            (item_id, "label", 1): _label_json("REPLACE", replacement),
            (item_id, "verify", 1): None,
            (item_id, "verify", 2): None,
            (keep_id, "label", 1): _label_json("KEEP", None),
        }
        queue1, cap1, _, archive, state_path = self.queue(per_item1)
        target = _make_target(item_id, "grp-0001", slice_text, payload)
        keep_target = _make_target(keep_id, "grp-0001", "x", _payload_string(13, "x", []))
        d1 = queue1.run_target(target)
        d1_keep = queue1.run_target(keep_target)
        self.assertEqual((d1.verdict, d1.exclusion_reason), ("REPLACE", "verify-failed"))
        self.assertEqual(d1.attempt_count, 3)
        self.assertEqual(d1_keep.verdict, "KEEP")

        verify_rows = [
            r
            for r in T.ExchangeArchive(archive).rows()
            if r.get("item_id") == item_id
            and r.get("stage") == "verify"
            and r.get("outcome") != "dispatched"
        ]
        ex1, ex2 = verify_rows[0]["exchange_id"], verify_rows[1]["exchange_id"]
        raw1 = archive.parent / "attempts" / "train" / ex1 / "response.raw"
        raw2 = archive.parent / "attempts" / "train" / ex2 / "response.raw"
        self.assertEqual(raw1.read_bytes(), PARTIAL)
        hashes = (
            hashlib.sha256(raw1.read_bytes()).hexdigest(),
            hashlib.sha256(raw2.read_bytes()).hexdigest(),
        )

        per_item2 = {
            (item_id, "label", 2): _label_json("REPLACE", replacement),
            (item_id, "verify", 3): _verify_json("necessary", correct_idx),
        }
        queue2, cap2, sleeps2, _, _ = self.queue(per_item2)
        d2 = queue2.run_target(target)
        d2_keep = queue2.run_target(keep_target)
        self.assertEqual(d2.verdict, "REPLACE")
        self.assertEqual(d2.verifier_verdict, "verified")
        self.assertEqual(d2.exclusion_reason, None)
        self.assertEqual(d2.attempt_count, 2)
        self.assertEqual(d2_keep, d1_keep)
        self.assertEqual(
            [c[:3] for c in cap2.calls], [(item_id, "label", 2), (item_id, "verify", 3)]
        )
        self.assertEqual(sleeps2, [])
        new_row = [
            r
            for r in T.ExchangeArchive(archive).rows()
            if r.get("item_id") == item_id
            and r.get("stage") == "verify"
            and r.get("outcome") != "dispatched"
        ][-1]
        self.assertEqual(new_row["attempt_number"], 3)
        self.assertEqual(new_row["retry_of"], ex2)
        self.assertEqual(
            (
                hashlib.sha256(raw1.read_bytes()).hexdigest(),
                hashlib.sha256(raw2.read_bytes()).hexdigest(),
            ),
            hashes,
        )
        # The verified final is itself a no-op on the next resume.
        queue3, cap3, _, _, _ = self.queue({})
        self.assertEqual(queue3.run_target(target), d2)
        self.assertEqual(queue3.run_target(keep_target), d1_keep)
        self.assertEqual(cap3.calls, [])


# ----------------------------------------------------------------------
# export
#

class ExportBase(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="gams057-export-"))

    def tearDown(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def build_and_run(
        self, ledgers: Ledgers, out_name: str = "release"
    ) -> tuple[Path, Path]:
        paths = ledgers.write(self.root / "ledgers")
        output = self.root / out_name
        E.export(
            paths["tasks"],
            paths["answers"],
            paths["targets"],
            paths["decisions"],
            paths["excluded"],
            output,
        )
        return output, output.parent / f"{out_name}-sealed"

    @staticmethod
    def _read_jsonl(path: Path) -> list[dict]:
        return [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line
        ]


class ExportIntegrationTests(ExportBase):
    def test_end_to_end_keep_and_verified_replace(self) -> None:
        groups = _groups_for_bands({"train": 2, "validation": 1, "sealed": 1})
        lt, lv, ls = groups["train"], groups["validation"], groups["sealed"]
        ledgers = Ledgers(self.root)
        keep = ledgers.add_item(
            group_id=lt[0], item_id="e2e-keep", item_no=1, moznosti=["distraktor"],
            verdict="KEEP",
        )
        replace = ledgers.add_item(
            group_id=lt[1],
            item_id="e2e-replace",
            item_no=2,
            slice_text="osebni",
            moznosti=[],
            verdict="REPLACE",
            replacement="osebnih",
            verifier="verified",
        )
        validation_item = ledgers.add_item(
            group_id=lv[0],
            item_id="e2e-validation",
            item_no=3,
            verdict="KEEP",
            backend="qwen3.8-27b-rtx3090",
        )
        sealed_item = ledgers.add_item(
            group_id=ls[0], item_id="e2e-sealed", item_no=4, verdict="KEEP"
        )
        output, sealed = self.build_and_run(ledgers)

        manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
        for split in ("train", "validation"):
            spec = manifest["splits"][split]
            data = (output / spec["file"]).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), spec["sha256"])
            sidecar = (output / spec["metadata_file"]).read_bytes()
            self.assertEqual(
                hashlib.sha256(sidecar).hexdigest(), spec["metadata_sha256"]
            )

        train_rows = self._read_jsonl(output / "train.jsonl")
        train_sidecars = self._read_jsonl(output / "metadata" / "train.jsonl")
        self.assertEqual(len(train_rows), 2)
        self.assertEqual(len(train_rows), len(train_sidecars))
        self.assertEqual(len(train_rows), manifest["splits"]["train"]["rows"])
        {
            json.loads(row["messages"][0]["content"])["izraz"]: row for row in train_rows
        }
        # Payload key order is the production serializer order.
        for row in train_rows:
            keys = json.loads(
                row["messages"][0]["content"],
                object_pairs_hook=lambda pairs: [k for k, _ in pairs],
            )
            self.assertEqual(keys, ["pred", "izraz", "za", "moznosti"])
        # Exact original payload string, assistant JSON only.
        for row in train_rows:
            user, assistant = row["messages"]
            self.assertEqual(user["role"], "user")
            self.assertEqual(assistant["role"], "assistant")
            self.assertIsInstance(user["content"], str)
            self.assertIsInstance(assistant["content"], str)
            assistant_obj = json.loads(assistant["content"])
            self.assertEqual(set(assistant_obj), {"replacement"})
        # Row alignment and sidecar fields.
        for _row, sidecar in zip(train_rows, train_sidecars, strict=True):
            # The fixed field SET (JSON object key order is not
            # contract; alignment is by row order and checksums).
            self.assertEqual(set(sidecar), set(E.SIDECAR_FIELDS))
            self.assertEqual(sidecar["split"], "train")
            self.assertEqual(group_split(sidecar["source_group_id"]), "train")
        # One KEEP (null) and one verified REPLACE per exact payload
        # string (the user content is the exact ledger payload).
        assistants = {
            r["messages"][0]["content"]:
            json.loads(r["messages"][1]["content"])["replacement"]
            for r in train_rows
        }
        self.assertIsNone(assistants[keep["target"]["payload"]])
        self.assertEqual(assistants[replace["target"]["payload"]], "osebnih")

        validation_rows = self._read_jsonl(output / "validation.jsonl")
        self.assertEqual(len(validation_rows), 1)
        self.assertEqual(
            json.loads(validation_rows[0]["messages"][0]["content"])["izraz"],
            validation_item["slice_text"],
        )
        # Operator-confirmed alias -> run profile mapping.
        train_quant = {
            row["source_group_id"]: row["generator_quantization"]
            for row in train_sidecars
        }
        self.assertTrue(all(q == "fp8" for q in train_quant.values()), train_quant)
        validation_sidecars = self._read_jsonl(output / "metadata" / "validation.jsonl")
        self.assertEqual(len(validation_sidecars), 1)
        self.assertEqual(
            validation_sidecars[0]["generator_quantization"], "q4"
        )
        self.assertEqual(E._quantization("qwen3.8-27b"), "fp8")
        self.assertEqual(E._quantization("qwen3.8-27b-rtx3090"), "q4")
        self.assertEqual(E._quantization("other-alias"), "unreported")

        # Sealed stays in its own restricted directory.
        sealed_rows = self._read_jsonl(sealed / "sealed.jsonl")
        self.assertEqual(len(sealed_rows), 1)
        self.assertEqual(
            json.loads(sealed_rows[0]["messages"][0]["content"])["izraz"],
            sealed_item["slice_text"],
        )
        sealed_manifest = json.loads((sealed / "manifest.json").read_text(encoding="utf-8"))
        spec = sealed_manifest["splits"]["sealed"]
        self.assertEqual(
            hashlib.sha256((sealed / spec["file"]).read_bytes()).hexdigest(),
            spec["sha256"],
        )

        # Checksums file verifies cleanly for both releases.
        for directory, name in ((output, "trainer"), (sealed, "sealed")):
            for line in (directory / "manifests" / "checksums.sha256").read_text(
                encoding="utf-8"
            ).splitlines():
                digest, _, rel = line.partition("  ")
                data = (directory / rel).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), digest.strip(), name)

        # Statistics: sealed only as a content-free commitment.
        statistics = json.loads((output / "statistics.json").read_text(encoding="utf-8"))
        self.assertEqual(set(statistics["splits"]["sealed"]), {"rows", "note"})
        self.assertEqual(statistics["splits"]["sealed"]["rows"], 1)
        self.assertEqual(statistics["splits"]["train"]["keep"], 1)
        self.assertEqual(statistics["splits"]["train"]["replace"], 1)

        # CLI path (content-free output).
        import subprocess

        env = dict(os.environ, OAP_ROLE="coding")
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "gams_dataset.export",
                "--tasks", str(self.root / "ledgers" / "tasks.jsonl"),
                "--answers", str(self.root / "ledgers" / "answers.jsonl"),
                "--targets", str(self.root / "ledgers" / "targets.jsonl"),
                "--decisions", str(self.root / "ledgers" / "decisions.jsonl"),
                "--excluded-groups", str(self.root / "ledgers" / "excluded.jsonl"),
                "--output", str(self.root / "release-cli"),
            ],
            capture_output=True,
            text=True,
            env=env,
            cwd=str(Path(__file__).resolve().parents[1]),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        counts = json.loads(result.stdout.splitlines()[0])
        self.assertEqual(counts["train_rows"], 2)
        self.assertTrue((self.root / "release-cli" / "train.jsonl").exists())

    def test_split_isolation_sealed_hidden_and_deterministic(self) -> None:
        groups = _groups_for_bands({"train": 1, "validation": 1, "sealed": 1})
        ledgers = Ledgers(self.root)
        ledgers.add_item(group_id=groups["train"][0], item_id="iso-t", item_no=20, verdict="KEEP")
        ledgers.add_item(
            group_id=groups["validation"][0], item_id="iso-v", item_no=21, verdict="KEEP"
        )
        sealed_group = groups["sealed"][0]
        ledgers.add_item(
            group_id=sealed_group,
            item_id="iso-s",
            item_no=22,
            verdict="REPLACE",
            replacement="popravljeno",
            verifier="verified",
            slice_text="napaka",
        )
        output, sealed = self.build_and_run(ledgers, "iso-release")

        # No sealed group identity anywhere in the trainer release.
        for path in output.rglob("*"):
            if path.is_file():
                self.assertNotIn(sealed_group, path.read_text(encoding="utf-8"), path.name)
        # But the sealed release carries it.
        self.assertIn(
            sealed_group,
            (sealed / "metadata" / "sealed.jsonl").read_text(encoding="utf-8"),
        )
        # Trainer split-groups manifest: only train/validation groups.
        split_groups = self._read_jsonl(output / "manifests" / "split-groups.jsonl")
        self.assertEqual({row["split"] for row in split_groups}, {"train", "validation"})
        # Sealed detailed stats live in the sealed directory.
        sealed_statistics = json.loads((sealed / "statistics.json").read_text(encoding="utf-8"))
        self.assertEqual(sealed_statistics["splits"]["sealed"]["rows"], 1)
        self.assertIn("by_stratum", sealed_statistics["splits"]["sealed"])

        # Determinism: a second run is byte-identical.
        paths = ledgers.write(self.root / "ledgers-2")
        output2 = self.root / "iso-release-2"
        E.export(
            paths["tasks"], paths["answers"], paths["targets"],
            paths["decisions"], paths["excluded"], output2,
        )
        for name in (
            "train.jsonl",
            "validation.jsonl",
            "metadata/train.jsonl",
            "metadata/validation.jsonl",
            "manifest.json",
            "statistics.json",
            "DATASET_CARD.md",
            "manifests/split-groups.jsonl",
            "manifests/exclusions.jsonl",
            "manifests/checksums.sha256",
            "private/lineage.jsonl",
        ):
            self.assertEqual(
                (output / name).read_bytes(),
                (output2 / name).read_bytes(),
                name,
            )

    def test_balance_sample_train_only(self) -> None:
        groups = _groups_for_bands({"train": 4})
        lt = groups["train"]
        ledgers = Ledgers(self.root)
        for n in range(3):  # three positive REPLACE
            ledgers.add_item(
                group_id=lt[n % len(lt)],
                item_id=f"bal-r{n}",
                item_no=30 + n,
                slice_text=f"napaka{n}",
                verdict="REPLACE",
                replacement=f"poprav{n}",
                verifier="verified",
            )
        for n in range(5):  # five positive KEEP -> sampled to 3
            ledgers.add_item(
                group_id=lt[n % len(lt)],
                item_id=f"bal-k{n}",
                item_no=40 + n,
                verdict="KEEP",
            )
        output, _ = self.build_and_run(ledgers, "bal-release")
        train_rows = self._read_jsonl(output / "train.jsonl")
        decisions = [json.loads(r["messages"][1]["content"])["replacement"] for r in train_rows]
        self.assertEqual(len(train_rows), 6)
        self.assertEqual(sum(1 for d in decisions if d is None), 3)
        self.assertEqual(sum(1 for d in decisions if d is not None), 3)
        statistics = json.loads((output / "statistics.json").read_text(encoding="utf-8"))
        self.assertEqual(statistics["excluded"]["balance_sample_dropped"], 2)
        exclusions = self._read_jsonl(output / "manifests" / "exclusions.jsonl")
        sampled = [row for row in exclusions if row["kind"] == "sample"]
        self.assertEqual(len(sampled), 2)
        self.assertTrue(all(row["reason"] == "balance-sample" for row in sampled))

    def test_split_mismatch_never_reassigned_and_blocked_splits(self) -> None:
        groups = _groups_for_bands({"train": 2, "validation": 1, "sealed": 1})
        lt, ls = groups["train"], groups["sealed"]
        ledgers = Ledgers(self.root)
        # A train-group answer that falsely claims validation: refused,
        # never reassigned into validation.
        ledgers.add_item(
            group_id=lt[0],
            item_id="mm-1",
            item_no=50,
            verdict="KEEP",
            answer_split="validation",
        )
        # A train group blocked ONLY from sealed remains in train.
        ledgers.exclude_group(lt[1], ["sealed"], "prior previous-test document")
        ledgers.add_item(
            group_id=lt[1], item_id="mm-2", item_no=51, verdict="KEEP"
        )
        # A sealed group blocked from sealed is excluded from sealed.
        ledgers.exclude_group(ls[0], ["sealed"], "prior previous-test document")
        ledgers.add_item(
            group_id=ls[0], item_id="mm-3", item_no=52, verdict="KEEP"
        )
        output, sealed = self.build_and_run(ledgers, "mm-release")
        train_rows = self._read_jsonl(output / "train.jsonl")
        validation_rows = self._read_jsonl(output / "validation.jsonl")
        sealed_rows = self._read_jsonl(sealed / "sealed.jsonl")
        self.assertEqual(len(train_rows), 1)
        self.assertEqual(
            json.loads(train_rows[0]["messages"][0]["content"])["izraz"],
            "oblika51",
        )
        self.assertEqual(len(validation_rows), 0)
        self.assertEqual(len(sealed_rows), 0)
        exclusions = self._read_jsonl(output / "manifests" / "exclusions.jsonl")
        reasons = {row["item_id"]: row["reason"] for row in exclusions if row["kind"] == "item"}
        self.assertEqual(reasons["mm-1"], "identity-mismatch")
        sealed_exclusions = self._read_jsonl(sealed / "manifests" / "exclusions.jsonl")
        sealed_reasons = {
            row["item_id"]: row["reason"] for row in sealed_exclusions if row["kind"] == "item"
        }
        self.assertTrue(sealed_reasons["mm-3"].startswith("excluded-group:"))

    def test_identity_mismatch_refused(self) -> None:
        groups = _groups_for_bands({"train": 1, "sealed": 1})
        lt, ls = groups["train"], groups["sealed"]
        ledgers = Ledgers(self.root)
        # Answer claims the SEaled group's split train-side lie: task is
        # sealed, answer row falsely claims train + the sealed group.
        ledgers.add_item(
            group_id=ls[0],
            item_id="lie-1",
            item_no=60,
            verdict="KEEP",
            task_split="train",
            answer_split="train",
            answer_group_id=ls[0],
        )
        ledgers.add_item(group_id=lt[0], item_id="lie-ok", item_no=61, verdict="KEEP")
        output, sealed = self.build_and_run(ledgers, "lie-release")
        train_rows = self._read_jsonl(output / "train.jsonl")
        sealed_rows = self._read_jsonl(sealed / "sealed.jsonl")
        self.assertEqual(len(train_rows), 1)
        self.assertEqual(
            json.loads(train_rows[0]["messages"][0]["content"])["izraz"],
            "oblika61",
        )
        self.assertEqual(len(sealed_rows), 0)
        lineage = self._read_jsonl(output / "private" / "lineage.jsonl")
        self.assertEqual([row["item_id"] for row in lineage], ["lie-ok"])
        exclusions = self._read_jsonl(output / "manifests" / "exclusions.jsonl")
        reasons = {row["item_id"]: row["reason"] for row in exclusions if row["kind"] == "item"}
        # The refusal is recorded in the release that owns the
        # group's deterministic split (sealed), so the lie can never
        # route into the trainer release.
        self.assertNotIn("lie-1", reasons)
        sealed_exclusions = self._read_jsonl(sealed / "manifests" / "exclusions.jsonl")
        sealed_reasons = {
            row["item_id"]: row["reason"]
            for row in sealed_exclusions
            if row["kind"] == "item"
        }
        self.assertEqual(sealed_reasons["lie-1"], "identity-mismatch")
        # And the sealed group identity stays out of the trainer files.
        for path in output.rglob("*"):
            if path.is_file():
                self.assertNotIn(ls[0], path.read_text(encoding="utf-8"), path.name)

    def test_span_payload_mismatch_and_duplicate_identity_refused(self) -> None:
        groups = _groups_for_bands({"train": 4})
        lt = groups["train"]
        ledgers = Ledgers(self.root)
        # Slice in the target row does not equal the original span text.
        ledgers.add_item(
            group_id=lt[0],
            item_id="span-1",
            item_no=70,
            verdict="KEEP",
            target_slice="drugi-tekst",
        )
        # Empty span (start == end) is refused.
        ledgers.add_item(
            group_id=lt[2],
            item_id="span-2",
            item_no=76,
            slice_text="",
            target_slice="",
            verdict="KEEP",
        )
        # KEEP with a non-null replacement is a malformed ledger row.
        ledgers.add_item(
            group_id=lt[3],
            item_id="keep-nonnull",
            item_no=77,
            verdict="KEEP",
            replacement="necaksnullo",
        )
        # Duplicate identity: the same answer row appears twice.
        good = ledgers.add_item(
            group_id=lt[1], item_id="dup-1", item_no=71, verdict="KEEP"
        )
        ledgers.answers.append(dict(good["answer"]))
        output, _ = self.build_and_run(ledgers, "span-release")
        exclusions = self._read_jsonl(output / "manifests" / "exclusions.jsonl")
        reasons = {row["item_id"]: row["reason"] for row in exclusions if row["kind"] == "item"}
        self.assertEqual(reasons["span-1"], "span-payload-mismatch")
        self.assertEqual(reasons["span-2"], "span-payload-mismatch")
        self.assertEqual(reasons["keep-nonnull"], "keep-excluded:non-null-replacement")
        self.assertEqual(reasons["dup-1"], "duplicate-identity")
        train_rows = self._read_jsonl(output / "train.jsonl")
        self.assertEqual(train_rows, [])

    def test_recheck_uncertain_keep_excluded(self) -> None:
        groups = _groups_for_bands({"train": 1})
        ledgers = Ledgers(self.root)
        ledgers.add_item(
            group_id=groups["train"][0],
            item_id="rc-uncertain",
            item_no=80,
            verdict="KEEP",
            verifier="recheck-uncertain",
        )
        output, _ = self.build_and_run(ledgers, "rc-release")
        self.assertEqual(self._read_jsonl(output / "train.jsonl"), [])
        exclusions = self._read_jsonl(output / "manifests" / "exclusions.jsonl")
        reasons = {row["item_id"]: row["reason"] for row in exclusions if row["kind"] == "item"}
        self.assertEqual(reasons["rc-uncertain"], "keep-excluded:recheck-uncertain")

    def test_wider_uncertain_and_unverified_excluded(self) -> None:
        groups = _groups_for_bands({"train": 3})
        lt = groups["train"]
        ledgers = Ledgers(self.root)
        ledgers.add_item(
            group_id=lt[0], item_id="ex-wider", item_no=90,
            verdict="WIDER", replacement="vecji izraz", exclusion="wider-abstention",
        )
        ledgers.add_item(
            group_id=lt[1], item_id="ex-uncertain", item_no=91,
            verdict="UNCERTAIN", exclusion="uncertain",
        )
        ledgers.add_item(
            group_id=lt[2], item_id="ex-unverified", item_no=92,
            slice_text="napaka", verdict="REPLACE", replacement="popravek",
            verifier=None,
        )
        output, _ = self.build_and_run(ledgers, "ex-release")
        self.assertEqual(self._read_jsonl(output / "train.jsonl"), [])
        exclusions = self._read_jsonl(output / "manifests" / "exclusions.jsonl")
        reasons = {row["item_id"]: row["reason"] for row in exclusions if row["kind"] == "item"}
        self.assertTrue(reasons["ex-wider"].startswith("excluded:wider"))
        self.assertTrue(reasons["ex-uncertain"].startswith("excluded:uncertain"))
        self.assertEqual(reasons["ex-unverified"], "replace-unverified")

    def test_unsafe_output_refused(self) -> None:
        groups = _groups_for_bands({"train": 1})
        ledgers = Ledgers(self.root)
        ledgers.add_item(group_id=groups["train"][0], item_id="unsafe", item_no=95, verdict="KEEP")
        paths = ledgers.write(self.root / "ledgers")
        with self.assertRaises(E.ExportError):
            E.export(
                paths["tasks"], paths["answers"], paths["targets"],
                paths["decisions"], paths["excluded"], paths["tasks"].parent,
            )
        symlink = self.root / "link-release"
        os.symlink(self.root, symlink)
        with self.assertRaises(E.ExportError):
            E.export(
                paths["tasks"], paths["answers"], paths["targets"],
                paths["decisions"], paths["excluded"], symlink,
            )
        # Refusals happen before any output is created; inputs intact.
        self.assertTrue(paths["tasks"].exists())

    def test_load_targets_join_and_selected_only(self) -> None:
        groups = _groups_for_bands({"train": 1})
        ledgers = Ledgers(self.root)
        selected = ledgers.add_item(
            group_id=groups["train"][0], item_id="lt-selected", item_no=100, verdict="KEEP"
        )
        ledgers.add_item(
            group_id=groups["train"][0],
            item_id="lt-supplemental",
            item_no=101,
            verdict="KEEP",
            selection_reason="eligible-not-selected:review-budget",
        )
        ledgers.add_item(
            group_id=groups["train"][0],
            item_id="lt-no-payload",
            item_no=102,
            verdict="KEEP",
            payload=None,
            selection_reason="eligible-not-selected:group-member-uncalled",
        )
        paths = ledgers.write(self.root / "ledgers")
        targets = T.load_targets(paths["targets"], paths["answers"])
        self.assertEqual([row.item_id for row in targets], [selected["target"]["item_id"]])
        row = targets[0]
        self.assertEqual(row.task_id, selected["task"]["task_id"])
        self.assertEqual(row.group_id, groups["train"][0])
        self.assertEqual(row.split, "train")
        self.assertEqual(row.slice_text, selected["slice_text"])


if __name__ == "__main__":
    unittest.main()

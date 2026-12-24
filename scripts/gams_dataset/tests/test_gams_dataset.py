"""Focused checks for the offline GaMS dataset collector (order
057-a).  Synthetic and offline: no live model traffic, no private
operator paths - the one engine integration case builds a tiny real
SQLite corpus and a tiny real COLESLAW schema-v2 index from the
existing concept-verification fixtures and skips cleanly when the
qualified Pandoc is unavailable.

Covers: stable identities and split determinism, ledger resume
safety, intake fail-closed rules and exclusions, the live runner's
exclusive-attempt resume (done-skip, failed-advance, exhaustion,
crash recovery, imported-answer skip, one outstanding per backend,
live opt-in), and the pinned-engine capture (actual calls
authoritative, group member binding, updated-view payload,
supplemental and group-replaced records).
"""

from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
import unittest.mock
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "concept-verification"))
sys.path.insert(0, str(REPO_ROOT / "concept-verification" / "tests"))

from gams_dataset import (  # noqa: E402
    SCHEMA_VERSION,
    group_bucket,
    group_split,
    stable_id,
    task_identity,
    utf8_sha256,
)
from gams_dataset.capture import (  # noqa: E402
    CaptureSession,
    RecordingKeepReviewer,
    answer_row,
    build_capture_engine,
    capture_answer,
    route_from_evidence,
    target_row,
    write_answer_rows,
)
from gams_dataset.intake import IntakeError, intake_tasks  # noqa: E402
from gams_dataset.runner import (  # noqa: E402
    GenerationError,
    generate_one,
    load_provider,
    run_generation,
)
from gams_dataset.store import LedgerStore, StoreError  # noqa: E402
from gams_dataset.teacher import CapturedExchange  # noqa: E402

PROVIDER = {"base_url": "http://127.0.0.1:9/responses", "token": "test-token"}


def _task_row(group_id: str, task_id: str, prompt: str = "prompt") -> dict:
    return {
        "schema": SCHEMA_VERSION,
        "group_id": group_id,
        "task_id": task_id,
        "split": group_split(group_id),
        "domain": "law",
        "provenance": "test provenance",
        "prompt": prompt,
    }


def _exchange(
    http_status: int,
    response_status: str,
    answer: str | None,
    error: str | None,
    raw_model: str = "qwen-test",
) -> CapturedExchange:
    return CapturedExchange(
        request_body={"model": raw_model},
        http_status=http_status,
        response_status=response_status,
        reasoning=None,
        usage=None,
        extracted=answer,
        error=error,
        raw_sha256=None,
        raw_length=0,
    )


class _FakeCapture:
    """Offline stand-in for the shared gateway capture: writes the
    exact request bytes at dispatch and the raw response bytes as
    received, and tracks per-backend outstanding requests."""

    def __init__(self, script: list) -> None:
        self.script = list(script)
        self.calls: list[tuple[str, int]] = []
        self.in_flight_by_model: dict[str, int] = {}
        self.peak: dict[str, int] = {}
        self.lock = threading.Lock()

    def __call__(
        self,
        messages: list[dict[str, str]],
        model: str,
        effort: str,
        attempt_metadata: dict,
    ) -> CapturedExchange:
        with self.lock:
            self.in_flight_by_model[model] = (
                self.in_flight_by_model.get(model, 0) + 1
            )
            self.peak[model] = max(self.peak.get(model, 0),
                                   self.in_flight_by_model[model])
            self.calls.append((model, attempt_metadata.get("attempt_number")))
            spec = self.script[0] if self.script else ("completed", "ok-answer")
            self.script[:] = self.script[1:]
        try:
            (Path(attempt_metadata["request_path"])).write_bytes(b'{"request":"exact"}')
            if spec[0] == "completed":
                raw = json.dumps(
                    {"id": "x", "model": "qwen-test", "status": "completed",
                     "output": [{"type": "message", "content": [
                         {"type": "output_text", "text": spec[1]}]}],
                     "usage": {"input_tokens": 1, "output_tokens": 1, "total_tokens": 2}},
                    ensure_ascii=False,
                ).encode("utf-8")
                Path(attempt_metadata["raw_path"]).write_bytes(raw)
                return _exchange(200, "completed", spec[1], None)
            if spec[0] == "http-error":
                Path(attempt_metadata["raw_path"]).write_bytes(b'{"status":"failed"}')
                return _exchange(500, "failed", None, "HTTPError")
            Path(attempt_metadata["raw_path"]).write_bytes(b"partial bytes")
            return _exchange(200, "in_progress", None, "IncompleteResponse")
        finally:
            with self.lock:
                self.in_flight_by_model[model] -= 1


class _RunnerHarness:
    def __init__(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.store = LedgerStore(self.root)
        self.group = f"test-group-{stable_id(self.root.name)[:8]}"
        self.tasks = [_task_row(self.group, f"t{i}") for i in range(3)]
        for task in self.tasks:
            self.store.tasks.add(task)
        self.fake = _FakeCapture([])

    def teardown(self) -> None:
        self.temp.cleanup()


class IdentityTests(unittest.TestCase):
    def test_stable_ids_are_deterministic_and_distinct(self) -> None:
        self.assertEqual(stable_id("a", "b"), stable_id("a", "b"))
        self.assertNotEqual(stable_id("a", "b"), stable_id("b", "a"))
        self.assertNotEqual(stable_id("a", 1), stable_id("a", "1"))
        self.assertEqual(len(stable_id("x")), 64)

    def test_split_is_deterministic_and_range_consistent(self) -> None:
        # Pinned known value (verified at intake).
        self.assertEqual(group_split("original-v1:law:01"), "train")
        self.assertEqual(group_bucket("original-v1:law:01"), 15)
        for i in range(40):
            group_id = f"synthetic-{i}"
            bucket = group_bucket(group_id)
            self.assertEqual(bucket, int(stable_id(120037, group_id), 16) % 100)
            expected = (
                "train" if bucket < 80 else "validation" if bucket < 90 else "sealed"
            )
            self.assertEqual(group_split(group_id), expected)

    def test_digest_and_task_identity(self) -> None:
        import hashlib

        self.assertEqual(utf8_sha256("x"), hashlib.sha256(b"x").hexdigest())
        self.assertEqual(task_identity("g", "t"), stable_id("task", "g", "t"))


class LedgerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.store = LedgerStore(Path(self.temp.name))

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_duplicate_key_is_rejected(self) -> None:
        row = {"schema": SCHEMA_VERSION, "task_id": "a"}
        self.store.tasks.add(row)
        with self.assertRaises(StoreError):
            self.store.tasks.add(row)

    def test_job_state_is_atomic_and_keyed(self) -> None:
        self.store.job_set("j1", {"status": "started"})
        self.store.job_set("j1", {"status": "done"})
        self.store.job_set("j2", {"status": "failed"})
        self.assertEqual(self.store.job_get("j1")["status"], "done")
        rows = [
            json.loads(line)
            for line in (self.store.root / "state" / "jobs.jsonl").read_text().splitlines()
        ]
        self.assertEqual([r["job_id"] for r in rows], ["j1", "j2"])

    def test_has_field_value(self) -> None:
        row = {"schema": SCHEMA_VERSION, "task_id": "a", "answer_id": "ans-1"}
        self.store.tasks.add(row)
        self.store.answers.add(row)
        self.assertTrue(self.store.answers.has_field_value("answer_id", "ans-1"))
        self.assertFalse(self.store.answers.has_field_value("answer_id", "ans-2"))


class CliModeTests(unittest.TestCase):
    """The offline CLI must enforce owner-only creation even when the
    inherited process umask is group/permissive (an earlier standard
    CLI ramp inherited umask 002 and produced 0664 files)."""

    def test_cli_enforces_owner_only_modes_under_umask_002(self) -> None:
        temp = tempfile.TemporaryDirectory()
        try:
            base = Path(temp.name)
            root = base / "state"
            group = f"umask-group-{stable_id(root.name)[:8]}"
            task_path = base / "tasks.jsonl"
            task_path.write_text(
                json.dumps(_task_row(group, "umask-1"), ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            code = (
                "import os, sys\n"
                "os.umask(0o002)\n"
                "from gams_dataset.cli import main\n"
                "sys.exit(main(['intake', '--root', "
                + json.dumps(str(root))
                + ", '--tasks', "
                + json.dumps(str(task_path))
                + "]))\n"
            )
            env = dict(os.environ)
            env["PYTHONPATH"] = str(REPO_ROOT / "scripts")
            proc = subprocess.run(
                [sys.executable, "-B", "-c", code],
                capture_output=True, text=True, env=env, check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            paths = sorted(p for p in root.rglob("*") if p.is_file())
            self.assertTrue(paths, "intake created no durable files")
            for path in sorted(root.rglob("*")):
                mode = stat.S_IMODE(path.stat().st_mode)
                want = 0o700 if path.is_dir() else 0o600
                self.assertEqual(
                    mode, want, f"{path.relative_to(root)}: {oct(mode)}"
                )
        finally:
            temp.cleanup()


class IntakeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.store = LedgerStore(self.root)
        self.group = f"intake-group-{stable_id(self.root.name)[:8]}"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _write(self, name: str, rows: list[dict]) -> Path:
        path = self.root / name
        path.write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
            encoding="utf-8",
        )
        return path

    def _row(self, task_id: str, **over: object) -> dict:
        row = _task_row(self.group, task_id)
        row.update(over)
        return row

    def test_replays_idempotently_and_counts(self) -> None:
        path = self._write("tasks.jsonl", [self._row("a"), self._row("b")])
        first = intake_tasks(self.store, [path])
        second = intake_tasks(self.store, [path])
        self.assertEqual(first["counts"]["added"], 2)
        self.assertEqual(second["counts"]["already_ledgered"], 2)
        self.assertEqual(len(self.store.tasks), 2)

    def test_split_mismatch_fails_closed(self) -> None:
        path = self._write("bad.jsonl", [self._row("a", split="sealed")])
        with self.assertRaises(IntakeError):
            intake_tasks(self.store, [path])
        self.assertEqual(len(self.store.tasks), 0)

    def test_provenance_rules(self) -> None:
        good = self._write("good.jsonl", [
            self._row("a", provenance={"source": "doc-1", "documents": 3}),
        ])
        self.assertEqual(intake_tasks(self.store, [good])["counts"]["added"], 1)
        bad = self._write("bad.jsonl", [self._row("b", provenance="  ")])
        with self.assertRaises(IntakeError):
            intake_tasks(self.store, [bad])

    def test_exclusions_block_splits_and_conflict_fails(self) -> None:
        path = self._write("tasks.jsonl", [self._row("a")])
        # Phase 1 records the NARROW set (prior training: sealed only).
        narrow = self.root / "previous-train-document-ids.txt"
        narrow.write_text(self.group + "\n", encoding="utf-8")
        intake_tasks(self.store, [path], exclusions=[narrow])
        self.assertEqual(len(self.store.exclusions), 1)
        stored = self.store.exclusions.get(self.group)
        self.assertEqual(stored["blocked_splits"], ["sealed"])
        # Phase 2: the same group was prior EVALUATION too (blocked
        # train+sealed).  An existing excluded group is never
        # reassigned: the widening union fails closed.
        blocked = self.root / "previous-test-document-ids.txt"
        blocked.write_text(self.group + "\n", encoding="utf-8")
        with self.assertRaises(IntakeError):
            intake_tasks(self.store, [path], exclusions=[narrow, blocked])
        # Phase 3: replaying the recorded set stays safe and the
        # stored row is unchanged.
        intake_tasks(self.store, [path], exclusions=[narrow])
        self.assertEqual(self.store.exclusions.get(self.group)["blocked_splits"],
                         ["sealed"])
        self.assertEqual(len(self.store.exclusions), 1)

    def test_artifact_manifest_mismatch_fails_closed(self) -> None:
        path = self._write("tasks.jsonl", [self._row("a")])
        manifest = self.root / "task-inputs.sha256"
        manifest.write_text("0" * 64 + "  " + path.name + "\n", encoding="utf-8")
        with self.assertRaises(IntakeError):
            intake_tasks(self.store, [path], manifest=manifest)
        self.assertEqual(len(self.store.tasks), 0)


class RunnerResumeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.harness = _RunnerHarness()

    def tearDown(self) -> None:
        self.harness.teardown()

    def _generate(self, script: list, task_index: int = 0) -> dict:
        import gams_dataset.runner as runner

        self.harness.fake.script = list(script)
        fake = self.harness.fake
        with unittest.mock.patch.object(runner, "gateway_request_capture", fake):
            return generate_one(
                self.harness.store, self.harness.tasks[task_index], "qwen-a", PROVIDER
            )

    def test_done_job_skips_and_keeps_single_answer_row(self) -> None:
        first = self._generate([("completed", "answer-a")])
        self.assertEqual(first["status"], "done")
        second = self._generate([("completed", "answer-a-again")])
        self.assertEqual(second["status"], "skipped")
        self.assertEqual(second["answer_id"], first["answer_id"])
        answers = [r for r in self.harness.store.answers]
        self.assertEqual(len(answers), 1)
        self.assertEqual(answers[0]["original"], "answer-a")
        self.assertEqual(answers[0]["attempt_number"], 1)
        self.assertEqual(answers[0]["backend_revision"], "qwen-test")

    def test_failed_attempt_advances_to_new_exclusive_attempt(self) -> None:
        failed = self._generate([("http-error", None)])
        self.assertEqual(failed["status"], "failed")
        done = self._generate([("completed", "answer-b")])
        self.assertEqual(done["status"], "done")
        job_rows = [
            self.harness.store.job_get(
                stable_id("job", "generate", "t0", "qwen-a", n)
            )
            for n in (1, 2)
        ]
        self.assertEqual(job_rows[0]["status"], "failed")
        self.assertEqual(job_rows[1]["status"], "done")
        exchange1 = self.harness.store.root / "exchanges" / "train" / failed["exchange"]
        exchange2 = self.harness.store.root / "exchanges" / "train" / done["exchange"]
        self.assertTrue((exchange1 / "attempt.json").exists())
        self.assertFalse((exchange1 / "answer.txt").exists())
        self.assertTrue((exchange2 / "answer.txt").exists())
        answers = list(self.harness.store.answers)
        self.assertEqual(len(answers), 1)
        self.assertEqual(answers[0]["attempt_number"], 2)

    def test_exhaustion_after_bounded_failures(self) -> None:
        self._generate([("incomplete", None)])
        second = self._generate([("http-error", None)])
        self.assertEqual(second["status"], "exhausted")
        third = self._generate([])
        self.assertEqual(third["status"], "exhausted")
        self.assertEqual(len(self.harness.store.answers), 0)
        self.assertEqual(len(self.harness.fake.calls), 2)

    def test_reservation_is_durable_before_dispatch(self) -> None:
        # A crashed run (reservation written, no response) leaves a
        # started job that the next run must NOT reuse.
        import gams_dataset.runner as runner

        crashed = False

        class _Crash(Exception):
            pass

        def crash_at_http(messages, model, effort, attempt_metadata):
            nonlocal crashed
            crashed = True
            (Path(attempt_metadata["request_path"])).write_bytes(b"{}")
            raise _Crash()

        with unittest.mock.patch.object(
            runner, "gateway_request_capture", crash_at_http
        ), self.assertRaises(_Crash):
            generate_one(self.harness.store, self.harness.tasks[0], "qwen-a", PROVIDER)
        self.assertTrue(crashed)
        job = self.harness.store.job_get(
            stable_id("job", "generate", "t0", "qwen-a", 1)
        )
        self.assertEqual(job["status"], "started")
        result = self._generate([("completed", "recovered-run")])
        self.assertEqual(result["status"], "done")
        self.assertEqual(
            result["exchange"],
            stable_id("attempt", "t0", "qwen-a", 2),
        )

    def test_archived_completed_body_recovers_without_job(self) -> None:
        store = self.harness.store
        task = self.harness.tasks[1]
        attempt_id = stable_id("attempt", task["task_id"], "qwen-a", 1)
        exchange = store.root / "exchanges" / task["split"] / attempt_id
        exchange.mkdir(parents=True)
        (exchange / "answer.txt").write_text("crashed-but-complete", encoding="utf-8")
        (exchange / "response.raw").write_bytes(
            json.dumps({"model": "qwen-test", "status": "completed"}).encode()
        )
        first = generate_one(store, task, "qwen-a", PROVIDER)
        self.assertEqual(first, {"status": "skipped", "recovered": True})
        second = generate_one(store, task, "qwen-a", PROVIDER)
        self.assertEqual(second["status"], "skipped")
        self.assertNotIn("recovered", second)
        answers = [r for r in store.answers if r["task_id"] == task["task_id"]]
        self.assertEqual(len(answers), 1)
        self.assertEqual(answers[0]["original"], "crashed-but-complete")
        self.assertEqual(answers[0]["attempt_id"], attempt_id)
        self.assertEqual(
            (store.root / "exchanges" / task["split"] / answers[0]["attempt_id"]), exchange
        )

    def test_imported_answer_without_job_is_never_regenerated(self) -> None:
        store = self.harness.store
        task = self.harness.tasks[2]
        row = answer_row(task, "qwen-a", "qwen-test", "reasoning:low", "imported", 1)
        store.answers.add(row)
        result = self._generate([("completed", "should-not-happen")], task_index=2)
        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["answer_id"], row["answer_id"])
        self.assertEqual(len(self.harness.fake.calls), 0)

    def test_one_outstanding_per_backend_across_parallel_backends(self) -> None:
        import gams_dataset.runner as runner

        slow = ("completed", "slow-answer")
        fake = _FakeCapture([])
        script_len = 2 * len(self.harness.tasks) * 2
        fake.script = [slow] * script_len
        with unittest.mock.patch.object(runner, "gateway_request_capture", fake), \
                unittest.mock.patch.object(runner, "load_provider", lambda: PROVIDER), \
                unittest.mock.patch.dict(os.environ, {"GAMS_DATASET_LIVE": "1"}):
            run_generation(
                self.harness.store,
                ("qwen-a", "qwen-b"),
                limit=len(self.harness.tasks),
            )
        self.assertEqual(fake.peak.get("qwen-a", 0), 1)
        self.assertEqual(fake.peak.get("qwen-b", 0), 1)
        self.assertEqual(len(fake.calls), 6)
        self.assertEqual(len(list(self.harness.store.answers)), 6)

    def test_live_opt_in_is_required(self) -> None:
        import gams_dataset.runner as runner

        with unittest.mock.patch.object(
            runner, "load_provider", lambda: PROVIDER
        ), self.assertRaises(PermissionError):
            run_generation(self.harness.store, ("qwen-a",))

    def test_provider_config_is_validated(self) -> None:
        path = Path(self.harness.root) / "provider.toml"
        path.write_text('[model_providers]\n', encoding="utf-8")
        with self.assertRaises(GenerationError):
            load_provider(path)


class CaptureIntegrationTests(unittest.TestCase):
    """The pinned engine over a tiny real corpus and a tiny real
    COLESLAW schema-v2 index (existing concept-verification
    fixtures).  Skips cleanly without the qualified Pandoc."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.pandoc = os.environ.get("CONCEPT_PANDOC", "").strip() or shutil.which("pandoc")
        if not cls.pandoc:
            raise unittest.SkipTest("qualified Pandoc unavailable")
        from tests.test_coleslaw_integration import (  # noqa: E402
            GROUP_ANSWER,
            _corpus_db,
            _group_index_db,
        )

        cls.group_answer = GROUP_ANSWER
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name)
        cls.corpus = _corpus_db(cls.root)
        cls.index = _group_index_db(cls.root)
        cls.profile = cls.root / "profile.toml"
        cls.profile.write_text(
            "[review]\n"
            "characters_per_call = 16\n"
            "targets_per_call = 1\n"
            "context_codepoints = 240\n"
            "max_prompt_codepoints = 16384\n"
            "max_output_tokens = 1536\n"
            "max_request_bytes = 32768\n"
            "max_response_bytes = 32768\n"
            "timeout_seconds = 15.0\n"
            'reasoning_effort = "low"\n'
            "post_llm_verification = false\n"
            "[gams]\n"
            "enabled = true\n"
            'base_url = "http://127.0.0.1:9/v1"\n'
            'model = "gams-test"\n'
            "[coleslaw]\n"
            "enabled = true\n"
            f"index_path = {str(cls.index)!r}\n"
            "[grammar]\n"
            "enabled = true\n",
            encoding="utf-8",
        )
        cls.engine = build_capture_engine(cls.profile, cls.corpus)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temp.cleanup()

    def test_keep_all_capture_records_actual_calls_and_group_binding(self) -> None:
        with CaptureSession(self.engine) as session:
            report = capture_answer(self.engine, session, self.group_answer)
        self.assertEqual(report["review_calls"], 2)
        selected = [r for r in report["rows"] if r["selection_reason"] == "selected"]
        self.assertEqual(len(selected), 2)
        self.assertEqual(selected[0]["start"], 6)
        self.assertEqual(selected[0]["end"], 13)
        self.assertEqual(selected[0]["slice"], "modrega")
        self.assertEqual(selected[0]["group_step"], 0)
        self.assertEqual(selected[0]["view_revision"], 1)
        self.assertEqual(selected[1]["slice"], "velikega")
        self.assertEqual(selected[1]["group_step"], 1)
        self.assertEqual(selected[1]["view_revision"], 2)
        self.assertEqual(selected[1]["start"], 14)
        self.assertEqual(selected[1]["end"], 22)
        for row in selected:
            payload = json.loads(row["payload"])
            self.assertEqual(list(payload), ["pred", "izraz", "za", "moznosti"])
        self.assertEqual(selected[0]["payload"].split('"izraz":"')[1].split('"')[0], "modrega")
        anchor = [
            r for r in report["rows"]
            if r["selection_reason"] == "eligible-not-selected:group-replaced"
        ]
        self.assertEqual(len(anchor), 1)
        self.assertEqual((anchor[0]["start"], anchor[0]["end"]), (14, 27))
        self.assertEqual(anchor[0]["slice"], "velikega kuča")
        self.assertIsNone(anchor[0]["payload"])

    def test_reused_engine_does_not_carry_previous_answer_state(self) -> None:
        with CaptureSession(self.engine) as session:
            first = capture_answer(self.engine, session, self.group_answer)
        with CaptureSession(self.engine) as session:
            second = capture_answer(self.engine, session, "To je novo.")
        self.assertEqual(first["review_calls"], 2)
        self.assertEqual(second["review_calls"], 0)
        self.assertEqual(second["selection_pool_size"], 0)

    def test_lead_edit_puts_second_member_on_the_updated_view(self) -> None:
        from batch_review import BatchProposal, BatchResult  # noqa: E402

        engine = self.engine
        keep_all = engine.reviewer

        class LeadEditReviewer:
            def __init__(self, inner: RecordingKeepReviewer) -> None:
                self.inner = inner
                self.policy = inner.policy
                # The capture contract: same ledger state as the inner
                # keep-all reviewer (payloads and calls are shared).
                self.lock = inner.lock
                self.calls = inner.calls
                self.payloads = inner.payloads

            def reset(self) -> None:
                self.inner.reset()

            def review_batch(self, sentence: str, targets: tuple) -> BatchResult:
                proposal = {}
                for target in targets:
                    if target.target == "modrega" and "modra" in target.suggestions:
                        proposal[target.id] = BatchProposal(target.id, False, "modra", False)
                    else:
                        proposal[target.id] = BatchProposal(target.id, True, None, False)
                result = self.inner.review_batch(sentence, targets)
                return BatchResult(proposal, result.usage)

        engine.reviewer = LeadEditReviewer(keep_all)
        try:
            with CaptureSession(self.engine) as session:
                report = capture_answer(self.engine, session, self.group_answer)
        finally:
            engine.reviewer = keep_all
        self.assertEqual(report["review_calls"], 2)
        selected = [r for r in report["rows"] if r["selection_reason"] == "selected"]
        self.assertEqual(len(selected), 2)
        member2 = selected[1]
        self.assertEqual(member2["view_revision"], 2)
        # The rebased second member still cites its ORIGINAL span...
        self.assertEqual((member2["start"], member2["end"]), (14, 22))
        # ...while its payload reflects the ACTUAL updated local view.
        original_view_payload = self._payload_for_original_view("velikega", (14, 22))
        self.assertNotEqual(member2["payload"], original_view_payload)
        payload = json.loads(member2["payload"])
        self.assertTrue(payload["pred"].endswith("modra "))
        self.assertEqual(payload["izraz"], "velikega")

    def _payload_for_original_view(self, word: str, span: tuple[int, int]) -> str:
        with CaptureSession(self.engine) as session:
            report = capture_answer(self.engine, session, self.group_answer)
        row = next(
            r for r in report["rows"]
            if r["selection_reason"] == "selected" and r["slice"] == word
        )
        return row["payload"]

    def test_rows_are_stable_and_idempotent(self) -> None:
        task = _task_row(f"capture-group-{stable_id('c')[:8]}", "cap-1")
        store = LedgerStore(Path(tempfile.mkdtemp(prefix="gams-store-")))
        store.tasks.add(task)
        row = answer_row(task, "qwen-a", "qwen-test", "reasoning:low", "x", 1)
        with CaptureSession(self.engine) as session:
            report = capture_answer(self.engine, session, self.group_answer)
        first = write_answer_rows(store, {}, [(task, row, report)])
        second = write_answer_rows(store, {}, [(task, row, report)])
        self.assertEqual(first["answers_added"], 1)
        self.assertEqual(first["targets_added"], len(report["rows"]))
        self.assertEqual(second["answers_existing"], 1)
        self.assertEqual(second["targets_existing"], len(report["rows"]))
        for record in report["rows"]:
            self.assertEqual(
                target_row(row, record)["item_id"],
                stable_id(
                    "target",
                    row["answer_id"],
                    record["start"],
                    record["end"],
                    record["route"],
                    record["view_revision"],
                    record["group_step"],
                ),
            )


class RouteLabelTests(unittest.TestCase):
    def test_route_from_evidence(self) -> None:
        self.assertEqual(route_from_evidence({"grammar_route": "adjective"}), "grammar")
        self.assertEqual(route_from_evidence({"foreign_route": True}), "foreign")
        self.assertEqual(route_from_evidence({"coleslaw_phrase": True}), "coleslaw_phrase")
        self.assertEqual(route_from_evidence({"unigram": {}}), "spelling")


if __name__ == "__main__":
    unittest.main()

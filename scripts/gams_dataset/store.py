"""Private durable JSONL ledgers and resumable state (order 057-a).

The state root is operator-supplied (0700 private storage); nothing
here prints row content.  Ledgers are append-only JSONL, one
compact UTF-8 object per line, schema version 1; a ledger refuses a
second write of an already-seen row key (resume safety) and is
verified by row checksums in ``manifest.json`` at the state root.

Layout (all under the state root)::

    schema-version                "1"
    ledgers/tasks.jsonl           parent tasks (intake)
    ledgers/answers.jsonl         completed answers (one row per attempt)
    ledgers/targets.jsonl         every eligible target, selected or not
    ledgers/decisions.jsonl       final teacher decisions per item
    ledgers/exclusions.jsonl      excluded groups, recorded once, immutable
    state/jobs.jsonl              resumable job state, keyed by job id
    exchanges/<split>/...         full model exchange archive (per attempt)
    exports/...                   trainer exports (secondary pane)
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
from pathlib import Path

from gams_dataset import SCHEMA_VERSION

LEDGERS = ("tasks", "answers", "targets", "decisions", "exclusions")


class StoreError(Exception):
    """Invalid or unsafe state (duplicate key, schema mismatch)."""


def _load_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _append_jsonl(path: Path, row: dict) -> None:
    line = json.dumps(row, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")
        handle.flush()
        os.fsync(handle.fileno())


class Ledger:
    """One append-only JSONL ledger keyed by a named row field."""

    def __init__(self, path: Path, key: str) -> None:
        self.path = path
        self.key = key
        self._rows = _load_jsonl(path)
        self._seen: set[str] = {row[key] for row in self._rows}

    def __len__(self) -> int:
        return len(self._rows)

    def __iter__(self):
        return iter(self._rows)

    def get(self, row_key: str) -> dict | None:
        for row in self._rows:
            if row[self.key] == row_key:
                return row
        return None

    def has_field_value(self, field: str, value: object) -> bool:
        """True when any row carries the named field with this value
        (the capture idempotency check by parent identity)."""
        return any(row.get(field) == value for row in self._rows)

    def add(self, row: dict) -> None:
        if row.get("schema") != SCHEMA_VERSION:
            raise StoreError("row schema version")
        row_key = row[self.key]
        if row_key in self._seen:
            raise StoreError(f"duplicate {self.key} {row_key[:16]}")
        self._seen.add(row_key)
        self._rows.append(row)
        _append_jsonl(self.path, row)


class LedgerStore:
    """The four shared ledgers plus resumable job state.

    Thread-safe within one process (the collector runs one writer
    thread per ledger); every add is fsynced before it returns so a
    crash resumes from the last durable row, never past it."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.root.mkdir(mode=0o700, exist_ok=True)
        for parent in (self.root / "ledgers", self.root / "state", self.root / "exchanges"):
            parent.mkdir(mode=0o700, exist_ok=True)
        marker = self.root / "schema-version"
        if marker.exists():
            if marker.read_text(encoding="utf-8").strip() != str(SCHEMA_VERSION):
                raise StoreError("state root has a different schema version")
        else:
            marker.write_text(str(SCHEMA_VERSION) + "\n", encoding="utf-8")
        # Every ledger exists (possibly empty) so the manifest always
        # hashes the full durable artifact set; empty ledgers keep
        # zero rows.
        for name in LEDGERS:
            path = self.root / "ledgers" / f"{name}.jsonl"
            if not path.exists():
                path.touch(mode=0o600)
        self.tasks = Ledger(self.root / "ledgers" / "tasks.jsonl", "task_id")
        self.answers = Ledger(self.root / "ledgers" / "answers.jsonl", "answer_id")
        self.targets = Ledger(self.root / "ledgers" / "targets.jsonl", "item_id")
        self.decisions = Ledger(self.root / "ledgers" / "decisions.jsonl", "item_id")
        self.exclusions = Ledger(
            self.root / "ledgers" / "exclusions.jsonl", "group_id"
        )
        self._jobs_path = self.root / "state" / "jobs.jsonl"
        self._jobs: dict[str, dict] = {
            row["job_id"]: row for row in _load_jsonl(self._jobs_path)
        }
        if not self._jobs_path.exists():
            self._jobs_path.touch(mode=0o600)
        self._lock = threading.Lock()
        # Parallel backend workers write the manifest concurrently;
        # a torn manifest must never be observed.
        self._manifest_lock = threading.Lock()

    def job_get(self, job_id: str) -> dict | None:
        with self._lock:
            return self._jobs.get(job_id)

    def job_set(self, job_id: str, row: dict) -> None:
        """Upsert one resumable job state row (keyed by job id, so a
        resumed run overwrites its own stale row but never another
        job's)."""
        row = {"job_id": job_id, **row}
        with self._lock:
            self._jobs[job_id] = row
            # Atomic replacement: a crash mid-write must never leave
            # a torn job-state file.
            tmp = self._jobs_path.with_suffix(".jsonl.tmp")
            with tmp.open("w", encoding="utf-8") as handle:
                for other in self._jobs.values():
                    handle.write(
                        json.dumps(other, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
                        + "\n"
                    )
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp, self._jobs_path)

    def checksums(self) -> dict[str, str]:
        """SHA-256 of every durable ledger byte sequence."""
        out: dict[str, str] = {}
        for name in LEDGERS:
            path = self.root / "ledgers" / f"{name}.jsonl"
            out[f"ledgers/{name}.jsonl"] = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
        out["state/jobs.jsonl"] = hashlib.sha256(
            self._jobs_path.read_bytes()
        ).hexdigest()
        return out

    def write_manifest(self) -> dict:
        """Refresh ``manifest.json`` (row counts + checksums).

        Serialized under the store lock: concurrent backend workers
        must never interleave a torn manifest, and the row counts and
        checksums always describe one consistent snapshot."""
        with self._manifest_lock:
            with self._lock:
                manifest = {
                    "schema": SCHEMA_VERSION,
                    "rows": {name: len(getattr(self, name)) for name in LEDGERS},
                    "jobs": len(self._jobs),
                    "checksums": self.checksums(),
                }
            (self.root / "manifest.json").write_text(
                json.dumps(manifest, indent=1, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
        return manifest


def exchange_dir(store: LedgerStore, split: str, attempt_id: str) -> Path:
    """The private full-exchange directory of one attempt (created
    0700): original request bytes, raw or partial response, extracted
    result, and attempt metadata - credentials are never written."""
    dest = store.root / "exchanges" / split / attempt_id
    dest.mkdir(mode=0o700, parents=True, exist_ok=True)
    return dest

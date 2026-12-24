"""Opt-in live answer generation (order 057-a, primary).

Sends each parent task's prompt UNCHANGED to the authorized Qwen
backends through the shared local-gateway capture
(:func:`gams_dataset.teacher.gateway_request_capture`, Responses
API, ``store`` false, ``stream`` false for the buffered generator
mode, exact request bytes persisted at dispatch and the raw response
bytes as received).  The explicit ``GAMS_DATASET_LIVE=1`` opt-in is
required for any live traffic (the offline path never reaches the
network).

Concurrency contract (order 057-a): ONE outstanding request per
Qwen backend - the two backends may run alongside each other, and a
backend's next request starts only after its current one completes.
There is no automatic switch to repaired models.

Resumability: generation work is keyed by (task, backend).  Every
attempt number carries its own exclusive job row and exchange
directory; a completed job (or an archived completed answer body)
is never re-requested, a started/failed attempt advances to the
next exclusive attempt number, and the bounded attempt count ends
in exhaustion.  The completed answer row and its exchange lineage
are durable BEFORE the job is marked done, so a crash between them
recovers the archived body instead of re-requesting.  Credentials
are never written.
"""

from __future__ import annotations

import json
import os
import threading
import time
import tomllib
from pathlib import Path
from typing import Any

from gams_dataset import stable_id, utf8_sha256
from gams_dataset.capture import answer_row
from gams_dataset.store import LedgerStore, exchange_dir
from gams_dataset.teacher import gateway_request_capture

MAX_GENERATION_ATTEMPTS = 2
DEFAULT_READ_TIMEOUT = 140.0
DECODING_PROFILE = "reasoning:low"


class GenerationError(Exception):
    """Invalid provider configuration (content-free)."""


def load_provider(config_path: str | Path | None = None) -> dict[str, str]:
    """The approved local-gateway endpoint (base_url + bearer token).

    The token stays in memory; it is never written to ledgers,
    exchanges or logs."""
    path = Path(
        config_path
        or os.environ.get(
            "GAMS_DATASET_PROVIDER_CONFIG",
            str(Path.home() / ".codex" / "early-beta.config.toml"),
        )
    )
    try:
        provider = tomllib.loads(path.read_text())["model_providers"]["early_beta"]
    except (OSError, ValueError, KeyError) as exc:
        raise GenerationError(f"provider: {type(exc).__name__}") from exc
    if not provider.get("base_url") or not provider.get("experimental_bearer_token"):
        raise GenerationError("provider: incomplete endpoint")
    return {
        "base_url": str(provider["base_url"]),
        "token": str(provider["experimental_bearer_token"]),
    }


def require_live_opt_in() -> None:
    if os.environ.get("GAMS_DATASET_LIVE", "").strip() != "1":
        raise PermissionError(
            "live generation requires the explicit GAMS_DATASET_LIVE=1 opt-in"
        )


def _parse_response_metadata(raw_path: Path) -> dict[str, Any]:
    """Content-free metadata from the exact raw response bytes
    (model revision, status, API-returned usage, reasoning digest)."""
    meta: dict[str, Any] = {}
    if not raw_path.exists():
        return meta
    try:
        parsed = json.loads(raw_path.read_bytes())
    except (ValueError, UnicodeDecodeError):
        return meta
    if not isinstance(parsed, dict):
        return meta
    if isinstance(parsed.get("model"), str):
        meta["model"] = parsed["model"]
    if isinstance(parsed.get("status"), str):
        meta["status"] = parsed["status"]
    if isinstance(parsed.get("usage"), dict):
        meta["usage"] = parsed["usage"]
    reasoning_parts: list[str] = []
    for item in parsed.get("output", []) or []:
        if isinstance(item, dict) and item.get("type") == "reasoning":
            for entry in item.get("summary", []) or []:
                if isinstance(entry, dict) and isinstance(entry.get("text"), str):
                    reasoning_parts.append(entry["text"])
            for part in item.get("content", []) or []:
                if isinstance(part, dict) and isinstance(part.get("text"), str):
                    reasoning_parts.append(part["text"])
    if reasoning_parts:
        meta["reasoning_sha256"] = utf8_sha256("".join(reasoning_parts))
    return meta


def _job_id(task_id: str, backend: str, attempt_number: int) -> str:
    return stable_id("job", "generate", task_id, backend, attempt_number)


def _attempt_id(task_id: str, backend: str, attempt_number: int) -> str:
    """The exchange directory name of one attempt - the SAME stable
    identity the answer row records as ``attempt_id`` (the lineage
    resolves to the actual archive directory)."""
    return stable_id("attempt", task_id, backend, attempt_number)


def _attempt_jobs(store: LedgerStore, task_id: str, backend: str) -> dict[int, dict]:
    """Every existing job row of one (task, backend), keyed by its
    exclusive attempt number."""
    jobs: dict[int, dict] = {}
    for attempt_number in range(1, MAX_GENERATION_ATTEMPTS + 1):
        job = store.job_get(_job_id(task_id, backend, attempt_number))
        if job is not None:
            jobs[attempt_number] = job
    return jobs


def _exchange_for(
    store: LedgerStore, task: dict[str, Any], backend: str, attempt_number: int
) -> Path:
    return exchange_dir(
        store,
        task["split"],
        _attempt_id(task["task_id"], backend, attempt_number),
    )


def _recover_archived_completed(
    store: LedgerStore, task: dict[str, Any], backend: str
) -> dict[str, Any] | None:
    """Recover a completed answer body whose job row was lost to a
    crash (the durable order is: exchange + answer row, then done).
    Returns the completed answer row when one was recovered."""
    for attempt_number in range(1, MAX_GENERATION_ATTEMPTS + 1):
        job_id = _job_id(task["task_id"], backend, attempt_number)
        job = store.job_get(job_id)
        if job is not None and job.get("status") == "done":
            return None
        exchange = _exchange_for(store, task, backend, attempt_number)
        answer_path = exchange / "answer.txt"
        if not answer_path.exists():
            continue
        original = answer_path.read_text(encoding="utf-8")
        meta = _parse_response_metadata(exchange / "response.raw")
        row = answer_row(
            task,
            backend,
            meta.get("model", "unreported"),
            DECODING_PROFILE,
            original,
            attempt_number,
        )
        if store.answers.get(row["answer_id"]) is None:
            store.answers.add(row)
        store.job_set(job_id, {
            "status": "done",
            "answer_id": row["answer_id"],
            "split": task["split"],
            "recovered": True,
        })
        return row
    return None


def generate_one(
    store: LedgerStore,
    task: dict[str, Any],
    backend: str,
    provider: dict[str, str],
    read_timeout: float = DEFAULT_READ_TIMEOUT,
) -> dict[str, Any]:
    """One bounded generation unit for one task on one backend.

    Resume: a completed job (or a recovered archived body) skips the
    pair; otherwise the NEXT exclusive attempt number opens a fresh
    job row and exchange directory (earlier failed attempts keep
    their archives and are never overwritten).  The completed answer
    row is durable before the job is marked done.  Returns a
    content-free outcome record."""
    # An answer already ledgered for this (task, backend) - including
    # rows imported from an operator exchange archive that carries no
    # job rows - is NEVER re-requested.
    for row in store.answers:
        if row["task_id"] == task["task_id"] and row["backend"] == backend:
            return {"status": "skipped", "answer_id": row["answer_id"]}
    if _recover_archived_completed(store, task, backend) is not None:
        store.write_manifest()
        return {"status": "skipped", "recovered": True}
    jobs = _attempt_jobs(store, task["task_id"], backend)
    for job in jobs.values():
        if job.get("status") == "done":
            return {"status": "skipped", "answer_id": job.get("answer_id")}
    if len(jobs) >= MAX_GENERATION_ATTEMPTS:
        return {"status": "exhausted"}
    attempt_number = max(jobs) + 1 if jobs else 1
    job_id = _job_id(task["task_id"], backend, attempt_number)
    # The dispatched reservation is durable BEFORE the HTTP dispatch:
    # a crash mid-request consumes the attempt (its archive stays
    # exclusive) and the next run opens a fresh attempt number.
    store.job_set(job_id, {
        "status": "started",
        "attempt_number": attempt_number,
        "split": task["split"],
    })
    store.write_manifest()
    started = time.monotonic()
    exchange = _exchange_for(store, task, backend, attempt_number)
    request_path = exchange / "request.json"
    raw_path = exchange / "response.raw"
    (exchange / "task.json").write_text(
        json.dumps(
            {
                k: task[k]
                for k in ("group_id", "task_id", "split", "domain", "provenance", "prompt")
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    attempt_meta = {
        "stream": False,
        "read_timeout": read_timeout,
        "request_path": str(request_path),
        "raw_path": str(raw_path),
        "job_id": job_id,
        "task_id": task["task_id"],
        "split": task["split"],
        "model": backend,
        "attempt_number": attempt_number,
    }
    try:
        captured = gateway_request_capture(
            [{"role": "user", "content": task["prompt"]}],
            backend,
            "low",
            attempt_meta,
        )
    except PermissionError:
        # The live opt-in is missing mid-run: a fixed content-free
        # refusal, no job row, no partial archive.
        raise
    except (OSError, KeyError, ValueError) as exc:
        # Unusable provider configuration (the capture itself returns
        # every transport outcome; a config failure is the only
        # provider-side raise): one fixed content-free boundary.
        raise GenerationError(f"provider: {type(exc).__name__}") from exc

    answer = captured.extracted
    meta = _parse_response_metadata(raw_path)
    outcome: dict[str, Any] = {
        "job_id": job_id,
        "task_id": task["task_id"],
        "backend": backend,
        "attempt_number": attempt_number,
        "http_status": captured.http_status,
        "response_status": captured.response_status,
        "error": captured.error,
        "elapsed_seconds": round(time.monotonic() - started, 2),
    }
    if answer and captured.response_status == "completed":
        (exchange / "answer.txt").write_text(answer, encoding="utf-8")
        (exchange / "attempt.json").write_text(
            json.dumps({**outcome, "answer_codepoints": len(answer)}, ensure_ascii=False)
            + "\n",
            encoding="utf-8",
        )
        # Durable BEFORE the job is marked done: the answer row
        # (exact original + stable ID) plus the exchange lineage.
        row = answer_row(
            task,
            backend,
            meta.get("model", "unreported"),
            DECODING_PROFILE,
            answer,
            attempt_number,
        )
        if store.answers.get(row["answer_id"]) is None:
            store.answers.add(row)
        store.job_set(job_id, {
            "status": "done",
            "answer_id": row["answer_id"],
            "split": task["split"],
        })
        store.write_manifest()
        return {
            "status": "done",
            "answer_id": row["answer_id"],
            "exchange": _attempt_id(task["task_id"], backend, attempt_number),
        }
    (exchange / "attempt.json").write_text(
        json.dumps(outcome, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    store.job_set(job_id, {"status": "failed", "error": captured.error or "incomplete"})
    store.write_manifest()
    if attempt_number >= MAX_GENERATION_ATTEMPTS:
        return {
            "status": "exhausted",
            "exchange": _attempt_id(task["task_id"], backend, attempt_number),
        }
    return {
        "status": "failed",
        "exchange": _attempt_id(task["task_id"], backend, attempt_number),
    }


def run_generation(
    store: LedgerStore,
    backends: tuple[str, ...],
    limit: int | None = None,
    read_timeout: float = DEFAULT_READ_TIMEOUT,
    splits: tuple[str, ...] = ("train", "validation"),
) -> dict[str, Any]:
    """Collect the bounded live batch: every ledgered task once per
    backend, one outstanding request per backend (the backends run
    in parallel threads, each strictly sequential).  Idempotent and
    resumable by (task, backend) job identity; answer rows are
    persisted inside each unit.  ``splits`` bounds which ledgered
    tasks generate - the sealed split stays under separate control
    (its raw exchanges and derived results keep their own access
    restrictions).  Returns content-free counts."""
    require_live_opt_in()
    provider = load_provider()
    tasks = [row for row in store.tasks if row["split"] in splits]
    if limit is not None:
        tasks = tasks[: max(0, limit)]
    counts: dict[str, int] = {}
    lock = threading.Lock()

    def tally(key: str) -> None:
        with lock:
            counts[key] = counts.get(key, 0) + 1

    def backend_worker(backend: str) -> None:
        for task in tasks:
            try:
                result = generate_one(store, task, backend, provider, read_timeout)
            except PermissionError:
                raise
            except GenerationError:
                tally("failed")
                continue
            tally(result["status"])

    threads = [
        threading.Thread(target=backend_worker, args=(b,), name=f"gams-gen-{b}")
        for b in backends
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    store.write_manifest()
    return {"backends": list(backends), "counts": counts}

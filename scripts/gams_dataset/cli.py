"""Command-line entry point for the offline GaMS dataset collector
(order 057-a, primary).  Stdlib only; every durable path is private
and caller-supplied; operational output stays content-free (counts,
stable IDs and digests only - never prompts, answers, payloads,
credentials or private host paths in logs).

Subcommands
-----------
intake            ingest the operator task JSONL files (idempotent)
import-exchanges  ledger completed answers from an existing
                  first-exchanges archive (offline)
capture           run the pinned offline engine over completed
                  answers and write the target rows
generate          opt-in live generation (GAMS_DATASET_LIVE=1)
status            content-free counts and durable manifest
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


def _store(root: str):
    from gams_dataset.store import LedgerStore

    return LedgerStore(Path(root))


def cmd_intake(args: argparse.Namespace) -> int:
    from gams_dataset.intake import intake_tasks

    store = _store(args.root)
    result = intake_tasks(
        store,
        [Path(p) for p in args.tasks],
        exclusions=[Path(p) for p in args.exclusions],
        manifest=Path(args.manifest) if args.manifest else None,
    )
    print(json.dumps(result["counts"], sort_keys=True))
    return 0


def cmd_import_exchanges(args: argparse.Namespace) -> int:
    """Import a completed first-exchanges archive (one directory per
    attempt: task.json, request.json, response.raw, answer.txt,
    attempt.json) into the answer ledger plus the state-root exchange
    archive.  Idempotent by stable answer identity."""
    from gams_dataset.capture import answer_row

    store = _store(args.root)
    root = Path(args.dir)
    counts = {"exchanges": 0, "answers_added": 0, "answers_existing": 0, "skipped": 0}
    for exchange in sorted(root.iterdir()):
        if not exchange.is_dir():
            continue
        task_path = exchange / "task.json"
        answer_path = exchange / "answer.txt"
        if not task_path.exists() or not answer_path.exists():
            counts["skipped"] += 1
            continue
        task = json.loads(task_path.read_text(encoding="utf-8"))
        original = answer_path.read_text(encoding="utf-8")
        attempt = {}
        if (exchange / "attempt.json").exists():
            attempt = json.loads((exchange / "attempt.json").read_text(encoding="utf-8"))
        backend = attempt.get("model") or task.get("backend") or exchange.name.rsplit("-", 1)[0]
        # The exact archived directory name carries the attempt uuid;
        # the ledger attempt number is the archive ordinal for this
        # (task, backend), counted from the ledger itself (stable).
        existing = [
            row
            for row in store.answers
            if row["task_id"] == task["task_id"] and row["backend"] == backend
        ]
        attempt_number = len(existing) + 1
        row = answer_row(
            task,
            str(backend),
            str(attempt.get("model_revision", "unreported")),
            "reasoning:low",
            original,
            attempt_number,
        )
        if store.answers.get(row["answer_id"]) is not None:
            counts["answers_existing"] += 1
            continue
        # Preserve the exact archived bytes in the state-root archive.
        from gams_dataset.store import exchange_dir

        dest = exchange_dir(store, task["split"], row["attempt_id"])
        for name in ("task.json", "request.json", "response.raw", "answer.txt", "attempt.json"):
            source = exchange / name
            if source.exists():
                (dest / name).write_bytes(source.read_bytes())
        store.answers.add(row)
        counts["answers_added"] += 1
        counts["exchanges"] += 1
    store.write_manifest()
    print(json.dumps(counts, sort_keys=True))
    return 0


def cmd_capture(args: argparse.Namespace) -> int:
    from gams_dataset.capture import (
        CaptureSession,
        build_capture_engine,
        capture_answer,
        write_answer_rows,
    )

    store = _store(args.root)
    engine = build_capture_engine(Path(args.profile), Path(args.index), pandoc=None)
    items: list[tuple[dict, dict, dict]] = []
    for row in store.answers:
        if args.answer_id and row["answer_id"] != args.answer_id:
            continue
        if store.targets.has_field_value("answer_id", row["answer_id"]):
            # A captured answer keeps its rows (idempotent skip)
            continue
        task = store.tasks.get(row["task_id"])
        if task is None:
            continue
        with CaptureSession(engine) as session:
            report = capture_answer(engine, session, row["original"])
        items.append((task, row, report))
    counts = write_answer_rows(store, {}, items)
    print(json.dumps(counts, sort_keys=True))
    return 0


def cmd_generate(args: argparse.Namespace) -> int:
    from gams_dataset.runner import run_generation

    store = _store(args.root)
    result = run_generation(
        store,
        tuple(args.backends.split(",")),
        limit=args.limit,
    )
    print(json.dumps(result, sort_keys=True))
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    store = _store(args.root)
    manifest = store.write_manifest()
    print(json.dumps(manifest, sort_keys=True))
    return 0


def main(argv: list[str] | None = None) -> int:
    # Owner-only creation regardless of the inherited umask: the
    # durable ledgers, archives and state must never be group/world
    # readable (an earlier standard CLI ramp inherited umask 002 and
    # left 0664 files behind the owner-only 0700 roots).
    os.umask(0o077)
    parser = argparse.ArgumentParser(prog="gams_dataset")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("intake")
    p.add_argument("--root", required=True)
    p.add_argument("--tasks", required=True, nargs="+")
    p.add_argument("--exclusions", nargs="*", default=[])
    p.add_argument("--manifest", default=None)
    p.set_defaults(func=cmd_intake)

    p = sub.add_parser("import-exchanges")
    p.add_argument("--root", required=True)
    p.add_argument("--dir", required=True)
    p.set_defaults(func=cmd_import_exchanges)

    p = sub.add_parser("capture")
    p.add_argument("--root", required=True)
    p.add_argument("--profile", required=True)
    p.add_argument("--index", required=True)
    p.add_argument("--answer-id", default=None)
    p.set_defaults(func=cmd_capture)

    p = sub.add_parser("generate")
    p.add_argument("--root", required=True)
    p.add_argument("--backends", required=True)
    p.add_argument("--limit", type=int, default=None)
    p.set_defaults(func=cmd_generate)

    p = sub.add_parser("status")
    p.add_argument("--root", required=True)
    p.set_defaults(func=cmd_status)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

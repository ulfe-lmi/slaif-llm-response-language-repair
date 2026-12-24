"""Authorized task intake (order 057-a, primary).

Reads the operator-supplied private task JSONL files (original tasks,
translation tasks, rights-cleared statutory tasks) and writes the
parent task ledger.  Every intake row carries the ordered fields:
group_id, task_id, split, domain, authorized provenance, prompt.
Provenance is either a nonblank string or a nonempty structured
object (the rights-cleared statutory rows carry the COLESLAW
source record).  The recorded split MUST equal the deterministic
``group_split(group_id)``; a mismatch is an intake error (fail
closed).

Exclusions
----------
Operator manifests name groups that must never enter certain
splits; absent files are empty, and an existing excluded group is
never reassigned (the split is hash-derived and recorded once):

* ``previous-test-document-ids.txt`` (one canonical id per line) -
  prior evaluation groups: blocked from training AND sealed.
* ``previous-train-document-ids.txt`` - prior training groups:
  blocked from the sealed holdout only.
* ``previous-validation-document-ids.txt`` - prior validation
  groups: blocked from the sealed holdout only.
* ``exclude-from-new-training.tsv`` (prior split, tab, canonical
  id): a prior ``train`` row blocks sealed only; any prior
  validation/test row blocks training and sealed.

Each excluded group is recorded once in the exclusions ledger with
its blocked splits and reason; a task whose split is blocked for
its group is rejected at intake.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from gams_dataset import SCHEMA_VERSION, SPLITS, group_split
from gams_dataset.store import LedgerStore, StoreError

REQUIRED_FIELDS = (
    "group_id",
    "task_id",
    "split",
    "domain",
    "provenance",
    "prompt",
)

# prior split label -> blocked splits (canonical id files carry the
# prior split in their file name)
PRIOR_FILE_BLOCKED = {
    "previous-test-document-ids.txt": ("train", "sealed"),
    "previous-train-document-ids.txt": ("sealed",),
    "previous-validation-document-ids.txt": ("sealed",),
}
PRIOR_SPLIT_BLOCKED = {
    "train": ("sealed",),
    "validation": ("train", "sealed"),
    "test": ("train", "sealed"),
}


class IntakeError(StoreError):
    """Malformed intake, artifact mismatch, or a split/provenance
    mismatch."""


def _check_provenance(value: object, where: str) -> None:
    if type(value) is str:
        if not value.strip():
            raise IntakeError(f"{where}: provenance string must be nonblank")
        return
    if type(value) is dict and value:
        for key, item in value.items():
            if type(key) is not str or not key:
                raise IntakeError(f"{where}: provenance keys must be nonblank")
            if not isinstance(item, (str, int, float, bool)):
                raise IntakeError(f"{where}: provenance values must be scalar")
        return
    raise IntakeError(f"{where}: provenance must be a nonblank string or object")


def _check_row(row: dict, where: str) -> None:
    for field in REQUIRED_FIELDS:
        if field not in row:
            raise IntakeError(f"{where}: missing field {field}")
    for field in ("group_id", "task_id", "split", "domain", "prompt"):
        if type(row[field]) is not str or not row[field]:
            raise IntakeError(f"{where}: field {field} must be a nonblank string")
    _check_provenance(row["provenance"], where)
    if row["split"] not in SPLITS:
        raise IntakeError(f"{where}: unknown split {row['split']!r}")
    expected = group_split(row["group_id"])
    if row["split"] != expected:
        raise IntakeError(
            f"{where}: recorded split {row['split']!r} != hash split "
            f"{expected!r} for group {row['group_id']!r}"
        )


def _exclusion_reasons(path: Path) -> tuple[str, tuple]:
    """The (reason, blocked splits) of one prior-id manifest row."""
    name = path.name
    if name in PRIOR_FILE_BLOCKED:
        return f"prior {name.removesuffix('-document-ids.txt')} document", PRIOR_FILE_BLOCKED[name]
    raise IntakeError(f"unrecognized exclusion file {name}")


def load_exclusions(store: LedgerStore, paths: list[Path]) -> dict[str, tuple]:
    """Record operator exclusion manifests (absent paths are empty).

    Returns {group_id: (reason, blocked_splits)}; already-recorded
    groups keep their first reason and their blocked splits are the
    union, so manifests can be replayed safely."""
    blocked: dict[str, set] = {}
    reasons: dict[str, str] = {}
    for row in store.exclusions:
        blocked.setdefault(row["group_id"], set()).update(
            row.get("blocked_splits", ())
        )
        reasons[row["group_id"]] = row["reason"]
    for path in paths:
        path = Path(path)
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            if path.name == "exclude-from-new-training.tsv":
                columns = line.split("\t")
                if len(columns) != 2 or not all(c.strip() for c in columns):
                    raise IntakeError(
                        f"{path.name}: expected 'prior-split<TAB>canonical-id'"
                    )
                prior, group_id = columns[0].strip(), columns[1].strip()
                if prior not in PRIOR_SPLIT_BLOCKED:
                    raise IntakeError(f"{path.name}: unknown prior split {prior!r}")
                reason = f"prior {prior} document (exclusion manifest)"
                targets = PRIOR_SPLIT_BLOCKED[prior]
            else:
                group_id = line.strip()
                reason, targets = _exclusion_reasons(path)
            if not group_id:
                raise IntakeError(f"{path.name}: empty canonical id")
            blocked.setdefault(group_id, set()).update(targets)
            reasons.setdefault(group_id, reason)
    for group_id in sorted(blocked):
        row = {
            "schema": SCHEMA_VERSION,
            "group_id": group_id,
            "reason": reasons[group_id],
            "blocked_splits": sorted(blocked[group_id]),
        }
        if store.exclusions.get(group_id) is None:
            store.exclusions.add(row)
        else:
            stored = store.exclusions.get(group_id)
            if set(stored.get("blocked_splits", ())) != set(row["blocked_splits"]):
                raise IntakeError(
                    f"exclusion conflict for group {group_id!r}: an existing "
                    "excluded group is never reassigned"
                )
    return {g: (reasons[g], tuple(sorted(blocked[g]))) for g in blocked}


def verify_artifacts(manifest_path: Path) -> dict[str, str]:
    """Hash every artifact named in the operator's sha256 manifest
    (``<sha256>  <name>`` lines) and compare; return the digests.
    A mismatch or missing artifact is an IntakeError."""
    expected: dict[str, str] = {}
    for line in Path(manifest_path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, name = line.split("  ", 1)
        expected[name.strip()] = digest.strip()
    out: dict[str, str] = {}
    for name, digest in expected.items():
        path = Path(manifest_path).parent / name
        if not path.exists():
            raise IntakeError(f"artifact missing: {name}")
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != digest:
            raise IntakeError(f"artifact hash mismatch: {name}")
        out[name] = actual
    return out


def intake_tasks(
    store: LedgerStore,
    paths: list[Path],
    exclusions: list[Path] = (),
    manifest: Path | None = None,
) -> dict:
    """Ingest one or more task JSONL files; return content-free counts.

    ``exclusions`` are operator manifests (absent paths are empty);
    ``manifest`` is the operator sha256 file over the intake
    artifacts (hashed and compared before any row is written).
    Idempotent: already-ledgered task ids are skipped, not rewritten.
    """
    artifacts = verify_artifacts(manifest) if manifest else {}
    excluded = load_exclusions(store, [Path(p) for p in exclusions])
    counts = {"seen": 0, "added": 0, "already_ledgered": 0, "excluded": 0}
    for path in paths:
        for number, line in enumerate(
            Path(path).read_text(encoding="utf-8").splitlines(), 1
        ):
            if not line.strip():
                continue
            counts["seen"] += 1
            row = json.loads(line)
            where = f"{path.name} line {number}"
            _check_row(row, where)
            blocked = excluded.get(row["group_id"])
            if blocked is not None and row["split"] in blocked[1]:
                counts["excluded"] += 1
                continue
            if store.tasks.get(row["task_id"]) is not None:
                counts["already_ledgered"] += 1
                continue
            store.tasks.add(
                {
                    "schema": SCHEMA_VERSION,
                    "group_id": row["group_id"],
                    "task_id": row["task_id"],
                    "split": row["split"],
                    "domain": row["domain"],
                    "provenance": row["provenance"],
                    "prompt": row["prompt"],
                }
            )
            counts["added"] += 1
    store.write_manifest()
    return {"counts": counts, "artifacts": sorted(artifacts)}

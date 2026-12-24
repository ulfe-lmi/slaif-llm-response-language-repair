"""Trainer-ready export (order 057-a, secondary).

Joins the shared ledgers BY ID ONLY (tasks / answers / targets /
decisions / excluded groups), keeps the order 057-a positive rows
(KEEP without exclusion and without an unresolved recheck; REPLACE
verified by the blind second judgment), and writes the first-release
layout agreed with the training operator:

* ``train.jsonl`` / ``validation.jsonl`` - one ``messages`` array per
  line, user and assistant contents both serialized JSON strings, NO
  chat template (the loader applies it);
* row-aligned ``metadata/<split>.jsonl`` sidecars (fixed field order);
* ``manifest.json`` with ``splits[split].sha256`` (and the
  row-aligned sidecar hashes) - the loader verifies the file by this
  digest;
* ``manifests/split-groups.jsonl``, ``manifests/exclusions.jsonl``,
  ``manifests/checksums.sha256``, ``statistics.json``,
  ``DATASET_CARD.md``, private ``private/lineage.jsonl``.

Split policy (fail closed): the deterministic group split
(``group_split``) is the ONLY routing truth.  Before routing, every
row is checked for exact task<->answer identity agreement (group_id,
split), the authoritative task split against the deterministic split,
and target span/payload equality against the exact original answer
text; inconsistent or duplicate-identity rows are refused and
recorded.  The intake exclusions ledger is honored per split through
its ``blocked_splits`` (a group blocked only from sealed remains
eligible in train, and never the reverse).  Sealed rows, their group
identities, their exclusions and their detailed statistics go to a
SEPARATE restricted sibling directory (``<output name>-sealed``,
0700) with their own manifests and statistics; the trainer release
carries only a content-free sealed commitment (row count) and can
never reveal a sealed group ID, label stratum or identity.  Every
written line is re-read and re-checked (and every checksum verified)
before the export is declared complete; partial output is removed on
failure.

Training balance (plan: KEEP/REPLACE approximately 1:1 in TRAINING
ONLY): all positive REPLACE rows are kept; positive KEEP rows are
subsampled deterministically to match their count (ranking by a
stable hash of the row ID); validation keeps the natural mix.  No row
content ever reaches operational logs; outputs are 0600 under 0700
directories and a re-run over the same ledgers is byte-identical.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any

from gams_dataset import (
    SCHEMA_VERSION,
    SPLITS,
    group_bucket,
    group_split,
    stable_id,
    task_identity,
)

EXPORT_REVISION = "gams-trainer-export-1"
ROW_FORMAT = "messages-only"
TEACHER_MODEL = "mistral-5-nano"
VERIFIED_VERDICTS = ("verified", "verified-adjudicated")
# A sampled KEEP recheck that cannot confirm the KEEP is NOT a
# positive (the deterministic recheck exists to catch missed errors).
UNRESOLVED_KEEP_RECHECK = "recheck-uncertain"
TRAINER_SPLITS = ("train", "validation")

# Operator-confirmed generator run profiles for the exact gateway
# aliases used by this collection (anything else stays
# "unreported" - the export never guesses a profile).
KNOWN_GENERATOR_PROFILES = {
    "qwen3.8-27b": "fp8",
    "qwen3.8-27b-rtx3090": "q4",
}

# Sidecar field order fixed by the training operator meeting.
SIDECAR_FIELDS = (
    "row_id",
    "source_group_id",
    "canonical_document_id",
    "response_id",
    "parent_row_id",
    "generator_model",
    "generator_quantization",
    "generator_settings",
    "target_start",
    "target_end",
    "target_type",
    "error_category",
    "decision",
    "candidate_stratum",
    "candidate_origin",
    "acceptable_replacements",
    "label_model",
    "verification_model",
    "verification_status",
    "augmentation_type",
    "split",
    "group_step",
    "local_view",
)


class ExportError(Exception):
    """Fail-closed export refusal (inconsistent ledgers or unsafe
    output paths)."""


# ----------------------------------------------------------------------
# ledger loading (IDs only)
#
def _iter_jsonl(path: Path):
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if type(row) is dict:
                yield row


def _load_by_key(path: Path, key: str) -> tuple[dict[str, dict], set[str]]:
    """Rows keyed by ``key`` (last wins) plus the set of keys seen
    more than once - duplicate identity rows are refused by the
    caller (the ledgers themselves reject duplicate keys on write)."""
    rows: dict[str, dict] = {}
    counts: dict[str, int] = {}
    for row in _iter_jsonl(path):
        value = row.get(key)
        if type(value) is str and value:
            rows[value] = row
            counts[value] = counts.get(value, 0) + 1
    duplicates = {k for k, n in counts.items() if n > 1}
    return rows, duplicates


def _normalize_decision(row: dict) -> dict | None:
    """Teacher-state row or plain decision dict -> decision dict."""
    decision = row.get("decision") if row.get("record") == "teacher-state" else row
    if type(decision) is not dict or type(decision.get("item_id")) is not str:
        return None
    if type(decision.get("verdict")) is not str:
        return None
    return decision


def _load_decisions(path: Path) -> dict[str, dict]:
    """Decision rows keyed by item_id; resume re-drives append the
    same item, so the LAST row is the authoritative decision."""
    decisions: dict[str, dict] = {}
    for row in _iter_jsonl(path):
        decision = _normalize_decision(row)
        if decision is not None:
            decisions[decision["item_id"]] = decision
    return decisions


def _load_excluded_groups(path: Path) -> dict[str, dict]:
    groups: dict[str, dict] = {}
    for row in _iter_jsonl(path):
        value = row.get("group_id")
        if type(value) is str and value:
            groups[value] = row
    return groups


def _blocked_in(exclusion_row: dict | None, split: str) -> bool:
    """Intake honors ``blocked_splits`` per split; a row without the
    field (or with an invalid one) blocks every split (fail closed)."""
    if exclusion_row is None:
        return False
    blocked = exclusion_row.get("blocked_splits")
    if type(blocked) is not list or not blocked:
        return True
    return split in blocked


# ----------------------------------------------------------------------
# row construction
#
def _quantization(backend: str) -> str:
    return KNOWN_GENERATOR_PROFILES.get(backend, "unreported")
    return "unreported"


def _payload_object(payload: str) -> dict[str, Any]:
    value = json.loads(payload)
    if not (
        type(value) is dict
        and set(value) == {"pred", "izraz", "za", "moznosti"}
        and type(value["pred"]) is str
        and type(value["izraz"]) is str
        and type(value["za"]) is str
        and type(value["moznosti"]) is list
    ):
        raise ExportError("payload is not the exact production shape")
    return value


def _candidate_fields(
    payload_obj: dict[str, Any], verdict: str, replacement: str | None
) -> tuple[str, str, list[str]]:
    """(candidate_stratum, candidate_origin, acceptable_replacements).

    The plan's tracked conditions: empty list, correct answer present,
    correct answer absent, KEEP with suggestions.  Suggestions keep
    their actual order and origin; the verified answer is never
    inserted into the list."""
    suggestions = payload_obj["moznosti"]
    origin = "detector" if suggestions else "none"
    if verdict == "KEEP":
        stratum = "keep-with-suggestions" if suggestions else "keep-no-suggestions"
        acceptable = [payload_obj["izraz"]]
    else:
        stratum = (
            "correction-present"
            if any(type(s) is str and s == replacement for s in suggestions)
            else "correction-absent"
        )
        acceptable = [replacement]
    return stratum, origin, acceptable


def _build_row(
    decision: dict,
    target: dict,
    answer: dict,
    task: dict,
) -> dict:
    """One positive row dict, or raises ExportError carrying the
    exclusion reason when the decision is not a positive training
    example (the caller records it)."""
    item_id = decision["item_id"]
    group_id = task["group_id"]
    task_id = task["task_id"]
    verdict = decision["verdict"]
    replacement = decision.get("replacement")
    exclusion = decision.get("exclusion_reason")

    # Positivity gate (order 057-a): reject malformed, wider,
    # ambiguous and unverifiable examples; identical is KEEP.  A
    # sampled KEEP whose recheck could not confirm the KEEP stays
    # excluded.
    if verdict == "KEEP":
        if exclusion is not None:
            raise ExportError(f"keep-excluded:{exclusion}")
        if decision.get("verifier_verdict") == UNRESOLVED_KEEP_RECHECK:
            raise ExportError("keep-excluded:recheck-uncertain")
        if replacement is not None:
            # An ordinary KEEP teaches null; a non-null replacement
            # on a KEEP row is a malformed ledger entry (fail closed
            # - never canonicalized into the export).
            raise ExportError("keep-excluded:non-null-replacement")
    elif verdict == "REPLACE":
        if (
            exclusion is not None
            or decision.get("verifier_verdict") not in VERIFIED_VERDICTS
            or type(replacement) is not str
            or not replacement
        ):
            raise ExportError(
                f"replace-excluded:{exclusion}"
                if exclusion is not None
                else "replace-unverified"
            )
    else:
        raise ExportError(
            f"excluded:{verdict.lower()}" + (f":{exclusion}" if exclusion else "")
        )

    # Original span / payload equality against the EXACT answer text:
    # the exported user message must be the span the production
    # serializer actually saw.
    original = answer.get("original")
    start = target.get("start")
    end = target.get("end")
    slice_text = target.get("slice")
    if not (
        type(original) is str
        and type(start) is int
        and type(end) is int
        and type(slice_text) is str
        and 0 <= start < end <= len(original)
    ):
        raise ExportError("span-payload-mismatch")
    if original[start:end] != slice_text:
        raise ExportError("span-payload-mismatch")
    payload = target.get("payload")
    if type(payload) is not str:
        raise ExportError("missing-payload")
    try:
        payload_obj = _payload_object(payload)
    except ValueError:
        raise ExportError("invalid-payload") from None
    if payload_obj["izraz"] != slice_text:
        raise ExportError("span-payload-mismatch")

    stratum, origin, acceptable = _candidate_fields(payload_obj, verdict, replacement)
    group_dependency = target.get("group_dependency")
    provenance = task.get("provenance")
    document_id = (
        provenance.get("canonical_document_id")
        if type(provenance) is dict
        and type(provenance.get("canonical_document_id")) is str
        else None
    )
    row_id = stable_id("row", item_id)
    sidecar = {
        "row_id": row_id,
        "source_group_id": group_id,
        "canonical_document_id": document_id,
        "response_id": answer["answer_id"],
        "parent_row_id": task_identity(group_id, task_id),
        "generator_model": answer.get("backend", ""),
        "generator_quantization": _quantization(str(answer.get("backend", ""))),
        "generator_settings": answer.get("decoding_profile", ""),
        "target_start": start,
        "target_end": end,
        "target_type": "single" if len(slice_text.split()) == 1 else "multiword",
        "error_category": target.get("route", ""),
        "decision": verdict,
        "candidate_stratum": stratum,
        "candidate_origin": origin,
        "acceptable_replacements": acceptable,
        "label_model": TEACHER_MODEL,
        "verification_model": TEACHER_MODEL,
        "verification_status": decision.get("verifier_verdict") or "none",
        "augmentation_type": "none",
        "split": group_split(group_id),
        "group_step": group_dependency.get("member")
        if type(group_dependency) is dict
        else None,
        "local_view": target.get("view_revision"),
    }
    if tuple(sidecar) != SIDECAR_FIELDS:
        raise AssertionError("sidecar field order drifted")
    assistant = json.dumps(
        {"replacement": replacement}, ensure_ascii=False, separators=(",", ":")
    )
    messages = {
        "messages": [
            {"role": "user", "content": payload},
            {"role": "assistant", "content": assistant},
        ]
    }
    lineage = {
        "row_id": row_id,
        "item_id": item_id,
        "answer_id": answer["answer_id"],
        "task_id": task_id,
        "group_id": group_id,
        "split": sidecar["split"],
        "label_exchange_id": decision.get("label_exchange_id"),
        "verify_exchange_id": decision.get("verify_exchange_id"),
    }
    return {
        "row_id": row_id,
        "split": sidecar["split"],
        "group_id": group_id,
        "item_id": item_id,
        "verdict": verdict,
        "messages": messages,
        "sidecar": sidecar,
        "lineage": lineage,
    }


# ----------------------------------------------------------------------
# training balance (train ONLY, approximately 1:1)
#
def _balance_training(
    rows: list[dict],
) -> tuple[list[dict], list[dict]]:
    """Keep every positive REPLACE; subsample positive KEEP to match
    deterministically.  Returns (kept, dropped)."""
    keep = [row for row in rows if row["verdict"] == "KEEP"]
    replace = [row for row in rows if row["verdict"] != "KEEP"]
    if not keep or not replace:
        return rows, []
    if len(keep) <= len(replace):
        return rows, []
    wanted = len(replace)
    ranked = sorted(keep, key=lambda row: stable_id("sample", "train", row["row_id"]))
    keep_ids = {row["row_id"] for row in ranked[:wanted]}
    kept = [
        row for row in rows if row["verdict"] != "KEEP" or row["row_id"] in keep_ids
    ]
    dropped = [row for row in keep if row["row_id"] not in keep_ids]
    return kept, dropped


# ----------------------------------------------------------------------
# deterministic writers
#
def _jsonl_bytes(rows: list[dict]) -> bytes:
    return "".join(
        json.dumps(row, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        + "\n"
        for row in rows
    ).encode("utf-8")


def _write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with contextlib.suppress(OSError):
        os.chmod(path.parent, 0o700)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-", suffix="." + path.name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _refuse_unsafe(directory: Path, inputs: list[Path]) -> None:
    if directory.is_symlink():
        raise ExportError("output path is a symlink")
    resolved = directory.resolve()
    for source in inputs:
        source_resolved = Path(source).resolve()
        if resolved == source_resolved:
            raise ExportError("output path equals an input ledger")
        if source_resolved in resolved.parents or resolved in source_resolved.parents:
            raise ExportError("output path overlaps an input ledger")
    if directory.exists() and any(directory.iterdir()):
        raise ExportError("output directory is not empty")


def _dataset_card() -> bytes:
    return b"""# GaMS 12B natural-span dataset - first release

Offline collection (order 057-a): production-shaped GaMS targets from
authorized Qwen answers, labeled and blind-verified by Mistral 5 Nano
at maximum reasoning (the sole linguistic authority).  Rows are the
exact production serializer payloads; the assistant carries only the
verified replacement object (null for KEEP).  No chat template is
embedded; the loader applies it.

## Splits

Deterministic group split (integer SHA-256 of [120037, group_id]
modulo 100): train 0-79, validation 80-89, sealed 90-99.  The sealed
split is released in a separate restricted directory (its group
identities, exclusions and detailed statistics stay there) and is
never part of this trainer release.  Train balances KEEP and REPLACE
to approximately 1:1 by deterministic subsampling of KEEP rows;
validation keeps the natural mix.

## Provenance

Original experimental tasks (no source document) plus rights-cleared
statutory contexts (COLESLAW 1.0, CC BY 4.0, CLARIN.SI 11356/2095).
Document-origin sidecar fields are null for fully original tasks.
Generator model alias, quantization and decoding profile are recorded
per row.  No credentials, raw exchange bytes or prompts appear here;
full model exchanges live in the restricted private archive.
"""


def _manifest_bytes(split_files: dict[str, dict[str, Any]]) -> bytes:
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "export_revision": EXPORT_REVISION,
        "row_format": ROW_FORMAT,
        "splits": split_files,
    }
    return (
        json.dumps(manifest, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        + "\n"
    ).encode("utf-8")


def _checksums_bytes(entries: dict[str, bytes]) -> bytes:
    lines = [f"{_sha256_bytes(entries[name])}  {name}" for name in sorted(entries)]
    return ("\n".join(lines) + "\n").encode("utf-8")


def _split_spec(name: str, data: bytes, sidecar: bytes) -> dict[str, Any]:
    return {
        "file": f"{name}.jsonl",
        "sha256": _sha256_bytes(data),
        "rows": sum(1 for line in data.decode("utf-8").splitlines() if line),
        "metadata_file": f"metadata/{name}.jsonl",
        "metadata_sha256": _sha256_bytes(sidecar),
    }


def _write_split_data(
    directory: Path, name: str, rows: list[dict]
) -> dict[str, Any]:
    """One split's data + sidecar, returning the manifest spec.  The
    manifest/checksums are written by the caller once every split is
    present."""
    rows = sorted(rows, key=lambda row: row["row_id"])
    data = _jsonl_bytes([row["messages"] for row in rows])
    sidecar = _jsonl_bytes([row["sidecar"] for row in rows])
    _write_atomic(directory / f"{name}.jsonl", data)
    _write_atomic(directory / "metadata" / f"{name}.jsonl", sidecar)
    return _split_spec(name, data, sidecar)


def _write_release(
    directory: Path,
    split_rows: dict[str, list[dict]],
    manifest_splits: tuple[str, ...],
    card: bool,
) -> None:
    """Write one complete release directory (data, sidecars, lineage,
    manifest, checksums, optional card) and self-verify it."""
    specs: dict[str, dict[str, Any]] = {}
    all_rows: list[dict] = []
    for name in manifest_splits:
        specs[name] = _write_split_data(directory, name, split_rows[name])
        all_rows.extend(sorted(split_rows[name], key=lambda row: row["row_id"]))
    lineage = _jsonl_bytes([row["lineage"] for row in all_rows])
    _write_atomic(directory / "private" / "lineage.jsonl", lineage)
    manifest = _manifest_bytes(specs)
    _write_atomic(directory / "manifest.json", manifest)
    entries: dict[str, bytes] = {}
    for name in manifest_splits:
        entries[f"{name}.jsonl"] = (directory / f"{name}.jsonl").read_bytes()
        entries[f"metadata/{name}.jsonl"] = (directory / f"metadata/{name}.jsonl").read_bytes()
    entries["manifest.json"] = manifest
    entries["private/lineage.jsonl"] = lineage
    if card:
        card_bytes = _dataset_card()
        _write_atomic(directory / "DATASET_CARD.md", card_bytes)
        entries["DATASET_CARD.md"] = card_bytes
    _write_atomic(directory / "manifests" / "checksums.sha256", _checksums_bytes(entries))
    _verify_release(directory, list(manifest_splits))


# ----------------------------------------------------------------------
# final fail-closed verification
#
def _verify_release(directory: Path, split_names: list[str]) -> None:
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    for name in split_names:
        spec = manifest["splits"][name]
        data = (directory / spec["file"]).read_bytes()
        if _sha256_bytes(data) != spec["sha256"]:
            raise ExportError(f"release self-check failed for {name}")
        sidecar_data = (directory / spec["metadata_file"]).read_bytes()
        if _sha256_bytes(sidecar_data) != spec["metadata_sha256"]:
            raise ExportError(f"sidecar self-check failed for {name}")
        rows = [
            json.loads(line) for line in data.decode("utf-8").splitlines() if line
        ]
        sidecars = [
            json.loads(line)
            for line in sidecar_data.decode("utf-8").splitlines()
            if line
        ]
        if len(rows) != len(sidecars) or len(rows) != spec["rows"]:
            raise ExportError(f"row alignment failed for {name}")
        for row, sidecar in zip(rows, sidecars, strict=True):
            messages = row.get("messages")
            if (
                type(messages) is not list
                or len(messages) != 2
                or messages[0].get("role") != "user"
                or messages[1].get("role") != "assistant"
                or type(messages[0].get("content")) is not str
                or type(messages[1].get("content")) is not str
            ):
                raise ExportError(f"messages shape failed in {name}")
            payload = json.loads(messages[0]["content"])
            if set(payload) != {"pred", "izraz", "za", "moznosti"}:
                raise ExportError(f"payload shape failed in {name}")
            assistant = json.loads(messages[1]["content"])
            if set(assistant) != {"replacement"}:
                raise ExportError(f"assistant shape failed in {name}")
            # Fail-closed split separation: the deterministic group
            # split is the routing truth; sealed may never appear in a
            # trainer-visible file.
            if sidecar["split"] != name:
                raise ExportError(f"sidecar split mismatch in {name}")
            if group_split(sidecar["source_group_id"]) != name:
                raise ExportError(f"foreign or sealed group in {name}")
    _verify_checksums(directory)


def _verify_checksums(directory: Path) -> None:
    checksum_path = directory / "manifests" / "checksums.sha256"
    if not checksum_path.exists():
        return
    for line in checksum_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, _, name = line.partition("  ")
        data = (directory / name).read_bytes()
        if _sha256_bytes(data) != digest.strip():
            raise ExportError(f"checksum verification failed for {name}")


# ----------------------------------------------------------------------
# statistics helpers
#
def _tally(rows: list[dict], field: str) -> dict[str, int]:
    tally: dict[str, int] = {}
    for row in rows:
        key = str(row["sidecar"][field])
        tally[key] = tally.get(key, 0) + 1
    return dict(sorted(tally.items()))


def _tally_values(values: list[str]) -> dict[str, int]:
    tally: dict[str, int] = {}
    for value in values:
        tally[value] = tally.get(value, 0) + 1
    return dict(sorted(tally.items()))


def _split_stats(rows: list[dict]) -> dict[str, Any]:
    return {
        "rows": len(rows),
        "keep": sum(1 for row in rows if row["verdict"] == "KEEP"),
        "replace": sum(1 for row in rows if row["verdict"] != "KEEP"),
        "groups": len({row["group_id"] for row in rows}),
        "by_stratum": _tally(rows, "candidate_stratum"),
        "by_category": _tally(rows, "error_category"),
    }


def _write_json(directory: Path, name: str, value: dict) -> bytes:
    data = (
        json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        + "\n"
    ).encode("utf-8")
    _write_atomic(directory / name, data)
    return data


def _rewrite_release_checksums(directory: Path, split_names: tuple[str, ...]) -> None:
    """Rebuild the release checksum file (the manifest lists every
    covered relative path).  Every known release file present on disk
    is covered."""
    entries: dict[str, bytes] = {}
    for name in split_names:
        entries[f"{name}.jsonl"] = (directory / f"{name}.jsonl").read_bytes()
        entries[f"metadata/{name}.jsonl"] = (
            directory / f"metadata/{name}.jsonl"
        ).read_bytes()
    entries["manifest.json"] = (directory / "manifest.json").read_bytes()
    entries["private/lineage.jsonl"] = (directory / "private/lineage.jsonl").read_bytes()
    for optional in (
        "DATASET_CARD.md",
        "manifests/split-groups.jsonl",
        "manifests/exclusions.jsonl",
        "statistics.json",
    ):
        path = directory / optional
        if path.exists():
            entries[optional] = path.read_bytes()
    _write_atomic(
        directory / "manifests" / "checksums.sha256", _checksums_bytes(entries)
    )


# ----------------------------------------------------------------------
# per-release manifests (split-scoped: sealed identities never leave
# the sealed directory)
#
def _release_manifests(
    directory: Path,
    split_names: tuple[str, ...],
    split_groups: list[dict],
    item_exclusions: list[dict],
    group_exclusions: list[dict],
    statistics: dict,
) -> None:
    allowed = set(split_names)
    split_groups_bytes = _jsonl_bytes(
        [row for row in split_groups if row["split"] in allowed]
    )
    item_exclusions = [row for row in item_exclusions if row["split"] in allowed]
    group_exclusions = [row for row in group_exclusions if row["split"] in allowed]
    exclusions_bytes = _jsonl_bytes(
        sorted(
            group_exclusions + item_exclusions,
            key=lambda row: (row["kind"], row.get("item_id", ""), row["group_id"]),
        )
    )
    _write_atomic(directory / "manifests" / "split-groups.jsonl", split_groups_bytes)
    _write_atomic(directory / "manifests" / "exclusions.jsonl", exclusions_bytes)
    _write_json(directory, "statistics.json", statistics)
    _rewrite_release_checksums(directory, split_names)


# ----------------------------------------------------------------------
# export
#
def export(
    tasks_path: Path,
    answers_path: Path,
    targets_path: Path,
    decisions_path: Path,
    excluded_path: Path,
    output: Path,
) -> dict[str, Any]:
    """Build the first release from the shared ledgers (fail closed).
    Returns content-free counts only."""
    output = Path(output)
    inputs = [tasks_path, answers_path, targets_path, decisions_path, excluded_path]
    for source in inputs:
        if not Path(source).exists():
            raise ExportError(f"missing ledger: {Path(source).name}")
    sealed_dir = output.parent / f"{output.name}-sealed"
    _refuse_unsafe(output, inputs)
    _refuse_unsafe(sealed_dir, inputs)

    tasks, task_dups = _load_by_key(Path(tasks_path), "task_id")
    answers, answer_dups = _load_by_key(Path(answers_path), "answer_id")
    targets, target_dups = _load_by_key(Path(targets_path), "item_id")
    decisions = _load_decisions(Path(decisions_path))
    excluded_groups = _load_excluded_groups(Path(excluded_path))

    by_split: dict[str, list[dict]] = {split: [] for split in SPLITS}
    item_exclusions: list[dict] = []
    group_ids_seen: set[str] = set()
    labeled_counts: dict[str, int] = {}
    labeled_by_split: dict[str, int] = {}

    for item_id in sorted(decisions):
        decision = decisions[item_id]
        target = targets.get(item_id)
        if target is None:
            raise ExportError("decision without a target ledger row")
        answer = answers.get(target.get("answer_id"))
        if answer is None:
            raise ExportError("target without an answer ledger row")
        task = tasks.get(answer.get("task_id"))
        if task is None:
            raise ExportError("answer without a task ledger row")

        def record_exclusion(
            reason: str, group_id: str, split: str, _item_id: str = item_id
        ) -> None:
            item_exclusions.append(
                {
                    "kind": "item",
                    "item_id": _item_id,
                    "group_id": group_id,
                    "split": split,
                    "reason": reason,
                }
            )

        group_id = str(task.get("group_id", ""))
        expected_split = group_split(group_id)
        labeled_by_split[expected_split] = labeled_by_split.get(expected_split, 0) + 1

        # Duplicate identity rows are refused (the ledgers reject
        # duplicate keys on write; a repeat means tampering).
        if (
            answer["answer_id"] in answer_dups
            or item_id in target_dups
            or task["task_id"] in task_dups
        ):
            record_exclusion("duplicate-identity", group_id, expected_split)
            continue
        # Exact task<->answer identity agreement, then the
        # authoritative deterministic split.
        if (
            task.get("group_id") != answer.get("group_id")
            or task.get("split") != answer.get("split")
            or task.get("split") != expected_split
        ):
            record_exclusion("identity-mismatch", group_id, expected_split)
            continue
        if _blocked_in(excluded_groups.get(group_id), expected_split):
            reason = str(excluded_groups[group_id].get("reason", "excluded"))
            record_exclusion(f"excluded-group:{reason}", group_id, expected_split)
            continue

        group_ids_seen.add(group_id)
        labeled_counts[group_id] = labeled_counts.get(group_id, 0) + 1
        try:
            row = _build_row(decision, target, answer, task)
        except ExportError as exc:
            record_exclusion(str(exc), group_id, expected_split)
            continue
        by_split[row["split"]].append(row)

    # Group-level exclusion rows (per deterministic split, honoring
    # blocked_splits): recorded in the release that owns the split.
    group_exclusions = [
        {
            "kind": "group",
            "group_id": group_id,
            "split": group_split(group_id),
            "reason": f"excluded-group:{row.get('reason', 'excluded')}",
            "blocked_splits": row.get("blocked_splits"),
        }
        for group_id, row in sorted(excluded_groups.items())
        if _blocked_in(row, group_split(group_id))
    ]

    train_rows, dropped = _balance_training(by_split["train"])
    for row in dropped:
        item_exclusions.append(
            {
                "kind": "sample",
                "item_id": row["item_id"],
                "group_id": row["group_id"],
                "split": "train",
                "reason": "balance-sample",
            }
        )
    by_split["train"] = train_rows

    # split-groups manifest: every group with labeled items, plus
    # every excluded group, with the deterministic assignment.  The
    # trainer release only ever sees train/validation groups.
    all_group_ids = group_ids_seen | set(excluded_groups)
    split_groups = []
    for group_id in sorted(all_group_ids):
        exported = sum(
            1
            for split in SPLITS
            for row in by_split[split]
            if row["group_id"] == group_id
        )
        split_groups.append(
            {
                "group_id": group_id,
                "bucket": group_bucket(group_id),
                "split": group_split(group_id),
                "excluded": group_id in excluded_groups
                and _blocked_in(excluded_groups[group_id], group_split(group_id)),
                "labeled_items": labeled_counts.get(group_id, 0),
                "exported_rows": exported,
            }
        )

    created: list[Path] = []
    try:
        for directory in (output, sealed_dir):
            directory.mkdir(parents=True, exist_ok=True)
            with contextlib.suppress(OSError):
                os.chmod(directory, 0o700)
            created.append(directory)

        _write_release(
            output,
            {"train": by_split["train"], "validation": by_split["validation"]},
            ("train", "validation"),
            card=True,
        )
        _write_release(
            sealed_dir,
            {"sealed": by_split["sealed"]},
            ("sealed",),
            card=False,
        )

        # Trainer statistics: full train/validation detail, sealed
        # only as a content-free commitment (identities, exclusions
        # and detailed stats stay in the sealed directory).
        trainer_statistics = {
            "schema_version": SCHEMA_VERSION,
            "export_revision": EXPORT_REVISION,
            "row_format": ROW_FORMAT,
            "splits": {
                "train": _split_stats(by_split["train"]),
                "validation": _split_stats(by_split["validation"]),
                "sealed": {
                    "rows": len(by_split["sealed"]),
                    "note": "released separately under sealed access control",
                },
            },
            "excluded": {
                "groups": len(
                    [
                        row
                        for row in group_exclusions
                        if row["split"] in TRAINER_SPLITS
                    ]
                ),
                "items": len(
                    [
                        row
                        for row in item_exclusions
                        if row["kind"] == "item" and row["split"] in TRAINER_SPLITS
                    ]
                ),
                "by_reason": _tally_values(
                    [
                        row["reason"]
                        for row in group_exclusions
                        if row["split"] in TRAINER_SPLITS
                    ]
                    + [
                        row["reason"]
                        for row in item_exclusions
                        if row["split"] in TRAINER_SPLITS
                    ]
                ),
                "balance_sample_dropped": len(dropped),
            },
            "totals": {
                "labeled_items": len(decisions),
                "positive_rows": sum(len(rows) for rows in by_split.values()),
                "trainer_rows": len(by_split["train"])
                + len(by_split["validation"]),
            },
        }
        _release_manifests(
            output,
            ("train", "validation"),
            split_groups,
            item_exclusions,
            group_exclusions,
            trainer_statistics,
        )

        sealed_statistics = {
            "schema_version": SCHEMA_VERSION,
            "export_revision": EXPORT_REVISION,
            "row_format": ROW_FORMAT,
            "splits": {"sealed": _split_stats(by_split["sealed"])},
            "excluded": {
                "groups": len(
                    [row for row in group_exclusions if row["split"] == "sealed"]
                ),
                "items": len(
                    [
                        row
                        for row in item_exclusions
                        if row["kind"] == "item" and row["split"] == "sealed"
                    ]
                ),
                "by_reason": _tally_values(
                    [
                        row["reason"]
                        for row in group_exclusions
                        if row["split"] == "sealed"
                    ]
                    + [
                        row["reason"]
                        for row in item_exclusions
                        if row["split"] == "sealed"
                    ]
                ),
            },
            "totals": {
                "labeled_items": labeled_by_split.get("sealed", 0),
                "positive_rows": len(by_split["sealed"]),
            },
        }
        _release_manifests(
            sealed_dir,
            ("sealed",),
            split_groups,
            item_exclusions,
            group_exclusions,
            sealed_statistics,
        )

        # Fail-closed final sweep: re-read every file, verify every
        # checksum, re-assert split routing and sealed separation.
        _verify_release(output, list(TRAINER_SPLITS))
        _verify_release(sealed_dir, ["sealed"])
    except BaseException:
        for directory in reversed(created):
            with contextlib.suppress(OSError):
                shutil.rmtree(directory, ignore_errors=True)
        raise

    return {
        "train_rows": len(by_split["train"]),
        "validation_rows": len(by_split["validation"]),
        "sealed_rows": len(by_split["sealed"]),
        "excluded_items": len(
            [row for row in item_exclusions if row["kind"] == "item"]
        ),
        "excluded_groups": len(group_exclusions),
        "balance_sample_dropped": len(dropped),
        "output": str(output),
        "sealed_output": str(sealed_dir),
    }


def main(argv: list[str] | None = None) -> int:
    """CLI: build the trainer release from the shared ledgers.
    Content-free output only (counts and paths)."""
    import argparse

    # Owner-only creation regardless of the inherited umask (before
    # any release directory or file is created).
    os.umask(0o077)

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks", required=True, type=Path)
    parser.add_argument("--answers", required=True, type=Path)
    parser.add_argument("--targets", required=True, type=Path)
    parser.add_argument("--decisions", required=True, type=Path)
    parser.add_argument("--excluded-groups", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    counts = export(
        args.tasks,
        args.answers,
        args.targets,
        args.decisions,
        args.excluded_groups,
        args.output,
    )
    print(
        json.dumps(
            {key: value for key, value in counts.items() if key != "sealed_output"},
            separators=(",", ":"),
        )
    )
    print(f"sealed: {counts['sealed_output']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

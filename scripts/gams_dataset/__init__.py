"""Offline GaMS dataset collection (order 057-a, schema version 1).

Shared boundary for the primary collector and the secondary teacher/
export panes.  Stdlib only; every durable path is private and
supplied by the caller - this package never hardcodes operator
storage and never touches the runtime proxy.

Stable identities
-----------------
A stable ID is the SHA-256 hex digest of the canonical UTF-8 JSON
encoding of an array: compact separators, sorted object keys,
``ensure_ascii=False``.  Every ledger row that needs a derived
identity names its exact ID array in the module that builds it, so
any row can be recomputed from its parents alone.  Rows are joined
by IDs, never by substring.

Group split
-----------
``group_split(group_id)`` is the integer SHA-256 of the canonical
array ``[120037, group_id]`` modulo 100: 0-79 train, 80-89
validation, 90-99 sealed.  Assignments are deterministic and
recorded once at intake; an existing excluded group is never
reassigned.
"""

from __future__ import annotations

import hashlib
import json

SCHEMA_VERSION = 1
SPLIT_SEED = 120037
SPLITS = ("train", "validation", "sealed")
SPLIT_RANGES = {"train": (0, 80), "validation": (80, 90), "sealed": (90, 100)}


def canonical_json(value: object) -> bytes:
    """Canonical UTF-8 JSON bytes: compact separators, sorted
    object keys, unicode preserved (the one identity encoding)."""
    return json.dumps(
        value, ensure_ascii=False, separators=(",", ":"), sort_keys=True
    ).encode("utf-8")


def stable_id(*parts: object) -> str:
    """SHA-256 hex of the canonical UTF-8 JSON array of ``parts``."""
    return hashlib.sha256(canonical_json(list(parts))).hexdigest()


def group_bucket(group_id: str) -> int:
    """Deterministic 0-99 bucket of one source group (seed 120037)."""
    if type(group_id) is not str or not group_id:
        raise ValueError("group_id must be a nonblank string")
    return int(stable_id(SPLIT_SEED, group_id), 16) % 100


def group_split(group_id: str) -> str:
    """The split assigned to a group by its bucket: train 0-79,
    validation 80-89, sealed 90-99."""
    bucket = group_bucket(group_id)
    for name, (low, high) in SPLIT_RANGES.items():
        if low <= bucket < high:
            return name
    raise AssertionError("unreachable split range")


def utf8_sha256(text: str) -> str:
    """Digest field for an original answer: SHA-256 of its UTF-8
    bytes (the exact completed text, whitespace preserved)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def task_identity(group_id: str, task_id: str) -> str:
    """The parent task's row key (its intake IDs are already stable
    within the authorized intake; the row key joins them)."""
    return stable_id("task", group_id, task_id)

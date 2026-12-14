"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE. COLESLAW index builder.

Order 050-a, requirement 1: the standalone OFFLINE builder of the
versioned aggregate SQLite index consumed by
``coleslaw_index.ColeslawIndex`` at runtime.  It reads the CLASSLA
output shards with pyarrow ONLY (no proxy dependency, no network), and
never writes raw texts - the output carries attested lowercase forms,
lemmas, UPOS, Case/Gender/Number support sets and pair support counts.
Schema v2 (order 051-a, R1) adds the lemma/POS/form/feature
distributions (``lemma_forms``) and the adjacent (left-tag, right-tag)
pattern frequencies (``pattern_stats``), aggregated in the same single
corpus pass; the v1 tables and the admission pipeline are unchanged.

Operator build guide (pinned, standalone)
=========================================

1. One-time tool environment (scratch, outside the repository):

       uv venv $HOME/.cache/venvs/coleslaw-build
       uv pip install --python $HOME/.cache/venvs/coleslaw-build/bin/python \
           "pyarrow==26.0.1"

2. Full build (explicit corpus root, atomic output):

       $HOME/.cache/venvs/coleslaw-build/bin/python \
           <repo>/concept-verification/build_coleslaw.py \
           --root $HOME/datasets/coleslaw-classla-1.0 \
           --out $HOME/.cache/coleslaw/coleslaw-index.sqlite

3. Optional bounded qualification sample (first N admitted documents,
   deterministic order; the sentence tables of every shard without a
   finally-admitted document are skipped before any sentence I/O):

       ... --out <sample path> --sample 50

Selection and exclusions
========================

- Members are a POSITIVE allowlist: ``sp_courts`` and ``usrs`` only.
  ``sp_claims`` (proposal claims) and all PISRS/UradniList members are
  never read.
- Only committed shards (carrying ``complete.json``) under
  ``output/shards/<member>/``; incomplete shards are skipped and
  counted.  The shard's ``member``/``first_line``/``last_line`` are
  read from the receipt's ``input`` object and must match the shard
  directory.
- Every document is validated for membership: member in the allowlist
  and matching the shard directory, the member's expected category, the
  shard's declared one-based line range and its ``doc_key``.  Draft /
  invalid / obsolete validity or category, unknown members, null body
  hashes and duplicate ``body_sha256`` (first occurrence wins in sorted
  shard order) are excluded and counted by reason.
- Token/word eligibility: verified half-open code-point offsets,
  ``markup`` exactly false, pure-alphabetic surface (no punctuation),
  present lemma and UPOS, and EXACTLY one linguistic word per token -
  multiword (multi-analysis) tokens are skipped as ambiguous, which
  also breaks adjacency across them.  Pairs are formed ONLY between
  physically adjacent eligible tokens inside one ``(doc_key, field,
  sentence)`` row - never across sentence, field, punctuation, markup
  or missing boundaries.

Aggregation (bounded, in memory)
================================

- ``word_stats``: per attested lowercase (casefolded) form - total
  occurrences, distinct admitted-document support, the number of
  MATERIAL distinct (lemma, UPOS) groups (a group below 1% of the
  form's occurrences is tagging noise - measured: ``odločbe`` has
  lemma ``odločba`` 396505 times vs a 2-occurrence noise lemma - and
  never makes the form ambiguous), the dominant material group, and
  the SET of supported Case/Gender/Number triples for it.  A CNG value
  attested fewer than ``CNG_MIN_OCCURRENCES`` times in its group is
  singleton tagging noise and is excluded; a multi-CNG word is normal
  (measured: ``spornega`` Masc/Neut, ``odločbe`` Fem in several cases),
  not ambiguity - only multiple material (lemma, UPOS) groups are.
- ``pair_stats``: per adjacent ADJ-NOUN form pair - support counting
  ONLY AGREEING occurrences (identical Case/Gender/Number on both
  sides), the distinct documents of those occurrences, the supported
  agreeing CNG set (same noise filter), and ``left_lemma`` set only
  when the left form is a single (lemma, ADJ) group (otherwise NULL,
  making the pair ineligible as a candidate).  Pairs without
  ``PAIR_MIN_DOCS`` agreeing-document support are pruned.
- ``lemma_forms`` (v2): per (form, lemma, UPOS, Case, Gender,
  Number, VerbForm, Degree) attested on an eligible token -
  occurrences and distinct documents; missing features are NULL.
  Bounded retention: a row is stored when occurrences >= 2 or when
  it is the hapax of a form attested at least 5 times overall.
- ``pattern_stats`` (v2): per (left tag, right tag) of physically
  adjacent eligible tokens (any UPOS pair, same adjacency rules as
  the pairs) - occurrences only; tag = (UPOS, Case, Gender, Number,
  VerbForm) with absent features NULL; the finite key space is
  stored unpruned.
- Output: atomic (``<out>.tmp`` + rename), ``journal_mode=DELETE``,
  read-only ready; the ``meta`` table records format, version (v2
  carries ``lemma_form_rows``/``pattern_rows`` in the scope) and the
  full scope/counts.  No raw texts anywhere in the output.

Exit status 0 on success; a fixed content-free message and nonzero
status on any setup or I/O failure.  The builder never reads the
repository's proxy code and never touches the runtime index path in
place (atomic replace).
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import sqlite3
import sys
from collections.abc import Iterable, Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any

from coleslaw_index import (
    CNG_MIN_OCCURRENCES,
    COLESLAW_INDEX_FORMAT,
    COLESLAW_SCHEMA_VERSION,
    PHRASE_MIN_DOCS,
    cng_of,
)

#: Positive member allowlist with the expected source category per
#: member (order 050-a, R1).  Nothing else is ever read.
ALLOWED_MEMBERS: dict[str, str] = {
    "sp_courts": "ordinary_case_law",
    "usrs": "constitutional_court",
}

#: Draft/invalid/obsolete markers - excluded by validity OR category.
EXCLUDED_VALIDITIES: frozenset[str] = frozenset(
    {"draft_source_category", "invalid_source_category", "obsolete_source_category"}
)
EXCLUDED_CATEGORIES: frozenset[str] = frozenset(
    {"draft_regulations", "invalid_regulations", "obsolete_regulations"}
)

#: Build-time pruning threshold (= the runtime phrase minimum).
PAIR_MIN_DOCS = PHRASE_MIN_DOCS

# Bounded parquet read batches (rows).
DEFAULT_BATCH_SIZE = 256

SCHEMA_SQL = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE word_stats (
    form TEXT PRIMARY KEY,
    occurrences INTEGER NOT NULL,
    documents INTEGER NOT NULL,
    groups INTEGER NOT NULL,
    upos TEXT NOT NULL,
    lemma TEXT NOT NULL,
    cng TEXT
);
CREATE TABLE pair_stats (
    left_form TEXT NOT NULL,
    right_form TEXT NOT NULL,
    occurrences INTEGER NOT NULL,
    documents INTEGER NOT NULL,
    left_lemma TEXT,
    right_lemma TEXT NOT NULL,
    cng TEXT,
    PRIMARY KEY (left_form, right_form)
);
CREATE INDEX pair_right_lemma ON pair_stats (right_form, left_lemma);
CREATE TABLE lemma_forms (
    form TEXT NOT NULL,
    lemma TEXT NOT NULL,
    upos TEXT NOT NULL,
    "case" TEXT,
    gender TEXT,
    number TEXT,
    verbform TEXT,
    degree TEXT,
    occurrences INTEGER NOT NULL,
    documents INTEGER NOT NULL,
    PRIMARY KEY (form, lemma, upos, "case", gender, number, verbform, degree)
);
CREATE INDEX lemma_forms_lemma
    ON lemma_forms (lemma, upos, "case", gender, number, verbform, occurrences);
CREATE INDEX lemma_forms_form ON lemma_forms (form);
CREATE TABLE pattern_stats (
    left_upos TEXT NOT NULL,
    left_case TEXT,
    left_gender TEXT,
    left_number TEXT,
    left_verbform TEXT,
    right_upos TEXT NOT NULL,
    right_case TEXT,
    right_gender TEXT,
    right_number TEXT,
    right_verbform TEXT,
    occurrences INTEGER NOT NULL,
    PRIMARY KEY (left_upos, left_case, left_gender, left_number, left_verbform,
                right_upos, right_case, right_gender, right_number, right_verbform)
);
"""


class BuildError(RuntimeError):
    """Fixed content-free builder failure."""


def _is_lexical(value: object) -> bool:
    return isinstance(value, str) and bool(value) and all(c.isalpha() for c in value)


def _dominant(
    groups: Mapping[tuple[str, str], Mapping[str | None, int]]
) -> tuple[str, str, str | None]:
    """Deterministic dominant (upos, lemma, cng-or-None) of a form's
    material (lemma, upos) groups, keyed by (group occurrences, upos,
    lemma, cng) ascending.  A verb form's dominant CNG may be None."""
    best: tuple[int, str, str, bool, str] | None = None
    best_cng: str | None = None
    for (lemma, upos) in sorted(groups):
        cng_counts = groups[(lemma, upos)]
        total = sum(cng_counts.values())
        for cng in sorted(cng_counts, key=lambda item: (item is None, item or "")):
            key = (total, upos, lemma, cng is None, cng or "")
            if best is None or key > best:
                best = key
                best_cng = cng
    assert best is not None
    return best[1], best[2], best_cng


def supported_cng_set(counts: Mapping[str | None, int]) -> str | None:
    """The supported CNG set of one (form, lemma, upos) group as a
    sorted ``";"``-delimited string; singleton (below the noise
    threshold) values are excluded.  None when nothing survives."""
    supported = sorted(
        cng for cng, count in counts.items() if cng is not None and count >= CNG_MIN_OCCURRENCES
    )
    return ";".join(supported) if supported else None


def filter_documents(
    docs: Sequence[Mapping[str, Any]],
    seen_hashes: set[str] | None = None,
) -> tuple[list[Mapping[str, Any]], dict[str, int]]:
    """Apply the positive allowlist and membership validation in order.

    ``docs`` must arrive in deterministic (sorted shard) order; each
    mapping carries ``doc_key``, ``member``, ``category``, ``validity``,
    ``body_sha256``, ``source_line``, ``line_first``, ``line_last``.
    ``seen_hashes`` carries the cross-shard duplicate state (first
    occurrence in shard order wins).  Returns the admitted documents
    and the exclusion counts by fixed reason.
    """
    admitted: list[Mapping[str, Any]] = []
    excluded: dict[str, int] = {}
    if seen_hashes is None:
        seen_hashes = set()

    def count(reason: str) -> None:
        excluded[reason] = excluded.get(reason, 0) + 1

    for doc in docs:
        member = doc.get("member")
        if member not in ALLOWED_MEMBERS:
            count("unknown_member")
            continue
        validity = doc.get("validity")
        category = doc.get("category")
        if validity in EXCLUDED_VALIDITIES or category in EXCLUDED_CATEGORIES:
            count("draft_or_invalid")
            continue
        if category != ALLOWED_MEMBERS[member]:
            count("category_mismatch")
            continue
        body_sha = doc.get("body_sha256")
        if not isinstance(body_sha, str) or not body_sha:
            count("null_body")
            continue
        source_line = doc.get("source_line")
        line_first = doc.get("line_first")
        line_last = doc.get("line_last")
        if (
            type(source_line) is not int
            or type(line_first) is not int
            or type(line_last) is not int
            or not line_first <= source_line <= line_last
        ):
            count("line_range")
            continue
        if doc.get("doc_key") != f"{member}:{source_line}":
            count("doc_key_mismatch")
            continue
        if body_sha in seen_hashes:
            count("duplicate_body")
            continue
        seen_hashes.add(body_sha)
        admitted.append(doc)
    return admitted, excluded


def eligible_word(word: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """One annotated linguistic word eligible for aggregation."""
    if not _is_lexical(word.get("surface")):
        return None
    lemma = word.get("lemma")
    upos = word.get("upos")
    if not isinstance(lemma, str) or not lemma:
        return None
    if not isinstance(upos, str) or not upos:
        return None
    return word


_FEATURE_KEYS = ("Case", "Gender", "Number", "VerbForm", "Degree")


def _feature_row(
    feats: str | None,
) -> tuple[str | None, str | None, str | None, str | None, str | None]:
    """Lenient UPOS feats -> (Case, Gender, Number, VerbForm, Degree).

    The v2 distributions record what is present, unlike the strict
    ``cng_of`` (complete, non-duplicated CNG triple or None): absent
    features are None, unknown keys and malformed parts are ignored,
    and the first value of a duplicated key wins.
    """
    values: dict[str, str] = {}
    for part in (feats or "").split("|"):
        key, sep, value = part.partition("=")
        if not sep or not value or key not in _FEATURE_KEYS:
            continue
        values.setdefault(key, value)
    return (
        values.get("Case"),
        values.get("Gender"),
        values.get("Number"),
        values.get("VerbForm"),
        values.get("Degree"),
    )


def eligible_token(token: Mapping[str, Any]) -> bool:
    """A token with verified boundaries and no markup/ambiguity."""
    start = token.get("start")
    end = token.get("end")
    if type(start) is not int or type(end) is not int or not 0 <= start < end:
        return False
    if token.get("markup") is not False:
        return False
    return _is_lexical(token.get("surface"))


def _add_word(
    words: dict[str, dict[str, Any]], doc_key: str, word: Mapping[str, Any]
) -> None:
    form = str(word["surface"]).casefold()
    entry = words.get(form)
    if entry is None:
        entry = {"docs": set(), "occ": 0, "groups": {}}
        words[form] = entry
    entry["docs"].add(doc_key)
    entry["occ"] += 1
    cng = cng_of(word.get("feats"))
    group = entry["groups"].setdefault(
        (str(word["lemma"]), str(word["upos"])), {}
    )
    group[cng] = group.get(cng, 0) + 1


def _add_lemma_form(
    lemma_forms: dict[tuple[Any, ...], dict[str, Any]],
    doc_key: str,
    word: Mapping[str, Any],
    features: tuple[str | None, ...],
) -> None:
    key = (
        str(word["surface"]).casefold(),
        str(word["lemma"]),
        str(word["upos"]),
        *features,
    )
    entry = lemma_forms.get(key)
    if entry is None:
        entry = {"docs": set(), "occ": 0}
        lemma_forms[key] = entry
    entry["docs"].add(doc_key)
    entry["occ"] += 1


def _add_pair(
    pairs: dict[tuple[str, str], dict[str, Any]],
    doc_key: str,
    left: Mapping[str, Any],
    right: Mapping[str, Any],
) -> None:
    left_cng = cng_of(left.get("feats"))
    right_cng = cng_of(right.get("feats"))
    # ONLY agreeing ADJ-NOUN occurrences count as alternative support.
    if left_cng is None or left_cng != right_cng:
        return
    key = (str(left["surface"]).casefold(), str(right["surface"]).casefold())
    entry = pairs.get(key)
    if entry is None:
        entry = {"docs": set(), "occ": 0, "cngs": {}}
        pairs[key] = entry
    entry["docs"].add(doc_key)
    entry["occ"] += 1
    entry["cngs"][left_cng] = entry["cngs"].get(left_cng, 0) + 1


def aggregate_sentences(
    rows: Iterable[tuple[str, Sequence[Mapping[str, Any]]]],
) -> tuple[
    dict[str, dict[str, Any]],
    dict[tuple[str, str], dict[str, Any]],
    dict[tuple[Any, ...], dict[str, Any]],
    dict[tuple[Any, ...], int],
]:
    """Pure bounded aggregation over sentence rows.

    Each row is ``(doc_key, tokens)`` for one ``(doc_key, field,
    sentence)``; token adjacency across sentence/field boundaries is
    impossible by construction.  Returns the raw per-form, per-pair,
    per-(form, lemma, UPOS, features) and per-adjacent-tag-pair
    aggregates (see module docstring for the semantics).  The v2
    aggregates use the SAME eligibility and adjacency rules as v1; the
    patterns count EVERY physically adjacent eligible token pair (any
    UPOS pair), while pairs keep the ADJ-NOUN agreement filter.
    """
    words: dict[str, dict[str, Any]] = {}
    pairs: dict[tuple[str, str], dict[str, Any]] = {}
    lemma_forms: dict[tuple[Any, ...], dict[str, Any]] = {}
    patterns: dict[tuple[Any, ...], int] = {}
    for doc_key, tokens in rows:
        sequence: list[
            tuple[
                int,
                list[Mapping[str, Any]],
                list[tuple[str | None, str | None, str | None, str | None, str | None]],
            ]
        ] = []
        for index, token in enumerate(tokens):
            if not eligible_token(token):
                continue
            raw_words = token.get("words") or ()
            # Multiword (multi-analysis) tokens are ambiguous: skip the
            # whole token, which also breaks adjacency across it.
            if len(raw_words) != 1:
                continue
            eligible = [word for word in raw_words if eligible_word(word)]
            if not eligible:
                continue
            feats_list = [_feature_row(word.get("feats")) for word in eligible]
            for word, features in zip(eligible, feats_list, strict=True):
                _add_word(words, doc_key, word)
                _add_lemma_form(lemma_forms, doc_key, word, features)
            sequence.append((index, eligible, feats_list))
        for (index_a, words_a, feats_a), (
            index_b,
            words_b,
            feats_b,
        ) in zip(sequence, sequence[1:], strict=False):
            # Physically adjacent tokens only: never across punctuation,
            # markup or missing-boundary tokens.
            if index_b != index_a + 1:
                continue
            left = words_a[-1]
            right = words_b[0]
            pattern_key = (
                str(left["upos"]),
                *feats_a[-1][:4],
                str(right["upos"]),
                *feats_b[0][:4],
            )
            patterns[pattern_key] = patterns.get(pattern_key, 0) + 1
            if left.get("upos") == "ADJ" and right.get("upos") == "NOUN":
                _add_pair(pairs, doc_key, left, right)
    return words, pairs, lemma_forms, patterns


# A lemma_forms row is stored when its occurrences reach this bound
# (or, as the general Dual-hapax exception, when the hapax form is
# frequent: form total occurrences >= LEMMA_FORM_HAPAX_FORM_TOTAL).
LEMMA_FORM_MIN_OCCURRENCES = 2
LEMMA_FORM_HAPAX_FORM_TOTAL = 5


# A (lemma, upos) group is MATERIAL when it carries at least this share
# of the form's occurrences; below that it is tagging noise (measured:
# ``odločbe`` has lemma ``odločba`` 396505 times vs a 2-occurrence noise
# lemma).  A noise group never makes the form ambiguous and never
# contributes CNG support.
MIN_GROUP_SHARE_PERCENT = 1


def _material_groups(
    groups: Mapping[tuple[str, str], Mapping[str | None, int]], total: int
) -> dict[tuple[str, str], Mapping[str | None, int]]:
    """The form's material (>= 1%) groups; pathological all-noise forms
    keep their single largest group (deterministic fallback)."""
    material = {
        key: counts
        for key, counts in groups.items()
        if total > 0 and sum(counts.values()) * 100 >= total * MIN_GROUP_SHARE_PERCENT
    }
    if not material:
        largest = max(
            groups, key=lambda key: (sum(groups[key].values()), key)
        )
        material = {largest: groups[largest]}
    return material


def finalize_stats(
    words: dict[str, dict[str, Any]],
    pairs: dict[tuple[str, str], dict[str, Any]],
    lemma_forms: dict[tuple[Any, ...], dict[str, Any]],
    patterns: dict[tuple[Any, ...], int],
) -> tuple[
    list[tuple[Any, ...]],
    list[tuple[Any, ...]],
    list[tuple[Any, ...]],
    list[tuple[Any, ...]],
]:
    """Reduce the raw aggregates to deterministic, pruned table rows.

    Returns (word_rows, pair_rows, lemma_form_rows, pattern_rows); the
    v2 rows are pruned by the bounded retention rules (see module
    docstring), the v1 rows by the existing pruning.
    """
    word_rows: list[tuple[Any, ...]] = []
    single_adj_lemma: dict[str, str | None] = {}
    for form in sorted(words):
        entry = words[form]
        material = _material_groups(entry["groups"], entry["occ"])
        upos, lemma, _dominant_cng = _dominant(material)
        if len(material) == 1:
            (lemma_key, upos_key), group_counts = next(iter(material.items()))
            cng = supported_cng_set(group_counts)
            single_adj_lemma[form] = lemma_key if upos_key == "ADJ" else None
        else:
            merged: dict[str | None, int] = {}
            for group_counts in material.values():
                for cng, count in group_counts.items():
                    if cng is None:
                        continue
                    merged[cng] = merged.get(cng, 0) + count
            # Merged view only; the runtime never uses it (groups > 1
            # abstains), kept deterministic for the file.
            cng = supported_cng_set(merged)
        word_rows.append(
            (form, entry["occ"], len(entry["docs"]), len(material), upos, lemma, cng)
        )
    pair_rows: list[tuple[Any, ...]] = []
    for (left_form, right_form) in sorted(pairs):
        entry = pairs[(left_form, right_form)]
        if len(entry["docs"]) < PAIR_MIN_DOCS or entry["occ"] < PHRASE_MIN_DOCS:
            continue
        left_lemma = single_adj_lemma.get(left_form)
        pair_rows.append(
            (
                left_form,
                right_form,
                entry["occ"],
                len(entry["docs"]),
                left_lemma,
                "",  # dominant right lemma filled below
                supported_cng_set(entry["cngs"]),
            )
        )
    return (
        word_rows,
        _finalize_pair_rows(pair_rows, words),
        _finalize_lemma_form_rows(words, lemma_forms),
        _finalize_pattern_rows(patterns),
    )


def _nullable_key(key: tuple[Any, ...]) -> tuple[Any, ...]:
    """Deterministic sort key with NULLs first (None-safe)."""
    return tuple((value is None, value or "") for value in key)


def _finalize_lemma_form_rows(
    words: dict[str, dict[str, Any]],
    lemma_forms: dict[tuple[Any, ...], dict[str, Any]],
) -> list[tuple[Any, ...]]:
    """Bounded retention: store the row when occurrences >= 2, or
    when the hapax row belongs to a form attested at least
    ``LEMMA_FORM_HAPAX_FORM_TOTAL`` times overall; deterministic
    order, NULLs first per feature column."""
    rows: list[tuple[Any, ...]] = []
    for key in sorted(lemma_forms, key=_nullable_key):
        entry = lemma_forms[key]
        form_total = words.get(str(key[0]), {}).get("occ", 0)
        if (
            entry["occ"] < LEMMA_FORM_MIN_OCCURRENCES
            and not (
                entry["occ"] == 1 and form_total >= LEMMA_FORM_HAPAX_FORM_TOTAL
            )
        ):
            continue
        rows.append(key + (entry["occ"], len(entry["docs"])))
    return rows


def _finalize_pattern_rows(
    patterns: dict[tuple[Any, ...], int],
) -> list[tuple[Any, ...]]:
    """All adjacent tag-pair rows (finite key space, no pruning)."""
    return [
        key + (count,)
        for key, count in sorted(patterns.items(), key=lambda item: _nullable_key(item[0]))
    ]


def _finalize_pair_rows(
    pair_rows: list[tuple[Any, ...]], words: dict[str, dict[str, Any]]
) -> list[tuple[Any, ...]]:
    """Fill the dominant right lemma of each retained pair row."""
    finished: list[tuple[Any, ...]] = []
    for row in pair_rows:
        right_entry = words.get(row[1])
        if right_entry is None:
            continue
        material = _material_groups(right_entry["groups"], right_entry["occ"])
        _upos, right_lemma, _cng = _dominant(material)
        finished.append((row[0], row[1], row[2], row[3], row[4], right_lemma, row[6]))
    return finished


def write_index(
    word_rows: Sequence[tuple[Any, ...]],
    pair_rows: Sequence[tuple[Any, ...]],
    lemma_form_rows: Sequence[tuple[Any, ...]],
    pattern_rows: Sequence[tuple[Any, ...]],
    scope: Mapping[str, Any],
    out_path: Path,
) -> None:
    """Write the versioned index atomically (tmp + rename).

    ``out_path`` must not be a symlink (a build never replaces or
    clobbers a symlink target), and on any failure the partial tmp
    file is removed so the next attempt is not blocked.
    """
    if out_path.is_symlink():
        raise BuildError("output path is not acceptable")
    out_path = out_path.resolve()
    if out_path.exists() and not out_path.is_file():
        raise BuildError("output path is not acceptable")
    if not out_path.parent.is_dir():
        raise BuildError("output parent directory is missing")
    tmp_path = out_path.with_name(out_path.name + ".tmp")
    if tmp_path.exists() or tmp_path.is_symlink():
        raise BuildError("output temporary path is occupied")
    try:
        connection = sqlite3.connect(tmp_path)
    except sqlite3.Error as exc:
        with contextlib.suppress(OSError):
            tmp_path.unlink()
        raise BuildError("output file is unavailable") from exc
    try:
        connection.execute("PRAGMA journal_mode = DELETE")
        connection.execute("PRAGMA synchronous = FULL")
        connection.executescript(SCHEMA_SQL)
        connection.executemany(
            "INSERT INTO word_stats VALUES (?,?,?,?,?,?,?)", tuple(word_rows)
        )
        connection.executemany(
            "INSERT INTO pair_stats VALUES (?,?,?,?,?,?,?)", tuple(pair_rows)
        )
        connection.executemany(
            "INSERT INTO lemma_forms VALUES (?,?,?,?,?,?,?,?,?,?)",
            tuple(lemma_form_rows),
        )
        connection.executemany(
            "INSERT INTO pattern_stats VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            tuple(pattern_rows),
        )
        meta_rows = (
            ("index_format", COLESLAW_INDEX_FORMAT),
            ("schema_version", str(COLESLAW_SCHEMA_VERSION)),
        ) + tuple(
            (key, json.dumps(scope[key], sort_keys=True, ensure_ascii=False))
            for key in sorted(scope)
        )
        connection.executemany("INSERT INTO meta VALUES (?,?)", meta_rows)
        connection.commit()
    except BaseException:
        # A failed build leaves no partial tmp file behind.
        with contextlib.suppress(OSError):
            tmp_path.unlink()
        raise
    finally:
        connection.close()
    os.replace(tmp_path, out_path)


# ---------------------------------------------------------------------------
# pyarrow shard layer (offline only; pyarrow is a build-time requirement,
# pinned in the operator guide, never a proxy/runtime dependency).
# ---------------------------------------------------------------------------


def _iter_parquet_batches(
    path: Path, columns: Sequence[str], batch_size: int
) -> Iterator[dict[str, Any]]:
    try:
        import pyarrow.parquet as pq  # type: ignore[import-not-found]
    except ImportError as exc:  # pragma: no cover - environment guard
        raise BuildError(
            "pyarrow is required for shard reads (see the pinned build guide)"
        ) from exc
    if not path.is_file():
        raise BuildError("shard file is unavailable")
    parquet_file = pq.ParquetFile(path)
    for batch in parquet_file.iter_batches(
        columns=list(columns), batch_size=batch_size
    ):
        yield batch.to_pydict()


def _read_complete(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise BuildError("shard is not complete")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BuildError("shard receipt is unreadable") from exc
    if not isinstance(value, dict):
        raise BuildError("shard receipt is not acceptable")
    return value


def _iter_documents(
    shard_dir: Path, member: str, complete: Mapping[str, Any]
) -> Iterator[dict[str, Any]]:
    source = complete.get("input")
    if not isinstance(source, dict):
        raise BuildError("shard receipt input is not acceptable")
    first = source.get("first_line")
    last = source.get("last_line")
    if type(first) is not int or type(last) is not int:
        raise BuildError("shard receipt line range is not acceptable")
    if source.get("member") != member:
        raise BuildError("shard member is not acceptable")
    for table in _iter_parquet_batches(
        shard_dir / "documents.parquet",
        ["doc_key", "member", "source_line", "family", "category", "validity",
         "body_sha256"],
        DEFAULT_BATCH_SIZE,
    ):
        for i in range(len(table["doc_key"])):
            yield {
                "doc_key": table["doc_key"][i],
                "member": table["member"][i],
                "source_line": table["source_line"][i],
                "family": table["family"][i],
                "category": table["category"][i],
                "validity": table["validity"][i],
                "body_sha256": table["body_sha256"][i],
                "line_first": first,
                "line_last": last,
            }


def _iter_sentences(
    shard_dir: Path, admitted: set[str], batch_size: int
) -> Iterator[tuple[str, list[dict[str, Any]]]]:
    for table in _iter_parquet_batches(
        shard_dir / "sentences.parquet",
        ["doc_key", "field", "sentence", "tokens"],
        batch_size,
    ):
        for i in range(len(table["doc_key"])):
            doc_key = table["doc_key"][i]
            if doc_key in admitted:
                yield doc_key, list(table["tokens"][i])


def build(root: Path, out_path: Path, sample: int | None, batch_size: int) -> dict[str, Any]:
    """Run the full bounded build; returns the recorded scope.

    Two passes: (1) documents of every committed shard are read and
    filtered; (2) the sentence tables are read ONLY for the shards that
    carry at least one finally-admitted document - a bounded sample
    therefore skips every other shard before any sentence I/O.
    """
    if not root.is_dir():
        raise BuildError("corpus root is unavailable")
    shards_root = root / "output" / "shards"
    if not shards_root.is_dir():
        raise BuildError("shards root is unavailable")
    if sample is not None and sample < 1:
        raise BuildError("sample must be a positive integer")

    shards_skipped_incomplete = 0
    shard_entries: list[dict[str, Any]] = []
    for member in sorted(ALLOWED_MEMBERS):
        member_dir = shards_root / member
        if not member_dir.is_dir():
            continue
        for shard_dir in sorted(p for p in member_dir.iterdir() if p.is_dir()):
            complete_path = shard_dir / "complete.json"
            if not complete_path.is_file():
                shards_skipped_incomplete += 1
                continue
            shard_entries.append(
                {"member": member, "dir": shard_dir, "complete": _read_complete(complete_path)}
            )

    # Pass 1: documents, global deterministic order, global dedupe.
    seen_hashes: set[str] = set()
    admitted_all: list[Mapping[str, Any]] = []
    excluded: dict[str, int] = {}
    for entry in shard_entries:
        shard_docs = list(
            _iter_documents(entry["dir"], entry["member"], entry["complete"])
        )
        shard_admitted, shard_excluded = filter_documents(shard_docs, seen_hashes)
        for reason, count in shard_excluded.items():
            excluded[reason] = excluded.get(reason, 0) + count
        entry["admitted"] = shard_admitted
        admitted_all.extend(shard_admitted)

    if sample is not None:
        admitted_all = admitted_all[:sample]
    if not admitted_all:
        raise BuildError("no admitted documents")
    admitted_keys = {str(doc["doc_key"]) for doc in admitted_all}
    for entry in shard_entries:
        entry["sampled_admitted"] = [
            doc for doc in entry["admitted"] if str(doc["doc_key"]) in admitted_keys
        ]

    # Pass 2: sentences ONLY of shards with finally-admitted documents.
    words: dict[str, dict[str, Any]] = {}
    pairs: dict[tuple[str, str], dict[str, Any]] = {}
    lemma_forms: dict[tuple[Any, ...], dict[str, Any]] = {}
    patterns: dict[tuple[Any, ...], int] = {}
    sentences_used = 0
    shards_used = 0
    shards_skipped_no_admitted = 0
    for entry in shard_entries:
        if not entry["sampled_admitted"]:
            shards_skipped_no_admitted += 1
            continue
        shards_used += 1
        shard_keys = {str(doc["doc_key"]) for doc in entry["sampled_admitted"]}
        for doc_key, tokens in _iter_sentences(entry["dir"], shard_keys, batch_size):
            words_local, pairs_local, lemma_forms_local, patterns_local = (
                aggregate_sentences(((doc_key, tokens),))
            )
            for form, word_entry in words_local.items():
                merged = words.get(form)
                if merged is None:
                    words[form] = word_entry
                else:
                    merged["docs"] |= word_entry["docs"]
                    merged["occ"] += word_entry["occ"]
                    for key, counts in word_entry["groups"].items():
                        target = merged["groups"].setdefault(key, {})
                        for cng, count in counts.items():
                            target[cng] = target.get(cng, 0) + count
            for key, pair_entry in pairs_local.items():
                merged = pairs.get(key)
                if merged is None:
                    pairs[key] = pair_entry
                else:
                    merged["docs"] |= pair_entry["docs"]
                    merged["occ"] += pair_entry["occ"]
                    for cng, count in pair_entry["cngs"].items():
                        merged["cngs"][cng] = merged["cngs"].get(cng, 0) + count
            for key, form_entry in lemma_forms_local.items():
                merged = lemma_forms.get(key)
                if merged is None:
                    lemma_forms[key] = form_entry
                else:
                    merged["docs"] |= form_entry["docs"]
                    merged["occ"] += form_entry["occ"]
            for key, count in patterns_local.items():
                patterns[key] = patterns.get(key, 0) + count
            sentences_used += 1

    word_rows, pair_rows, lemma_form_rows, pattern_rows = finalize_stats(
        words, pairs, lemma_forms, patterns
    )
    if not word_rows:
        raise BuildError("no eligible words")
    # No local paths in the output: the scope records build parameters
    # and counts only (the corpus root is never embedded).
    scope: dict[str, Any] = {
        "members": sorted(ALLOWED_MEMBERS),
        "sample": sample,
        "shards_scanned": len(shard_entries),
        "shards_used": shards_used,
        "shards_skipped_incomplete": shards_skipped_incomplete,
        "shards_skipped_no_admitted": shards_skipped_no_admitted,
        "documents_admitted": len(admitted_all),
        "documents_excluded": excluded,
        "sentences_used": sentences_used,
        "forms_total": len(word_rows),
        "pairs_retained": len(pair_rows),
        "schema": COLESLAW_SCHEMA_VERSION,
        "lemma_form_rows": len(lemma_form_rows),
        "pattern_rows": len(pattern_rows),
    }
    try:
        import pyarrow  # noqa: PLC0415

        scope["pyarrow"] = pyarrow.__version__
    except ImportError:
        scope["pyarrow"] = None
    write_index(word_rows, pair_rows, lemma_form_rows, pattern_rows, scope, out_path)
    return scope


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build the offline COLESLAW aggregate index."
    )
    parser.add_argument("--root", required=True, help="explicit corpus root")
    parser.add_argument("--out", required=True, help="atomic output index path")
    parser.add_argument(
        "--sample", type=int, default=None,
        help="bounded qualification sample: first N admitted documents",
    )
    parser.add_argument(
        "--batch-size", type=int, default=DEFAULT_BATCH_SIZE,
        help="bounded parquet read batch (rows)",
    )
    args = parser.parse_args(argv)
    if args.batch_size < 1:
        print("batch size must be positive", file=sys.stderr)
        return 2
    try:
        scope = build(Path(args.root), Path(args.out), args.sample, args.batch_size)
    except BuildError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(
        f"coleslaw-index: admitted={scope['documents_admitted']} "
        f"excluded={scope['documents_excluded']} sentences={scope['sentences_used']} "
        f"forms={scope['forms_total']} pairs={scope['pairs_retained']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

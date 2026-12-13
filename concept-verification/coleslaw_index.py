"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE. COLESLAW index.

Order 050-a, requirement 2: the optional read-only runtime index over the
offline COLESLAW aggregate (built by ``build_coleslaw.py`` from the
``sp_courts`` and ``usrs`` CLASSLA shards only).  The index stores no raw
texts: attested lowercase forms with support counts and their dominant
lemma/UPOS/Case-Gender-Number morphology, plus repeatedly-attested
adjacent ADJ-NOUN pairs with per-side morphology.

Runtime contract:

- ``ColeslawIndex(path)`` validates the versioned schema before bind
  (regular non-symlink file, exact tables/columns, format and version
  meta); any mismatch is a fixed content-free
  :class:`ColeslawIndexError`.
- Thread-safe, read-only, bounded: every call opens its own read-only
  connection and performs a fixed number of indexed lookups (no scans,
  no per-token traversal, no shared mutable state).
- ``phrase(left, right) -> tuple[str, ...]`` returns 0-4 deterministic,
  distinct whole alternative pairs ``"<adj form> <noun>"`` that change
  the adjective to an attested form of the SAME lemma keeping the SAME
  noun.  Both inputs must be exactly lowercase forms; an input with
  uppercase (e.g. a name) abstains, so a lowercase spelling is never
  suggested for a capitalized one.  Each word carries the SET of
  supported Case/Gender/Number
  triples for its (single) lemma/POS group - a word with several CNG
  values is NOT ambiguous by itself (measured: ``spornega`` is tagged
  Masc/Neut, ``odločbe`` Fem in several cases, with no compatible
  agreement).  A singleton CNG (one occurrence) is tagging noise and is
  excluded from the supported set at build time.  The method abstains
  (returns ``()``) when: either word is unknown, either word has more
  than one lemma/POS group (genuine ambiguity), the roles are not
  ADJ/NOUN, either supported CNG set is empty, or the two sets have a
  COMPATIBLE INTERSECTION (the observed pair can agree under some
  supported morphology - valid evidence).  Otherwise (no compatible
  agreement is supported) it offers candidate pairs whose support counts
  ONLY agreeing ADJ-NOUN occurrences (>= 2 distinct documents,
  >= 2 occurrences) and whose supported agreeing CNG set matches the
  observed noun's supported set.  The original pair is never returned.
- ``word(form) -> tuple[str, ...]`` returns 0-4 deterministic, distinct
  attested close-spelling alternatives - exactly one insertion,
  deletion or substitution, or one adjacent transposition - for an
  UNKNOWN or HAPAX (attested in exactly 1 distinct document) target; a
  form already supported in >= 2 distinct documents abstains.  The
  input must be an exactly lowercase form; an input with uppercase
  (e.g. a name) abstains, so a lowercase spelling is never suggested
  for a capitalized one.  Every alternative is itself attested in
  >= 2 distinct documents (hapax alternatives are excluded).  The
  original form is never returned.

Both methods are pure lookups over the index; they never contact the
network and never see raw document text.
"""

from __future__ import annotations

import contextlib
import sqlite3
import stat
from collections.abc import Iterable, Iterator
from pathlib import Path

COLESLAW_INDEX_FORMAT = "coleslaw-index"
COLESLAW_SCHEMA_VERSION = 1

# Bounded option surface (order 050-a, R2).
MAX_OPTIONS = 4
# Repeatedly-attested agreement: a candidate phrase pair needs support
# from at least this many DISTINCT documents and occurrences; only
# AGREEING ADJ-NOUN occurrences count toward that support.
PHRASE_MIN_DOCS = 2
PHRASE_MIN_OCCURRENCES = 2
# A CNG value attested fewer times than this within its group is
# singleton tagging noise and is excluded from the supported CNG sets.
CNG_MIN_OCCURRENCES = 2
# Bounded candidate fetch before the CNG-match filter (deterministic).
_CANDIDATE_FETCH_LIMIT = 64
# A .word target is a typo candidate only when unknown or a hapax
# (attested in at most this many distinct documents); a form already
# supported in >= 2 distinct documents abstains.
WORD_MAX_DOCS = 1
# An alternative must be attested in at least this many distinct
# documents; a hapax (single-document) form is not a suggestion.
WORD_MIN_DOCS = 2
# Bound the variant generation of .word by the target length.
WORD_MAX_FORM_CODEPOINTS = 32

# Exact table schema the constructor validates before bind.
_WORD_STATS_COLUMNS = (
    "form", "occurrences", "documents", "groups", "upos", "lemma", "cng",
)
_PAIR_STATS_COLUMNS = (
    "left_form", "right_form", "occurrences", "documents",
    "left_lemma", "right_lemma", "cng",
)

# Lowercase letters for the single-edit variant generator (Slovenian base
# plus the common diacritic forms); a substitution with an absent letter
# simply misses the index.
_ALPHABET = frozenset(
    "abcčdefghijklmnopqrstuvzšž"
    "áéíóúýäöüàèìòùâêîôûãõ"
)

_CNG_KEYS = ("Case", "Gender", "Number")


class ColeslawIndexError(ValueError):
    """Bounded rejection of the optional COLESLAW index."""


def cng_of(feats: str | None) -> str | None:
    """Normalize a UPOS feats string to its ``Case|Gender|Number`` triple.

    Returns ``"Case=..|Gender=..|Number=.."``, or ``None`` when any of the
    three values is missing, empty, duplicated or the string is malformed
    (incomplete morphology is ambiguous evidence, never guessed).
    """
    if not feats:
        return None
    values: dict[str, str] = {}
    for part in feats.split("|"):
        key, sep, value = part.partition("=")
        if not sep or not value or key in values:
            return None
        if key in _CNG_KEYS:
            values[key] = value
    if any(not values.get(key) for key in _CNG_KEYS):
        return None
    return "|".join(f"{key}={values[key]}" for key in _CNG_KEYS)


def parse_cng_set(value: str | None) -> frozenset[str]:
    """Parse a ``";"``-delimited supported CNG set (empty/None -> empty)."""
    if not value:
        return frozenset()
    return frozenset(part for part in value.split(";") if part)


def _is_lexical(value: str) -> bool:
    """Pure alphabetic (any Unicode letters), no punctuation/whitespace."""
    return bool(value) and all(char.isalpha() for char in value)


def _chunks(items: Iterable[str], size: int) -> Iterator[tuple[str, ...]]:
    chunk: list[str] = []
    for item in items:
        chunk.append(item)
        if len(chunk) == size:
            yield tuple(chunk)
            chunk = []
    if chunk:
        yield tuple(chunk)


def _single_edit_variants(form: str) -> set[str]:
    """All strings one insertion/deletion/substitution/adjacent
    transposition away from ``form`` (bounded, deterministic)."""
    variants: set[str] = set()
    letters = _ALPHABET
    for index, char in enumerate(form):
        # Deletion.
        variants.add(form[:index] + form[index + 1 :])
        # Substitution.
        for replacement in letters:
            if replacement != char:
                variants.add(form[:index] + replacement + form[index + 1 :])
        # Adjacent transposition.
        if index + 1 < len(form) and form[index] != form[index + 1]:
            variants.add(
                form[:index] + form[index + 1] + form[index] + form[index + 2 :]
            )
    # Insertion (also at the end).
    for index in range(len(form) + 1):
        for inserted in letters:
            variants.add(form[:index] + inserted + form[index:])
    variants.discard(form)
    return variants


class ColeslawIndex:
    """One read-only, thread-safe bounded view over the COLESLAW index."""

    def __init__(self, path: Path) -> None:
        try:
            info = path.lstat()
        except OSError as exc:
            raise ColeslawIndexError("index is unavailable") from exc
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ColeslawIndexError(
                "index must be a regular non-symlink with link count one"
            )
        self._path = path.resolve()
        self._validate()

    def _connect(self) -> sqlite3.Connection:
        # URI-escape the resolved path (question marks, hashes,
        # non-ASCII) - never interpolate the raw path into a URI.
        connection = sqlite3.connect(
            f"{self._path.as_uri()}?mode=ro", uri=True
        )
        connection.execute("PRAGMA query_only = ON")
        return connection

    def _validate(self) -> None:
        connection = self._connect()
        try:
            try:
                meta = dict(connection.execute("SELECT key, value FROM meta"))
            except sqlite3.Error as exc:
                raise ColeslawIndexError("index schema is not acceptable") from exc
            if meta.get("index_format") != COLESLAW_INDEX_FORMAT:
                raise ColeslawIndexError("index format is not acceptable")
            if meta.get("schema_version") != str(COLESLAW_SCHEMA_VERSION):
                raise ColeslawIndexError("index version is not acceptable")
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                )
            }
            if not {"meta", "word_stats", "pair_stats"} <= tables:
                raise ColeslawIndexError("index tables are not acceptable")
            word_columns = tuple(
                row[1] for row in connection.execute("PRAGMA table_info(word_stats)")
            )
            pair_columns = tuple(
                row[1] for row in connection.execute("PRAGMA table_info(pair_stats)")
            )
            if word_columns != _WORD_STATS_COLUMNS or pair_columns != _PAIR_STATS_COLUMNS:
                raise ColeslawIndexError("index columns are not acceptable")
        except ColeslawIndexError:
            raise
        except sqlite3.Error as exc:
            raise ColeslawIndexError("index schema is not acceptable") from exc
        finally:
            connection.close()

    def word(self, form: str) -> tuple[str, ...]:
        """0-4 attested close-spelling alternatives for an unknown or
        hapax (single-document) form.

        Deterministic order: distinct-document support desc, occurrence
        support desc, form asc.  Bounded: one indexed lookup for the
        target plus one bounded chunked indexed probe of its single-edit
        variants (hapax alternatives excluded); no scan, no original,
        no duplicates.
        """
        if type(form) is not str:
            raise TypeError("form must be a string")
        key = form.casefold()
        if form != key:
            # Lowercase-only index: never suggest a lowercase spelling
            # for an input with uppercase (names).
            return ()
        if not _is_lexical(key) or len(key) > WORD_MAX_FORM_CODEPOINTS:
            return ()
        with contextlib.closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT documents FROM word_stats WHERE form = ?", (key,)
            ).fetchone()
            if row is not None and row[0] > WORD_MAX_DOCS:
                # A form already supported in >= 2 distinct documents is
                # not a typo candidate.
                return ()
            variants = _single_edit_variants(key)
            if not variants:
                return ()
            ranked: list[tuple[int, int, str]] = []
            for chunk in _chunks(sorted(variants), 500):
                placeholders = ",".join("?" for _ in chunk)
                for candidate, occurrences, documents in connection.execute(
                    "SELECT form, occurrences, documents FROM word_stats"
                    f" WHERE form IN ({placeholders}) AND documents >= ?",
                    (*chunk, WORD_MIN_DOCS),
                ):
                    if candidate != key:
                        ranked.append((-documents, -occurrences, candidate))
        ranked.sort()
        return tuple(item[2] for item in ranked[:MAX_OPTIONS])

    def phrase(self, left: str, right: str) -> tuple[str, ...]:
        """0-4 whole alternative pairs ``"<adj> <noun>"`` for one observed
        adjacent lowercase pair, or ``()`` on valid/ambiguous evidence.

        See the module docstring for the exact supported-set policy:
        abstain on a compatible CNG intersection or a genuine
        lemma/POS ambiguity; offer only repeatedly-attested AGREEING
        pairs whose CNG matches the observed noun.  The original pair is
        never returned.
        """
        if type(left) is not str or type(right) is not str:
            raise TypeError("left and right must be strings")
        left_key = left.casefold()
        right_key = right.casefold()
        if left != left_key or right != right_key:
            # Lowercase-only index: never suggest a lowercase spelling
            # for an input with uppercase (names).
            return ()
        if not _is_lexical(left_key) or not _is_lexical(right_key):
            return ()
        with contextlib.closing(self._connect()) as connection:
            left_row = connection.execute(
                "SELECT occurrences, documents, groups, upos, lemma, cng"
                " FROM word_stats WHERE form = ?",
                (left_key,),
            ).fetchone()
            right_row = connection.execute(
                "SELECT occurrences, documents, groups, upos, lemma, cng"
                " FROM word_stats WHERE form = ?",
                (right_key,),
            ).fetchone()
            if left_row is None or right_row is None:
                # Unknown word: abstain.
                return ()
            if left_row[2] > 1 or right_row[2] > 1:
                # Genuinely ambiguous lemma/POS group: abstain.
                return ()
            if left_row[3] != "ADJ" or right_row[3] != "NOUN":
                return ()
            left_lemma = left_row[4]
            left_cngs = parse_cng_set(left_row[5])
            right_cngs = parse_cng_set(right_row[5])
            if not left_cngs or not right_cngs:
                # No supported morphology survives the noise filter:
                # ambiguous evidence.
                return ()
            if left_cngs & right_cngs:
                # Compatible intersection: the observed pair can agree
                # under some supported morphology - valid evidence.
                return ()
            # No compatible agreement is supported: offer repeatedly
            # attested AGREEING pairs of the same adjective lemma with
            # the same noun whose CNG matches the observed noun.
            rows = connection.execute(
                "SELECT left_form, occurrences, documents, cng FROM pair_stats"
                " WHERE right_form = ? AND left_lemma = ?"
                " AND documents >= ? AND occurrences >= ? AND left_form <> ?"
                " ORDER BY documents DESC, occurrences DESC, left_form ASC"
                " LIMIT ?",
                (
                    right_key,
                    left_lemma,
                    PHRASE_MIN_DOCS,
                    PHRASE_MIN_OCCURRENCES,
                    left_key,
                    _CANDIDATE_FETCH_LIMIT,
                ),
            ).fetchall()
        options: list[str] = []
        for left_form, _occurrences, _documents, cng in rows:
            if parse_cng_set(cng) & right_cngs:
                # The candidate's supported agreeing CNG matches the
                # observed noun's supported morphology.
                options.append(f"{left_form} {right_key}")
        return tuple(options[:MAX_OPTIONS])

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

Schema v2 (order 051-a, R1) extends the aggregate with the grammar
route's evidence: per-(lemma, UPOS, form, features) attestation
distributions (``lemma_forms``) and adjacent (left-tag, right-tag)
pattern frequencies (``pattern_stats``).  The v1 contract above is
unchanged: a v1 index still opens, validates and serves
``word``/``phrase`` exactly as before; on a v1 index the v2 lookups
raise :class:`ColeslawIndexError` with the fixed label ``index
extension is unavailable`` (explicit - no silent degradation).  The
v2 lookups are:

- ``form_stats(form) -> tuple[int, int] | None`` - (occurrences,
  documents) of one casefolded lowercase form (v1 AND v2).
- ``analyses(form) -> tuple[LemmaForm, ...]`` - every stored
  lemma/UPOS/feature row of one form, hard-capped (v2).
- ``inflections(lemma, upos, *, case, gender, number, verbform,
  min_occurrences, limit) -> tuple[LemmaForm, ...]`` - bounded
  alternative inflections of ONE (lemma, upos); ``None`` feature
  filters are wildcards; ranking is attestation count then form; the
  whole new phrase is NEVER required to be attested (v2).
- ``pattern_count(left, right) -> int`` - exact (left-tag, right-tag)
  pattern frequency; a missing pattern is 0 (v2).
- ``schema_version`` - the accepted version (1 or 2).

All methods are pure lookups over the index; they never contact the
network and never see raw document text.
"""

from __future__ import annotations

import contextlib
import sqlite3
import stat
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

COLESLAW_INDEX_FORMAT = "coleslaw-index"
# v1 = the 050 word/phrase aggregate; v2 = v1 plus the lemma/POS/form/
# feature distributions and pattern frequencies (order 051-a, R1).
COLESLAW_SCHEMA_VERSION = 2
_SUPPORTED_SCHEMA_VERSIONS = ("1", "2")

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
# Hard row cap for analyses() (per-form rows are small; the cap makes
# the bound explicit).
ANALYSES_MAX_ROWS = 64
# Bounded inflection lookups: default fetch and hard cap.
INFLECTIONS_DEFAULT_LIMIT = 16
INFLECTIONS_MAX_LIMIT = 32

# Exact table schema the constructor validates before bind.
_WORD_STATS_COLUMNS = (
    "form", "occurrences", "documents", "groups", "upos", "lemma", "cng",
)
_PAIR_STATS_COLUMNS = (
    "left_form", "right_form", "occurrences", "documents",
    "left_lemma", "right_lemma", "cng",
)
_LEMMA_FORMS_COLUMNS = (
    "form", "lemma", "upos", "case", "gender", "number",
    "verbform", "degree", "occurrences", "documents",
)
_PATTERN_STATS_COLUMNS = (
    "left_upos", "left_case", "left_gender", "left_number",
    "left_verbform", "right_upos", "right_case", "right_gender",
    "right_number", "right_verbform", "occurrences",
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


@dataclass(frozen=True)
class LemmaForm:
    """One attested (form, lemma, UPOS, features) row (schema v2).

    Missing features are ``None``; ``occurrences`` is the attestation
    count of this exact row and ``documents`` the distinct-document
    support."""

    form: str
    lemma: str
    upos: str
    case: str | None
    gender: str | None
    number: str | None
    verbform: str | None
    degree: str | None
    occurrences: int
    documents: int


@dataclass(frozen=True)
class PatternTag:
    """One side of an adjacent pattern (schema v2): UPOS plus the
    present Case/Gender/Number/VerbForm features (``None`` = absent)."""

    upos: str
    case: str | None = None
    gender: str | None = None
    number: str | None = None
    verbform: str | None = None


# One bounded inflection row: (form, feats, occurrences) where feats is
# (Case, Gender, Number, VerbForm, Degree) - the candidate form's
# features for the caller's agreement match (order 051-a interface
# amendment; the prototype tag minus its UPOS, which the caller
# supplies as the group key).
Inflection = tuple[
    str, tuple[str | None, str | None, str | None, str | None, str | None], int
]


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
            version = meta.get("schema_version")
            if version not in _SUPPORTED_SCHEMA_VERSIONS:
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
            if version == "2":
                if not {"lemma_forms", "pattern_stats"} <= tables:
                    raise ColeslawIndexError("index tables are not acceptable")
                lemma_columns = tuple(
                    row[1]
                    for row in connection.execute("PRAGMA table_info(lemma_forms)")
                )
                pattern_columns = tuple(
                    row[1]
                    for row in connection.execute("PRAGMA table_info(pattern_stats)")
                )
                if (
                    lemma_columns != _LEMMA_FORMS_COLUMNS
                    or pattern_columns != _PATTERN_STATS_COLUMNS
                ):
                    raise ColeslawIndexError("index columns are not acceptable")
            self._schema_version = int(version)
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

    # ------------------------------------------------------------------
    # Schema v2 lookups (order 051-a, R1): the grammar route's
    # evidence.  v1 indexes refuse them explicitly (no silent
    # degradation); form_stats is the one v2 addition that also works
    # on v1 (pure word_stats).
    # ------------------------------------------------------------------

    @property
    def schema_version(self) -> int:
        """The accepted schema version of the bound index (1 or 2)."""
        return self._schema_version

    def _require_v2(self) -> None:
        if self._schema_version < 2:
            raise ColeslawIndexError("index extension is unavailable")

    def form_stats(self, form: str) -> tuple[int, int] | None:
        """(occurrences, documents) of one casefolded lowercase form.

        ``None`` for an unknown or non-lexical form.  A statistics
        lookup (casefolds; unlike the suggestion methods it does not
        abstain on capitalized input).  Available on v1 and v2.
        """
        if type(form) is not str:
            raise TypeError("form must be a string")
        key = form.casefold()
        if not _is_lexical(key) or len(key) > WORD_MAX_FORM_CODEPOINTS:
            return None
        with contextlib.closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT occurrences, documents FROM word_stats WHERE form = ?",
                (key,),
            ).fetchone()
        return (row[0], row[1]) if row is not None else None

    @staticmethod
    def _lemma_form(row: tuple[Any, ...]) -> LemmaForm:
        return LemmaForm(
            row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7],
            row[8], row[9],
        )

    def analyses(self, form: str) -> tuple[LemmaForm, ...]:
        """Every stored (lemma, UPOS, features) row of one form (v2).

        Deterministic order (lemma, upos, case, gender, number,
        verbform, degree, -occurrences), hard-capped at
        ``ANALYSES_MAX_ROWS``.  Exactly-lowercase lexical input only
        (as ``word``); v1 refuses with the fixed label.
        """
        if type(form) is not str:
            raise TypeError("form must be a string")
        if form != form.casefold() or not _is_lexical(form) \
                or len(form) > WORD_MAX_FORM_CODEPOINTS:
            return ()
        self._require_v2()
        with contextlib.closing(self._connect()) as connection:
            rows = connection.execute(
                "SELECT form, lemma, upos, \"case\", gender, number, "
                " verbform, degree, occurrences, documents FROM lemma_forms"
                " WHERE form = ? ORDER BY lemma ASC, upos ASC, \"case\" ASC,"
                " gender ASC, number ASC, verbform ASC, degree ASC,"
                " occurrences DESC, form ASC LIMIT ?",
                (form, ANALYSES_MAX_ROWS),
            ).fetchall()
        return tuple(self._lemma_form(row) for row in rows)

    def inflections(
        self,
        lemma: str,
        upos: str,
        *,
        case: str | None = None,
        gender: str | None = None,
        number: str | None = None,
        verbform: str | None = None,
        min_occurrences: int = 2,
        limit: int = INFLECTIONS_DEFAULT_LIMIT,
    ) -> tuple[Inflection, ...]:
        """Bounded alternative inflections of ONE (lemma, upos) (v2).

        Returns at most ``limit`` ``(form, feats, occurrences)`` triples
        (capped at ``INFLECTIONS_MAX_LIMIT``) where ``feats`` is
        ``(Case, Gender, Number, VerbForm, Degree)`` of the candidate
        form.  ``None`` feature filters are wildcards (no constraint);
        non-``None`` filters match exactly and therefore never match
        a stored NULL.  Rows need ``occurrences >=
        min_occurrences``; order is (-occurrences, form, case, gender,
        number, verbform, degree).  The attestation of the whole new
        phrase is never required; the caller ranks further.  v1 refuses
        with the fixed label.
        """
        if type(lemma) is not str or type(upos) is not str:
            raise TypeError("lemma and upos must be strings")
        for value in (case, gender, number, verbform):
            if value is not None and type(value) is not str:
                raise TypeError("feature filters must be strings or None")
        if type(min_occurrences) is not int or type(limit) is not int:
            raise TypeError("min_occurrences and limit must be ints")
        if min_occurrences < 1:
            raise ValueError("min_occurrences must be >= 1")
        if limit < 1:
            raise ValueError("limit must be >= 1")
        if not lemma or not upos:
            return ()
        self._require_v2()
        bounded_limit = min(limit, INFLECTIONS_MAX_LIMIT)
        sql = (
            "SELECT form, \"case\", gender, number, verbform, degree,"
            " occurrences FROM lemma_forms"
            " WHERE lemma = ? AND upos = ? AND occurrences >= ?"
        )
        params: list[Any] = [lemma, upos, min_occurrences]
        for column, value in (
            ("case", case),
            ("gender", gender),
            ("number", number),
            ("verbform", verbform),
        ):
            if value is None:
                continue  # wildcard: no constraint
            sql += f' AND \"{column}\" = ?'
            params.append(value)
        sql += (
            " ORDER BY occurrences DESC, form ASC, \"case\" ASC, gender ASC,"
            " number ASC, verbform ASC, degree ASC LIMIT ?"
        )
        params.append(bounded_limit)
        with contextlib.closing(self._connect()) as connection:
            rows = connection.execute(sql, params).fetchall()
        return tuple(
            (row[0], (row[1], row[2], row[3], row[4], row[5]), row[6])
            for row in rows
        )

    def pattern_count(self, left: PatternTag, right: PatternTag) -> int:
        """Exact (left-tag, right-tag) adjacent pattern frequency (v2).

        ``None`` features match stored NULLs; a missing pattern is 0.
        Wildcard matching over a bounded candidate tag set is the
        caller's job.  v1 refuses with the fixed label.
        """
        if type(left) is not PatternTag or type(right) is not PatternTag:
            raise TypeError("arguments must be PatternTag")
        self._require_v2()
        params = (
            left.upos, left.case, left.gender, left.number, left.verbform,
            right.upos, right.case, right.gender, right.number,
            right.verbform,
        )
        with contextlib.closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT occurrences FROM pattern_stats WHERE"
                " left_upos IS ? AND left_case IS ? AND left_gender IS ?"
                " AND left_number IS ? AND left_verbform IS ? AND"
                " right_upos IS ? AND right_case IS ? AND right_gender IS ?"
                " AND right_number IS ? AND right_verbform IS ?",
                params,
            ).fetchone()
        return row[0] if row is not None else 0

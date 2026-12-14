"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE. COLESLAW index.

Order 050-a secondary acceptance: the optional offline COLESLAW aggregate
(``build_coleslaw.py`` builder, pyarrow-only, no proxy dependency) and the
read-only bounded runtime index (``coleslaw_index.py``).  The builder is
exercised at its pure seams - document allowlist/membership filtering,
token/word eligibility, adjacency-only agreement aggregation, material
(>=1%) groups, singleton-CNG noise filtering, pair pruning and the atomic
versioned write - and the runtime contract end to end on synthetic
aggregate data (constructor schema validation, ``word`` hapax/typo policy
with the >=2-docs attestation rule and the lowercase-only input rule,
``phrase`` supported-CNG-set abstain/offer policy, determinism,
thread-safety) and the schema-v2 extension (order 051-a, R1):
``lemma_forms``/``pattern_stats`` aggregation, retention, the v2
reader lookups (``analyses``, ``inflections``, ``pattern_count``,
``form_stats``, ``schema_version``) and the v1/v2 validation split.
No pyarrow import, no network, no real corpus in this
file (the real ``--sample 100`` build is the qualification evidence).
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import threading
import unittest
from collections.abc import Sequence
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from build_coleslaw import (  # noqa: E402
    BuildError,
    _dominant,
    _feature_row,
    _material_groups,
    aggregate_sentences,
    build,
    eligible_token,
    eligible_word,
    filter_documents,
    finalize_stats,
    main,
    supported_cng_set,
    write_index,
)
from coleslaw_index import (  # noqa: E402
    ANALYSES_MAX_ROWS,
    COLESLAW_INDEX_FORMAT,
    COLESLAW_SCHEMA_VERSION,
    ColeslawIndex,
    ColeslawIndexError,
    LemmaForm,
    PatternTag,
    _single_edit_variants,
    cng_of,
    parse_cng_set,
)

NOM_FEM = "Case=Nom|Gender=Fem|Number=Sing"
NOM_MASC = "Case=Nom|Gender=Masc|Number=Sing"
GEN_MASC = "Case=Gen|Gender=Masc|Number=Sing"
GEN_NEUT = "Case=Gen|Gender=Neut|Number=Sing"
GEN_FEM = "Case=Gen|Gender=Fem|Number=Sing"
GEN_FEM_PLUR = "Case=Gen|Gender=Fem|Number=Plur"
LOC_FEM = "Case=Loc|Gender=Fem|Number=Sing"

_SCOPE: dict[str, Any] = {
    "members": ["sp_courts"],
    "sample": None,
    "shards_scanned": 1,
    "shards_used": 1,
    "shards_skipped_incomplete": 0,
    "shards_skipped_no_admitted": 0,
    "documents_admitted": 1,
    "documents_excluded": {},
    "sentences_used": 1,
    "forms_total": 1,
    "pairs_retained": 0,
    "schema": COLESLAW_SCHEMA_VERSION,
    "lemma_form_rows": 0,
    "pattern_rows": 0,
    "pyarrow": None,
}


def _word_row(
    form: str,
    occ: int,
    docs: int,
    groups: int = 1,
    upos: str = "NOUN",
    lemma: str | None = None,
    cng: str | None = None,
) -> tuple[Any, ...]:
    return (form, occ, docs, groups, upos, lemma or form, cng)


def _pair_row(
    left: str,
    right: str,
    occ: int,
    docs: int,
    left_lemma: str | None,
    cng: str | None = None,
) -> tuple[Any, ...]:
    return (left, right, occ, docs, left_lemma, right, cng)


def _make_index(
    tmp: Path,
    word_rows: list[tuple[Any, ...]],
    pair_rows: list[tuple[Any, ...]],
    lemma_form_rows: Sequence[tuple[Any, ...]] = (),
    pattern_rows: Sequence[tuple[Any, ...]] = (),
) -> Path:
    out = tmp / "idx.sqlite"
    scope = dict(_SCOPE)
    scope["forms_total"] = len(word_rows)
    scope["pairs_retained"] = len(pair_rows)
    scope["lemma_form_rows"] = len(lemma_form_rows)
    scope["pattern_rows"] = len(pattern_rows)
    write_index(word_rows, pair_rows, lemma_form_rows, pattern_rows, scope, out)
    return out


# The .word fixture: "aple" is unknown; the attested single-edit
# neighbours rank apple > ale > pale > apel > apse > apl > ple, and
# "aplee" is a hapax (1 document) alternative that must be excluded.
_WORD_ROWS_A: list[tuple[Any, ...]] = [
    _word_row("apple", 10, 3, lemma="jabolko"),
    _word_row("ale", 5, 2),
    _word_row("pale", 3, 2, upos="ADJ", lemma="bled"),
    _word_row("apel", 2, 2),
    _word_row("apse", 2, 2),
    _word_row("ple", 1, 2),
    _word_row("apl", 1, 2),
    _word_row("aplee", 1, 1),
    _word_row("sporna", 100, 10, upos="ADJ", lemma="sporen", cng=NOM_FEM),
    _word_row("zroc", 1, 1),
    _word_row("zro", 3, 2),
    _word_row("qwee", 1, 1),
]

# The .phrase fixture: "spornega" (Masc/Neut supported) + "odločbe"
# (Fem, Gen+Loc supported) have no compatible intersection; the
# candidates exercise docs/occ pruning, CNG matching, NULL left_lemma
# and the never-original rule.
_PHRASE_WORDS: list[tuple[Any, ...]] = [
    _word_row(
        "spornega", 30, 5, upos="ADJ", lemma="sporen",
        cng=f"{GEN_MASC};{GEN_NEUT}",
    ),
    _word_row(
        "odločbe", 40, 9, lemma="odločba", cng=f"{GEN_FEM};{LOC_FEM}",
    ),
]
_PHRASE_PAIRS: list[tuple[Any, ...]] = [
    _pair_row("sporni", "odločbe", 9, 3, "sporen", cng=GEN_FEM),
    _pair_row(
        "sporne", "odločbe", 7, 2, "sporen", cng=f"{GEN_FEM};{LOC_FEM}",
    ),
    _pair_row("sporna", "odločbe", 12, 4, "sporen", cng=NOM_FEM),
    _pair_row("spornih", "odločbe", 2, 1, "sporen", cng=GEN_FEM),
    _pair_row("sporen", "odločbe", 5, 2, None, cng=GEN_FEM),
    _pair_row("spornega", "odločbe", 6, 3, "sporen", cng=GEN_FEM),
]


def _lemma_form_row(
    form: str,
    lemma: str,
    upos: str,
    case: str | None,
    gender: str | None,
    number: str | None,
    verbform: str | None,
    degree: str | None,
    occ: int,
    docs: int,
) -> tuple[Any, ...]:
    return (form, lemma, upos, case, gender, number, verbform, degree, occ, docs)


def _pattern_row(
    left: tuple[Any, ...], right: tuple[Any, ...], occ: int,
) -> tuple[Any, ...]:
    return (*left, *right, occ)


# Schema-v2 fixture: one (lemma, upos) group with distinct feature
# combinations, a hapax row (excluded at the default min_occurrences)
# and NULL-feature rows (wildcard/NULL-match evidence).
_V2_LEMMA_FORMS: list[tuple[Any, ...]] = [
    _lemma_form_row("sporne", "sporen", "ADJ", "Nom", "Fem", "Sing", None, None, 30, 9),
    _lemma_form_row("sporna", "sporen", "ADJ", "Nom", "Fem", "Sing", None, None, 25, 7),
    _lemma_form_row("spornega", "sporen", "ADJ", "Gen", "Masc", "Sing", None, None, 12, 5),
    _lemma_form_row("spornega", "sporen", "ADJ", "Gen", "Neut", "Sing", None, None, 7, 3),
    _lemma_form_row("spornih", "sporen", "ADJ", "Gen", "Fem", "Plur", None, None, 8, 4),
    _lemma_form_row("sporel", "sporen", "ADJ", None, None, None, "Part", None, 5, 2),
    _lemma_form_row("sporel", "sporen", "ADJ", "Nom", None, None, None, None, 4, 2),
    _lemma_form_row("sporednejša", "sporen", "ADJ", None, "Fem", "Sing", None, "Cmp", 4, 2),
    _lemma_form_row("sporen", "sporen", "ADJ", "Nom", "Masc", "Sing", None, None, 1, 1),
]
_V2_PATTERNS: list[tuple[Any, ...]] = [
    _pattern_row(("ADJ", "Gen", "Fem", "Sing", None), ("NOUN", "Gen", "Fem", "Sing", None), 42),
    _pattern_row(("ADJ", "Gen", "Masc", "Sing", None), ("NOUN", "Gen", "Masc", "Sing", None), 9),
    _pattern_row(("VERB", None, None, "Sing", "Part"), ("NOUN", "Acc", "Fem", "Sing", None), 7),
    _pattern_row(("ADP", "Loc", None, None, None), ("NOUN", "Loc", "Fem", "Sing", None), 3),
]


def _make_v1_index(tmp: Path) -> Path:
    """A genuine v1-layout file (no v2 tables, schema_version "1")."""
    out = tmp / "v1.sqlite"
    connection = sqlite3.connect(out)
    connection.executescript(
        """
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
        """
    )
    connection.execute(
        "INSERT INTO meta VALUES ('index_format', ?)", (COLESLAW_INDEX_FORMAT,)
    )
    connection.execute("INSERT INTO meta VALUES ('schema_version', '1')")
    connection.execute(
        "INSERT INTO word_stats VALUES (?,?,?,?,?,?,?)",
        ("odločbe", 40, 9, 1, "NOUN", "odločba", GEN_FEM),
    )
    connection.commit()
    connection.close()
    return out


class TestCngHelpers(unittest.TestCase):
    def test_cng_of_orders_and_drops_extra_keys(self) -> None:
        self.assertEqual(
            cng_of("Degree=Pos|Case=Nom|Gender=Neut|Number=Sing"),
            "Case=Nom|Gender=Neut|Number=Sing",
        )

    def test_cng_of_missing_parts(self) -> None:
        self.assertIsNone(cng_of("Case=Nom|Number=Sing"))
        self.assertIsNone(cng_of("Case=Nom"))
        self.assertIsNone(cng_of(""))
        self.assertIsNone(cng_of(None))

    def test_cng_of_malformed(self) -> None:
        self.assertIsNone(cng_of("Case=Nom|Gender=|Number=Sing"))
        self.assertIsNone(cng_of("Case=Nom|Case=Gen|Gender=Fem|Number=Sing"))
        self.assertIsNone(cng_of("garbage"))

    def test_parse_cng_set(self) -> None:
        self.assertEqual(
            parse_cng_set(f"{GEN_FEM};{LOC_FEM}"), frozenset({GEN_FEM, LOC_FEM})
        )
        self.assertEqual(parse_cng_set(None), frozenset())
        self.assertEqual(parse_cng_set(""), frozenset())
        self.assertEqual(parse_cng_set("a;;b"), frozenset({"a", "b"}))

    def test_single_edit_variants(self) -> None:
        variants = _single_edit_variants("aple")
        self.assertIn("apple", variants)  # insertion
        self.assertIn("ple", variants)  # deletion
        self.assertIn("apel", variants)  # transposition
        self.assertNotIn("aple", variants)
        self.assertNotIn("sporna", variants)


class TestIndexValidation(unittest.TestCase):
    def setUp(self) -> None:
        import tempfile

        self._tmp = tempfile.TemporaryDirectory(prefix="coleslaw-test-")
        self.tmp = Path(self._tmp.name)
        self.ok = _make_index(self.tmp, list(_WORD_ROWS_A), [])

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _reject(self, path: Path) -> None:
        with self.assertRaises(ColeslawIndexError):
            ColeslawIndex(path)

    def test_missing_file(self) -> None:
        self._reject(self.tmp / "nope.sqlite")

    def test_directory(self) -> None:
        self._reject(self.tmp)

    def test_junk_bytes(self) -> None:
        junk = self.tmp / "junk.sqlite"
        junk.write_bytes(b"NOT A SQLITE DATABASE AT ALL")
        self._reject(junk)

    def test_symlink(self) -> None:
        link = self.tmp / "link.sqlite"
        os.symlink(self.ok, link)
        self._reject(link)

    def test_hardlink(self) -> None:
        hard = self.tmp / "hard.sqlite"
        os.link(self.ok, hard)
        self._reject(hard)

    def test_tampered_format_meta(self) -> None:
        connection = sqlite3.connect(self.ok)
        connection.execute(
            "UPDATE meta SET value = 'other' WHERE key = 'index_format'"
        )
        connection.commit()
        connection.close()
        self._reject(self.ok)

    def test_wrong_schema_version(self) -> None:
        connection = sqlite3.connect(self.ok)
        connection.execute(
            "UPDATE meta SET value = '3' WHERE key = 'schema_version'"
        )
        connection.commit()
        connection.close()
        self._reject(self.ok)

    def test_missing_table(self) -> None:
        connection = sqlite3.connect(self.ok)
        connection.execute("DROP TABLE pair_stats")
        connection.commit()
        connection.close()
        self._reject(self.ok)

    def test_wrong_columns(self) -> None:
        connection = sqlite3.connect(self.ok)
        connection.execute("ALTER TABLE word_stats ADD COLUMN extra TEXT")
        connection.commit()
        connection.close()
        self._reject(self.ok)

    def test_valid_index_opens(self) -> None:
        index = ColeslawIndex(self.ok)
        self.assertEqual(index.word("aple")[:2], ("apple", "ale"))


class TestWord(unittest.TestCase):
    def setUp(self) -> None:
        import tempfile

        self._tmp = tempfile.TemporaryDirectory(prefix="coleslaw-test-")
        self.tmp = Path(self._tmp.name)
        self.index = ColeslawIndex(_make_index(self.tmp, list(_WORD_ROWS_A), []))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_ranking_bound_and_hapax_alternative_excluded(self) -> None:
        # apple(3 docs) > ale(2/5) > pale(2/3) > apel(2/2) > apse(2/2);
        # hapax "aplee" is excluded, the original is never returned.
        self.assertEqual(
            self.index.word("aple"), ("apple", "ale", "pale", "apel")
        )

    def test_supported_target_abstains(self) -> None:
        self.assertEqual(self.index.word("sporna"), ())
        self.assertEqual(self.index.word("ale"), ())
        self.assertEqual(self.index.word("apple"), ())

    def test_hapax_target_is_still_a_candidate(self) -> None:
        self.assertEqual(self.index.word("zroc"), ("zro",))

    def test_only_hapax_alternatives_abstains(self) -> None:
        self.assertEqual(self.index.word("qwe"), ())

    def test_capitalized_input_abstains(self) -> None:
        self.assertEqual(self.index.word("Aple"), ())
        self.assertEqual(self.index.word("Apple"), ())

    def test_non_lexical_and_oversize(self) -> None:
        self.assertEqual(self.index.word(""), ())
        self.assertEqual(self.index.word("odlo čba"), ())
        self.assertEqual(self.index.word("odloč-ba"), ())
        self.assertEqual(self.index.word("a" * 33), ())
        self.assertEqual(self.index.word("q"), ())

    def test_never_returns_original(self) -> None:
        self.assertNotIn("aple", self.index.word("aple"))

    def test_non_string(self) -> None:
        with self.assertRaises(TypeError):
            self.index.word(123)  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            self.index.word(None)  # type: ignore[arg-type]

    def test_deterministic(self) -> None:
        self.assertEqual(self.index.word("aple"), self.index.word("aple"))

    def test_original_hapax_form_still_never_returned(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory(prefix="coleslaw-test-") as name:
            tmp = Path(name)
            index = ColeslawIndex(
                _make_index(
                    tmp,
                    [_word_row("aple", 1, 1), _word_row("ape", 2, 2)],
                    [],
                )
            )
            self.assertEqual(index.word("aple"), ("ape",))


class TestPhrase(unittest.TestCase):
    def setUp(self) -> None:
        import tempfile

        self._tmp = tempfile.TemporaryDirectory(prefix="coleslaw-test-")
        self.tmp = Path(self._tmp.name)
        self.index = ColeslawIndex(
            _make_index(self.tmp, list(_PHRASE_WORDS), list(_PHRASE_PAIRS))
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_positive_agreeing_candidates_only(self) -> None:
        # "sporna" fails the CNG match, "spornih" the docs floor,
        # "sporen" has NULL left_lemma, the original is excluded.
        self.assertEqual(
            self.index.phrase("spornega", "odločbe"),
            ("sporni odločbe", "sporne odločbe"),
        )

    def test_compatible_intersection_abstains(self) -> None:
        import tempfile

        words = [
            _word_row(
                "spornega", 30, 5, upos="ADJ", lemma="sporen",
                cng=f"{GEN_MASC};{GEN_NEUT}",
            ),
            _word_row(
                "odločbe", 40, 9, lemma="odločba",
                cng=f"{GEN_MASC};{GEN_FEM}",
            ),
        ]
        with tempfile.TemporaryDirectory(prefix="coleslaw-test-") as name:
            index = ColeslawIndex(
                _make_index(Path(name), words, list(_PHRASE_PAIRS))
            )
            self.assertEqual(index.phrase("spornega", "odločbe"), ())

    def test_unknown_words_abstain(self) -> None:
        self.assertEqual(self.index.phrase("neznan", "odločbe"), ())
        self.assertEqual(self.index.phrase("spornega", "neznan"), ())

    def test_roles_not_adj_noun(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory(prefix="coleslaw-test-") as name:
            left_noun = [
                _word_row(
                    "spornega", 30, 5, upos="NOUN", lemma="sporen",
                    cng=GEN_MASC,
                ),
                _word_row(
                    "odločbe", 40, 9, lemma="odločba", cng=GEN_FEM,
                ),
            ]
            index = ColeslawIndex(_make_index(Path(name), left_noun, []))
            self.assertEqual(index.phrase("spornega", "odločbe"), ())

    def test_multi_group_abstains(self) -> None:
        import tempfile

        words = [
            _word_row(
                "spornega", 30, 5, groups=2, upos="ADJ", lemma="sporen",
                cng=GEN_MASC,
            ),
            _word_row(
                "odločbe", 40, 9, lemma="odločba", cng=GEN_FEM,
            ),
        ]
        with tempfile.TemporaryDirectory(prefix="coleslaw-test-") as name:
            index = ColeslawIndex(_make_index(Path(name), words, []))
            self.assertEqual(index.phrase("spornega", "odločbe"), ())

    def test_empty_supported_cng_abstains(self) -> None:
        import tempfile

        words = [
            _word_row(
                "spornega", 30, 5, upos="ADJ", lemma="sporen", cng=GEN_MASC,
            ),
            _word_row("odločbe", 40, 9, lemma="odločba", cng=None),
        ]
        with tempfile.TemporaryDirectory(prefix="coleslaw-test-") as name:
            index = ColeslawIndex(_make_index(Path(name), words, []))
            self.assertEqual(index.phrase("spornega", "odločbe"), ())

    def test_capitalized_input_abstains(self) -> None:
        self.assertEqual(self.index.phrase("Spornega", "odločbe"), ())
        self.assertEqual(self.index.phrase("spornega", "Odločbe"), ())

    def test_non_lexical_abstains(self) -> None:
        self.assertEqual(self.index.phrase("spornega", "odločbe."), ())
        self.assertEqual(self.index.phrase("spornega", ""), ())

    def test_non_string(self) -> None:
        with self.assertRaises(TypeError):
            self.index.phrase(1, "odločbe")  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            self.index.phrase("spornega", None)  # type: ignore[arg-type]

    def test_bounded_to_max_options(self) -> None:
        import tempfile

        pairs = [
            _pair_row(f"l{i}", "odločbe", 2, 1 + i, "sporen", cng=GEN_FEM)
            for i in range(1, 7)
        ]
        with tempfile.TemporaryDirectory(prefix="coleslaw-test-") as name:
            index = ColeslawIndex(
                _make_index(Path(name), list(_PHRASE_WORDS), pairs)
            )
            options = index.phrase("spornega", "odločbe")
            self.assertEqual(len(options), 4)
            self.assertEqual(
                options,
                (
                    "l6 odločbe",
                    "l5 odločbe",
                    "l4 odločbe",
                    "l3 odločbe",
                ),
            )


def _doc(**over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "doc_key": "sp_courts:12",
        "member": "sp_courts",
        "source_line": 12,
        "family": "case",
        "category": "ordinary_case_law",
        "validity": "published_source_category",
        "body_sha256": "h1",
        "line_first": 1,
        "line_last": 100,
    }
    base.update(over)
    return base


class TestFilterDocuments(unittest.TestCase):
    def test_admits_valid_document(self) -> None:
        admitted, excluded = filter_documents([_doc()])
        self.assertEqual(len(admitted), 1)
        self.assertEqual(excluded, {})

    def test_unknown_member(self) -> None:
        admitted, excluded = filter_documents([_doc(member="sp_claims")])
        self.assertEqual(admitted, [])
        self.assertEqual(excluded, {"unknown_member": 1})

    def test_draft_or_invalid_by_validity(self) -> None:
        admitted, excluded = filter_documents(
            [_doc(validity="draft_source_category")]
        )
        self.assertEqual(admitted, [])
        self.assertEqual(excluded, {"draft_or_invalid": 1})

    def test_draft_or_invalid_by_category(self) -> None:
        admitted, excluded = filter_documents(
            [_doc(category="draft_regulations")]
        )
        self.assertEqual(admitted, [])
        self.assertEqual(excluded, {"draft_or_invalid": 1})

    def test_category_mismatch(self) -> None:
        admitted, excluded = filter_documents(
            [_doc(category="constitutional_court")]
        )
        self.assertEqual(admitted, [])
        self.assertEqual(excluded, {"category_mismatch": 1})

    def test_null_body(self) -> None:
        admitted, excluded = filter_documents(
            [_doc(body_sha256=None), _doc(body_sha256="")]
        )
        self.assertEqual(admitted, [])
        self.assertEqual(excluded, {"null_body": 2})

    def test_line_range(self) -> None:
        admitted, excluded = filter_documents(
            [
                _doc(source_line=101),
                _doc(source_line="12"),
                _doc(line_first=None),
            ]
        )
        self.assertEqual(admitted, [])
        self.assertEqual(excluded, {"line_range": 3})

    def test_doc_key_mismatch(self) -> None:
        admitted, excluded = filter_documents([_doc(doc_key="sp_courts:99")])
        self.assertEqual(admitted, [])
        self.assertEqual(excluded, {"doc_key_mismatch": 1})

    def test_duplicate_body_first_wins_and_state_carries(self) -> None:
        seen: set[str] = set()
        admitted, excluded = filter_documents(
            [_doc(), _doc(source_line=13, doc_key="sp_courts:13")], seen
        )
        self.assertEqual(len(admitted), 1)
        self.assertEqual(excluded, {"duplicate_body": 1})
        admitted2, excluded2 = filter_documents(
            [_doc(source_line=14, doc_key="sp_courts:14")], seen
        )
        self.assertEqual(admitted2, [])
        self.assertEqual(excluded2, {"duplicate_body": 1})

    def test_usrs_member_allowed(self) -> None:
        admitted, excluded = filter_documents(
            [
                _doc(
                    member="usrs",
                    category="constitutional_court",
                    doc_key="usrs:5",
                    source_line=5,
                )
            ]
        )
        self.assertEqual(len(admitted), 1)
        self.assertEqual(excluded, {})

    def test_mixed_reasons_counted(self) -> None:
        admitted, excluded = filter_documents(
            [
                _doc(),
                _doc(member="pisrs"),
                _doc(validity="invalid_source_category"),
                _doc(body_sha256=None),
            ]
        )
        self.assertEqual(len(admitted), 1)
        self.assertEqual(
            excluded, {"unknown_member": 1, "draft_or_invalid": 1, "null_body": 1}
        )


def _word(
    surface: str = "x",
    lemma: str = "lem",
    upos: str = "NOUN",
    feats: str | None = None,
) -> dict[str, Any]:
    return {
        "id": 1,
        "surface": surface,
        "lemma": lemma,
        "upos": upos,
        "xpos": None,
        "feats": feats,
    }


def _token(
    surface: str = "x",
    start: int = 0,
    end: int = 1,
    words: list[dict[str, Any]] | None = None,
    markup: bool = False,
) -> dict[str, Any]:
    return {
        "surface": surface,
        "start": start,
        "end": end,
        "misc": None,
        "markup": markup,
        "words": words if words is not None else [_word(surface)],
    }


class TestEligibility(unittest.TestCase):
    def test_eligible_token(self) -> None:
        self.assertTrue(eligible_token(_token("odločba", 0, 7)))

    def test_markup_tokens_rejected(self) -> None:
        self.assertFalse(eligible_token(_token("odločba", 0, 7, markup=True)))
        token = _token("odločba", 0, 7)
        token["markup"] = None
        self.assertFalse(eligible_token(token))

    def test_bad_offsets_rejected(self) -> None:
        self.assertFalse(eligible_token(_token("odločba", 7, 0)))
        self.assertFalse(eligible_token(_token("odločba", -1, 3)))
        self.assertFalse(eligible_token(_token("odločba", 3, 3)))
        token = _token("odločba", 0, 7)
        token["start"] = "0"
        self.assertFalse(eligible_token(token))

    def test_punctuation_rejected(self) -> None:
        self.assertFalse(eligible_token(_token("odločba.", 0, 8)))

    def test_eligible_word(self) -> None:
        self.assertIsNotNone(eligible_word(_word("odločba")))
        self.assertIsNone(eligible_word(_word("odločba", lemma="")))
        self.assertIsNone(eligible_word(_word("odločba", upos="")))
        self.assertIsNone(eligible_word(_word("12")))
        self.assertIsNone(eligible_word(_word("odločba ")))


class TestAggregateSentences(unittest.TestCase):
    def test_agreeing_pair_counted(self) -> None:
        words, pairs, _lemma_forms, _patterns = aggregate_sentences(
            [
                (
                    "d1",
                    [
                        _token(
                            "spornega", 0, 8,
                            [_word("spornega", "sporen", "ADJ", NOM_FEM)],
                        ),
                        _token(
                            "odločbe", 8, 15,
                            [_word("odločbe", "odločba", "NOUN", NOM_FEM)],
                        ),
                    ],
                )
            ]
        )
        self.assertIn("spornega", words)
        self.assertEqual(
            pairs[("spornega", "odločbe")]["cngs"], {NOM_FEM: 1}
        )
        self.assertEqual(pairs[("spornega", "odločbe")]["docs"], {"d1"})

    def test_disagreeing_not_counted(self) -> None:
        _words, pairs, _lemma_forms, _patterns = aggregate_sentences(
            [
                (
                    "d1",
                    [
                        _token(
                            "spornega", 0, 8,
                            [_word("spornega", "sporen", "ADJ", GEN_MASC)],
                        ),
                        _token(
                            "odločbe", 8, 15,
                            [_word("odločbe", "odločba", "NOUN", GEN_FEM)],
                        ),
                    ],
                )
            ]
        )
        self.assertEqual(pairs, {})

    def test_incomplete_morphology_not_counted(self) -> None:
        _words, pairs, _lemma_forms, _patterns = aggregate_sentences(
            [
                (
                    "d1",
                    [
                        _token(
                            "spornega", 0, 8,
                            [_word("spornega", "sporen", "ADJ", "Case=Nom")],
                        ),
                        _token(
                            "odločbe", 8, 15,
                            [_word("odločbe", "odločba", "NOUN", "Case=Nom")],
                        ),
                    ],
                )
            ]
        )
        self.assertEqual(pairs, {})

    def test_adjacency_broken_by_punctuation(self) -> None:
        _words, pairs, _lemma_forms, _patterns = aggregate_sentences(
            [
                (
                    "d1",
                    [
                        _token(
                            "spornega", 0, 8,
                            [_word("spornega", "sporen", "ADJ", NOM_FEM)],
                        ),
                        _token(",", 8, 9, words=[]),
                        _token(
                            "odločbe", 9, 16,
                            [_word("odločbe", "odločba", "NOUN", NOM_FEM)],
                        ),
                    ],
                )
            ]
        )
        self.assertEqual(pairs, {})

    def test_adjacency_broken_by_markup(self) -> None:
        _words, pairs, _lemma_forms, _patterns = aggregate_sentences(
            [
                (
                    "d1",
                    [
                        _token(
                            "spornega", 0, 8,
                            [_word("spornega", "sporen", "ADJ", NOM_FEM)],
                        ),
                        _token("«", 8, 9, markup=True),
                        _token(
                            "odločbe", 9, 16,
                            [_word("odločbe", "odločba", "NOUN", NOM_FEM)],
                        ),
                    ],
                )
            ]
        )
        self.assertEqual(pairs, {})

    def test_multiword_token_skipped_and_breaks_pair(self) -> None:
        words, pairs, _lemma_forms, _patterns = aggregate_sentences(
            [
                (
                    "d1",
                    [
                        _token(
                            "bled", 0, 4,
                            [_word("bled", "bled", "ADJ", NOM_MASC)],
                        ),
                        _token(
                            "bela hiša", 4, 13,
                            [
                                _word("bela", "bled", "ADJ"),
                                _word("hiša", "hiša", "NOUN"),
                            ],
                        ),
                        _token(
                            "dom", 13, 16, [_word("dom", "dom", "NOUN")],
                        ),
                    ],
                )
            ]
        )
        self.assertNotIn("bela", words)
        self.assertNotIn("hiša", words)
        self.assertIn("bled", words)
        self.assertIn("dom", words)
        self.assertEqual(pairs, {})

    def test_cross_sentence_rows_never_pair(self) -> None:
        words, pairs, _lemma_forms, _patterns = aggregate_sentences(
            [
                (
                    "d1",
                    [
                        _token(
                            "bled", 0, 4,
                            [_word("bled", "bled", "ADJ", NOM_MASC)],
                        )
                    ],
                ),
                (
                    "d1",
                    [
                        _token(
                            "dom", 0, 3,
                            [_word("dom", "dom", "NOUN", NOM_MASC)],
                        )
                    ],
                ),
            ]
        )
        self.assertEqual(pairs, {})
        self.assertIn("bled", words)
        self.assertIn("dom", words)

    def test_noun_before_adjective_not_a_pair(self) -> None:
        _words, pairs, _lemma_forms, _patterns = aggregate_sentences(
            [
                (
                    "d1",
                    [
                        _token(
                            "dom", 0, 3, [_word("dom", "dom", "NOUN", NOM_MASC)],
                        ),
                        _token(
                            "bled", 3, 7,
                            [_word("bled", "bled", "ADJ", NOM_MASC)],
                        ),
                    ],
                )
            ]
        )
        self.assertEqual(pairs, {})

    def test_casefold_and_document_support(self) -> None:
        words, _pairs, _lemma_forms, _patterns = aggregate_sentences(
            [
                (
                    "d1",
                    [
                        _token(
                            "Sporna", 0, 6,
                            [_word("Sporna", "sporen", "ADJ", NOM_FEM)],
                        )
                    ],
                ),
                (
                    "d2",
                    [
                        _token(
                            "SPORNA", 0, 6,
                            [_word("SPORNA", "sporen", "ADJ", NOM_FEM)],
                        )
                    ],
                ),
            ]
        )
        entry = words["sporna"]
        self.assertEqual(entry["occ"], 2)
        self.assertEqual(entry["docs"], {"d1", "d2"})
        self.assertEqual(entry["groups"][("sporen", "ADJ")], {NOM_FEM: 2})


class TestMaterialGroupsAndDominant(unittest.TestCase):
    def test_noise_group_below_one_percent_excluded(self) -> None:
        # The measured "odločbe" shape: 396505+2 scaled to 199+1.
        groups: dict[tuple[str, str], dict[str | None, int]] = {
            ("odločba", "NOUN"): {GEN_FEM: 199},
            ("odločbe", "NOUN"): {GEN_FEM: 1},
        }
        material = _material_groups(groups, 200)
        self.assertEqual(set(material), {("odločba", "NOUN")})

    def test_genuine_two_groups(self) -> None:
        groups: dict[tuple[str, str], dict[str | None, int]] = {
            ("a", "ADJ"): {NOM_FEM: 100},
            ("b", "NOUN"): {NOM_FEM: 100},
        }
        self.assertEqual(len(_material_groups(groups, 200)), 2)

    def test_one_percent_share_is_material(self) -> None:
        groups: dict[tuple[str, str], dict[str | None, int]] = {
            ("a", "ADJ"): {NOM_FEM: 98},
            ("b", "NOUN"): {NOM_FEM: 2},
        }
        self.assertEqual(len(_material_groups(groups, 100)), 2)

    def test_all_noise_falls_back_to_largest(self) -> None:
        groups: dict[tuple[str, str], dict[str | None, int]] = {
            (f"l{i:03d}", "ADJ"): {NOM_FEM: 1} for i in range(101)
        }
        material = _material_groups(groups, 101)
        self.assertEqual(set(material), {("l100", "ADJ")})

    def test_dominant_allows_none_cng_for_verbs(self) -> None:
        verb: dict[tuple[str, str], dict[str | None, int]] = {
            ("hodil", "VERB"): {None: 3},
        }
        self.assertEqual(_dominant(verb), ("VERB", "hodil", None))

    def test_dominant_deterministic(self) -> None:
        # The largest-total group wins; a tie is broken by (upos, lemma).
        groups: dict[tuple[str, str], dict[str | None, int]] = {
            ("a", "ADJ"): {NOM_FEM: 5},
            ("b", "NOUN"): {NOM_FEM: 3},
        }
        self.assertEqual(_dominant(groups)[:2], ("ADJ", "a"))
        groups = {
            ("a", "ADJ"): {NOM_FEM: 5},
            ("b", "NOUN"): {NOM_FEM: 5},
        }
        self.assertEqual(_dominant(groups)[:2], ("NOUN", "b"))


class TestSupportedCngSet(unittest.TestCase):
    def test_singletons_and_none_excluded(self) -> None:
        self.assertEqual(
            supported_cng_set({GEN_FEM: 2, LOC_FEM: 1, None: 9}), GEN_FEM
        )

    def test_all_singletons_empty(self) -> None:
        self.assertIsNone(supported_cng_set({GEN_FEM: 1, None: 4}))

    def test_sorted_join(self) -> None:
        self.assertEqual(
            supported_cng_set({LOC_FEM: 2, GEN_FEM: 3, GEN_FEM_PLUR: 2}),
            f"{GEN_FEM_PLUR};{GEN_FEM};{LOC_FEM}",
        )


class TestFinalizeStats(unittest.TestCase):
    def _aggregates(self) -> tuple[
        dict[str, dict[str, Any]],
        dict[tuple[str, str], dict[str, Any]],
        dict[tuple[Any, ...], dict[str, Any]],
        dict[tuple[Any, ...], int],
    ]:
        words: dict[str, dict[str, Any]] = {
            "odločbe": {
                "docs": {"d1", "d2"},
                "occ": 200,
                "groups": {
                    ("odločba", "NOUN"): {GEN_FEM: 198, LOC_FEM: 1},
                    ("odločbe", "NOUN"): {GEN_FEM: 1},
                },
            },
            "sporne": {
                "docs": {"d1", "d2"},
                "occ": 2,
                "groups": {("sporen", "ADJ"): {NOM_FEM: 2}},
            },
            "bled": {
                "docs": {"d4", "d5"},
                "occ": 2,
                "groups": {("bled", "ADJ"): {GEN_MASC: 2}},
            },
            "dom": {
                "docs": {"d4", "d5"},
                "occ": 2,
                "groups": {("dom", "NOUN"): {GEN_MASC: 2}},
            },
        }
        pairs: dict[tuple[str, str], dict[str, Any]] = {
            ("sporne", "odločbe"): {
                "docs": {"d1", "d2"}, "occ": 2, "cngs": {NOM_FEM: 2},
            },
            ("bled", "dom"): {
                "docs": {"d4", "d5"}, "occ": 2, "cngs": {GEN_MASC: 2},
            },
            ("bled", "stena"): {
                "docs": {"d4"}, "occ": 1, "cngs": {GEN_MASC: 1},
            },
        }
        lemma_forms: dict[tuple[Any, ...], dict[str, Any]] = {
            (
                "odločbe", "odločba", "NOUN", "Gen", "Fem", "Sing", None, None,
            ): {"docs": {"d1", "d2"}, "occ": 198},
            (
                "odločbe", "odločba", "NOUN", "Loc", "Fem", "Sing", None, None,
            ): {"docs": {"d1"}, "occ": 1},
            (
                "odločbe", "odločbe", "NOUN", "Gen", "Fem", "Sing", None, None,
            ): {"docs": {"d2"}, "occ": 1},
            (
                "sporne", "sporen", "ADJ", "Nom", "Fem", "Sing", None, None,
            ): {"docs": {"d1", "d2"}, "occ": 2},
        }
        patterns: dict[tuple[Any, ...], int] = {
            (
                "ADJ", "Nom", "Fem", "Sing", None,
                "NOUN", "Gen", "Fem", "Sing", None,
            ): 2,
            (
                "ADJ", "Gen", "Masc", "Sing", None,
                "NOUN", "Gen", "Masc", "Sing", None,
            ): 2,
            (
                "ADJ", "Gen", "Masc", "Sing", None,
                "NOUN", "Gen", "Fem", "Sing", None,
            ): 1,
        }
        return words, pairs, lemma_forms, patterns

    def test_word_rows(self) -> None:
        word_rows, _pair_rows, _lf_rows, _pt_rows = finalize_stats(
            *self._aggregates()
        )
        by_form = {row[0]: row for row in word_rows}
        # The 1/200 noise lemma never makes the form ambiguous.
        self.assertEqual(
            by_form["odločbe"],
            ("odločbe", 200, 2, 1, "NOUN", "odločba", GEN_FEM),
        )
        self.assertEqual(
            by_form["sporne"],
            ("sporne", 2, 2, 1, "ADJ", "sporen", NOM_FEM),
        )
        self.assertEqual(
            [row[0] for row in word_rows], sorted(by_form)
        )

    def test_pair_rows(self) -> None:
        _word_rows, pair_rows, _lf_rows, _pt_rows = finalize_stats(
            *self._aggregates()
        )
        self.assertEqual(
            pair_rows,
            [
                ("bled", "dom", 2, 2, "bled", "dom", GEN_MASC),
                ("sporne", "odločbe", 2, 2, "sporen", "odločba", NOM_FEM),
            ],
        )

    def test_single_document_pair_pruned(self) -> None:
        # Covered by ("bled", "stena") in the fixture: dropped entirely.
        _word_rows, pair_rows, _lf_rows, _pt_rows = finalize_stats(
            *self._aggregates()
        )
        self.assertNotIn(
            ("bled", "stena", 1, 1, "bled", "stena", GEN_MASC), pair_rows
        )

    def test_multi_group_left_lemma_null(self) -> None:
        words, pairs, _lemma_forms, _patterns = self._aggregates()
        words["bled"] = {
            "docs": {"d4", "d5"},
            "occ": 20,
            "groups": {
                ("bled", "ADJ"): {GEN_MASC: 10},
                ("bled2", "NOUN"): {NOM_MASC: 10},
            },
        }
        word_rows, pair_rows, _lf_rows, _pt_rows = finalize_stats(
            words, pairs, _lemma_forms, _patterns
        )
        by_form = {row[0]: row for row in word_rows}
        self.assertEqual(by_form["bled"][3], 2)
        self.assertIsNone(pair_rows[0][4])


class TestWriteIndex(unittest.TestCase):
    def setUp(self) -> None:
        import tempfile

        self._tmp = tempfile.TemporaryDirectory(prefix="coleslaw-test-")
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_valid_write_readable(self) -> None:
        out = _make_index(self.tmp, list(_WORD_ROWS_A), [])
        index = ColeslawIndex(out)
        self.assertEqual(index.word("aple")[:1], ("apple",))
        self.assertFalse(out.with_name(out.name + ".tmp").exists())

    def test_meta_scope_without_local_paths(self) -> None:
        out = _make_index(self.tmp, [], [])
        connection = sqlite3.connect(f"{out.as_uri()}?mode=ro", uri=True)
        meta = dict(connection.execute("SELECT key, value FROM meta"))
        connection.close()
        self.assertEqual(meta["index_format"], COLESLAW_INDEX_FORMAT)
        self.assertEqual(meta["schema_version"], str(COLESLAW_SCHEMA_VERSION))
        self.assertEqual(json.loads(meta["members"]), ["sp_courts"])
        self.assertNotIn("root", meta)

    def test_out_symlink_rejected_target_untouched(self) -> None:
        target = self.tmp / "real.sqlite"
        target.write_bytes(b"precious")
        link = self.tmp / "link.sqlite"
        os.symlink(target, link)
        with self.assertRaises(BuildError):
            write_index([], [], [], [], dict(_SCOPE), link)
        self.assertEqual(target.read_bytes(), b"precious")

    def test_out_directory_rejected(self) -> None:
        with self.assertRaises(BuildError):
            write_index([], [], [], [], dict(_SCOPE), self.tmp)

    def test_tmp_occupied(self) -> None:
        out = self.tmp / "idx.sqlite"
        out.with_name(out.name + ".tmp").write_bytes(b"occupied")
        with self.assertRaises(BuildError):
            write_index([], [], [], [], dict(_SCOPE), out)

    def test_missing_parent(self) -> None:
        with self.assertRaises(BuildError):
            write_index([], [], [], [], dict(_SCOPE), self.tmp / "no" / "idx.sqlite")

    def test_failed_write_cleans_tmp(self) -> None:
        out = self.tmp / "idx.sqlite"
        with self.assertRaises(sqlite3.Error):
            write_index([("only-one-column",)], [], [], [], dict(_SCOPE), out)
        self.assertFalse(out.with_name(out.name + ".tmp").exists())


class TestBuildGuards(unittest.TestCase):
    def setUp(self) -> None:
        import tempfile

        self._tmp = tempfile.TemporaryDirectory(prefix="coleslaw-test-")
        self.tmp = Path(self._tmp.name)
        self.out = self.tmp / "idx.sqlite"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_missing_root(self) -> None:
        with self.assertRaises(BuildError):
            build(self.tmp / "absent", self.out, None, 256)

    def test_missing_shards_root(self) -> None:
        with self.assertRaises(BuildError):
            build(self.tmp, self.out, None, 256)

    def test_sample_zero_rejected(self) -> None:
        (self.tmp / "output" / "shards" / "sp_courts").mkdir(parents=True)
        with self.assertRaises(BuildError):
            build(self.tmp, self.out, 0, 256)

    def test_no_admitted_documents(self) -> None:
        (self.tmp / "output" / "shards" / "sp_courts" / "sp_courts-0000000").mkdir(
            parents=True
        )
        with self.assertRaises(BuildError):
            build(self.tmp, self.out, None, 256)

    def test_main_rejects_bad_batch_size(self) -> None:
        self.assertEqual(
            main(
                ["--root", str(self.tmp), "--out", str(self.out),
                 "--batch-size", "0"]
            ),
            2,
        )

    def test_main_build_error_is_status_one(self) -> None:
        self.assertEqual(
            main(["--root", str(self.tmp / "absent"), "--out", str(self.out)]),
            1,
        )


class TestEndToEndSynthetic(unittest.TestCase):
    def setUp(self) -> None:
        import tempfile

        self._tmp = tempfile.TemporaryDirectory(prefix="coleslaw-test-")
        self.tmp = Path(self._tmp.name)
        rows = [
            (
                "sp_courts:1",
                [
                    _token(
                        "spornega", 0, 8,
                        [_word("spornega", "sporen", "ADJ", GEN_MASC)],
                    ),
                    _token(
                        "odločbe", 8, 15,
                        [_word("odločbe", "odločba", "NOUN", GEN_FEM)],
                    ),
                ],
            ),
            (
                "sp_courts:2",
                [
                    _token(
                        "spornega", 0, 8,
                        [_word("spornega", "sporen", "ADJ", GEN_MASC)],
                    ),
                    _token(
                        "odločbe", 8, 15,
                        [_word("odločbe", "odločba", "NOUN", GEN_FEM)],
                    ),
                ],
            ),
            (
                "sp_courts:3",
                [
                    _token(
                        "sporne", 0, 6,
                        [_word("sporne", "sporen", "ADJ", GEN_FEM)],
                    ),
                    _token(
                        "odločbe", 6, 13,
                        [_word("odločbe", "odločba", "NOUN", GEN_FEM)],
                    ),
                ],
            ),
            (
                "sp_courts:4",
                [
                    _token(
                        "sporne", 0, 6,
                        [_word("sporne", "sporen", "ADJ", GEN_FEM)],
                    ),
                    _token(
                        "odločbe", 6, 13,
                        [_word("odločbe", "odločba", "NOUN", GEN_FEM)],
                    ),
                ],
            ),
            (
                "sp_courts:5",
                [
                    _token(
                        "spornega", 0, 8,
                        [_word("spornega", "sporen", "ADJ", GEN_NEUT)],
                    ),
                    _token(
                        "odločbe", 8, 15,
                        [_word("odločbe", "odločba", "NOUN", LOC_FEM)],
                    ),
                    _token(
                        "odločbej", 15, 23,
                        [_word("odločbej", "odločba", "NOUN", GEN_FEM)],
                    ),
                ],
            ),
        ]
        words, pairs, lemma_forms, patterns = aggregate_sentences(rows)
        word_rows, pair_rows, lf_rows, pt_rows = finalize_stats(
            words, pairs, lemma_forms, patterns
        )
        scope = dict(_SCOPE)
        scope["lemma_form_rows"] = len(lf_rows)
        scope["pattern_rows"] = len(pt_rows)
        out = self.tmp / "e2e.sqlite"
        write_index(word_rows, pair_rows, lf_rows, pt_rows, scope, out)
        self.index = ColeslawIndex(out)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_word_stats_rows(self) -> None:
        connection = sqlite3.connect(f"{self.index._path.as_uri()}?mode=ro", uri=True)
        by_form = {
            row[0]: row
            for row in connection.execute(
                "SELECT form, occurrences, documents, groups, upos, lemma, cng"
                " FROM word_stats"
            )
        }
        connection.close()
        # The singleton Gen-Neut of "spornega" and the singleton
        # Loc-Fem of "odločbe" are tagging noise and drop out.
        self.assertEqual(
            by_form["spornega"],
            ("spornega", 3, 3, 1, "ADJ", "sporen", GEN_MASC),
        )
        self.assertEqual(
            by_form["odločbe"],
            ("odločbe", 5, 5, 1, "NOUN", "odločba", GEN_FEM),
        )
        self.assertEqual(
            by_form["odločbej"],
            ("odločbej", 1, 1, 1, "NOUN", "odločba", None),
        )

    def test_phrase_offers_the_agreeing_alternative(self) -> None:
        # No compatible intersection (Masc/Neut vs Fem) and the only
        # repeatedly-attested agreeing pair of the same lemma matches
        # the noun's supported CNG.
        self.assertEqual(
            self.index.phrase("spornega", "odločbe"), ("sporne odločbe",)
        )

    def test_phrase_abstains_on_valid_pair(self) -> None:
        self.assertEqual(self.index.phrase("sporne", "odločbe"), ())

    def test_word_typo_policy(self) -> None:
        self.assertEqual(self.index.word("odločbej"), ("odločbe",))
        self.assertEqual(self.index.word("odločbe"), ())
        self.assertEqual(self.index.word("Odločbe"), ())
        self.assertEqual(self.index.word("q"), ())


class TestConcurrency(unittest.TestCase):
    def test_concurrent_reads_are_consistent(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory(prefix="coleslaw-test-") as name:
            tmp = Path(name)
            out = _make_index(
                tmp, list(_WORD_ROWS_A) + list(_PHRASE_WORDS),
                list(_PHRASE_PAIRS),
            )
            index = ColeslawIndex(out)
            expected_word = index.word("aple")
            expected_phrase = index.phrase("spornega", "odločbe")
            errors: list[BaseException] = []
            lock = threading.Lock()

            def worker() -> None:
                try:
                    for _ in range(50):
                        if index.word("aple") != expected_word:
                            raise AssertionError("word drift")
                        if index.phrase("spornega", "odločbe") != expected_phrase:
                            raise AssertionError("phrase drift")
                except BaseException as exc:  # noqa: BLE001 - report all
                    with lock:
                        errors.append(exc)

            threads = [threading.Thread(target=worker) for _ in range(8)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            self.assertEqual(errors, [])


class TestFeatureRow(unittest.TestCase):
    def test_full(self) -> None:
        self.assertEqual(
            _feature_row("Case=Gen|Gender=Fem|Number=Sing|VerbForm=Part|Degree=Cmp"),
            ("Gen", "Fem", "Sing", "Part", "Cmp"),
        )

    def test_partial_and_order_independent(self) -> None:
        self.assertEqual(
            _feature_row("Number=Plur|Case=Nom"), ("Nom", None, "Plur", None, None)
        )

    def test_unknown_keys_and_malformed_ignored(self) -> None:
        self.assertEqual(
            _feature_row("Aspect=Imp|junk||=|Gender=|Case=Gen"),
            ("Gen", None, None, None, None),
        )

    def test_duplicated_key_first_wins(self) -> None:
        self.assertEqual(
            _feature_row("Case=Gen|Case=Loc"), ("Gen", None, None, None, None)
        )

    def test_missing_input(self) -> None:
        self.assertEqual(_feature_row(None), (None, None, None, None, None))
        self.assertEqual(_feature_row(""), (None, None, None, None, None))


class TestLemmaFormAggregation(unittest.TestCase):
    def test_rows_and_pattern_accumulation(self) -> None:
        rows = [
            (
                "d1",
                [
                    _token(
                        "SPORNE", 0, 6,
                        [_word("SPORNE", "sporen", "ADJ", GEN_FEM)],
                    ),
                    _token(
                        "odločbe", 6, 13,
                        [_word("odločbe", "odločba", "NOUN", GEN_FEM)],
                    ),
                    _token(
                        "doma", 13, 17,
                        [_word("doma", "dom", "NOUN", "Case=Loc|Gender=Masc|Number=Sing")],
                    ),
                ],
            ),
            (
                "d2",
                [
                    _token(
                        "sporne", 0, 6,
                        [_word("sporne", "sporen", "ADJ", GEN_FEM)],
                    ),
                    _token(
                        "odločbe", 6, 13,
                        [_word("odločbe", "odločba", "NOUN", GEN_FEM)],
                    ),
                ],
            ),
        ]
        words, pairs, lemma_forms, patterns = aggregate_sentences(rows)
        # The form key is casefolded; docs/occ accumulate per exact row.
        self.assertEqual(
            lemma_forms[
                ("sporne", "sporen", "ADJ", "Gen", "Fem", "Sing", None, None)
            ],
            {"docs": {"d1", "d2"}, "occ": 2},
        )
        self.assertEqual(
            words["sporne"],
            {
                "docs": {"d1", "d2"},
                "occ": 2,
                "groups": {("sporen", "ADJ"): {GEN_FEM: 2}},
            },
        )
        # EVERY adjacent eligible pair is a pattern, any UPOS pair; the
        # v1 pair keeps its ADJ-NOUN agreement filter.
        self.assertEqual(
            patterns[
                (
                    "ADJ", "Gen", "Fem", "Sing", None,
                    "NOUN", "Gen", "Fem", "Sing", None,
                )
            ],
            2,
        )
        self.assertEqual(
            patterns[
                (
                    "NOUN", "Gen", "Fem", "Sing", None,
                    "NOUN", "Loc", "Masc", "Sing", None,
                )
            ],
            1,
        )
        self.assertEqual(
            pairs,
            {
                ("sporne", "odločbe"): {
                    "docs": {"d1", "d2"}, "occ": 2, "cngs": {GEN_FEM: 2},
                }
            },
        )

    def test_pattern_tag_drops_degree(self) -> None:
        rows = [
            (
                "d1",
                [
                    _token(
                        "sporednejša", 0, 11,
                        [_word("sporednejša", "sporen", "ADJ", f"{NOM_FEM}|Degree=Cmp")],
                    ),
                    _token(
                        "odločbe", 11, 18,
                        [_word("odločbe", "odločba", "NOUN", GEN_FEM)],
                    ),
                ],
            ),
        ]
        _words, _pairs, lemma_forms, patterns = aggregate_sentences(rows)
        self.assertIn(
            ("sporednejša", "sporen", "ADJ", "Nom", "Fem", "Sing", None, "Cmp"),
            lemma_forms,
        )
        self.assertIn(
            (
                "ADJ", "Nom", "Fem", "Sing", None,
                "NOUN", "Gen", "Fem", "Sing", None,
            ),
            patterns,
        )

    def test_adjacency_rules_match_pairs(self) -> None:
        # Punctuation, markup and multiword tokens break pattern
        # adjacency exactly as they break v1 pairs; separate sentence
        # rows never pair.
        def one(
            left: dict[str, Any], right: dict[str, Any]
        ) -> tuple[str, list[dict[str, Any]]]:
            return (
                "d1",
                [
                    _token("a", 0, 1, [left]),
                    _token("b", 1, 2, [right]),
                ],
            )

        adj_noun = _word("odločbe", "odločba", "NOUN", GEN_FEM)
        _words, _pairs, _lf, patterns = aggregate_sentences(
            [one(_word("sporne", "sporen", "ADJ", NOM_FEM), adj_noun)]
        )
        base = (
            "ADJ", "Nom", "Fem", "Sing", None,
            "NOUN", "Gen", "Fem", "Sing", None,
        )
        self.assertEqual(patterns.get(base), 1)

        punct = _token(",", 6, 7, [])
        _words, _pairs, _lf, patterns = aggregate_sentences(
            [
                (
                    "d1",
                    [
                        _token("sporne", 0, 6, [_word("sporne", "sporen", "ADJ", NOM_FEM)]),
                        punct,
                        _token("odločbe", 7, 14, [adj_noun]),
                    ],
                )
            ]
        )
        self.assertIsNone(patterns.get(base))

        markup = _token("b", 1, 2, [adj_noun], markup=True)
        _words, _pairs, _lf, patterns = aggregate_sentences(
            [
                (
                    "d1",
                    [
                        _token("sporne", 0, 1, [_word("sporne", "sporen", "ADJ", NOM_FEM)]),
                        markup,
                    ],
                )
            ]
        )
        self.assertIsNone(patterns.get(base))

        multi = _token(
            "c", 1, 2,
            [_word("c", "c1", "ADP"), _word("c", "c2", "ADJ")],
        )
        _words, _pairs, _lf, patterns = aggregate_sentences(
            [
                (
                    "d1",
                    [
                        _token("sporne", 0, 1, [_word("sporne", "sporen", "ADJ", NOM_FEM)]),
                        multi,
                        _token("odločbe", 2, 9, [adj_noun]),
                    ],
                )
            ]
        )
        self.assertIsNone(patterns.get(base))

        _words, _pairs, _lf, patterns = aggregate_sentences(
            [
                (
                    "d1",
                    [
                        _token("sporne", 0, 6, [_word("sporne", "sporen", "ADJ", NOM_FEM)]),
                    ],
                ),
                (
                    "d1",
                    [
                        _token("odločbe", 0, 7, [adj_noun]),
                    ],
                ),
            ]
        )
        self.assertIsNone(patterns.get(base))


class TestV2Validation(unittest.TestCase):
    def setUp(self) -> None:
        import tempfile

        self._tmp = tempfile.TemporaryDirectory(prefix="coleslaw-test-")
        self.tmp = Path(self._tmp.name)
        self.v2 = _make_index(
            self.tmp, list(_WORD_ROWS_A), [], _V2_LEMMA_FORMS, _V2_PATTERNS
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _mutate(self, statement: str, params: tuple[Any, ...] = ()) -> None:
        connection = sqlite3.connect(self.v2)
        connection.execute(statement, params)
        connection.commit()
        connection.close()

    def test_valid_v2_opens(self) -> None:
        index = ColeslawIndex(self.v2)
        self.assertEqual(index.schema_version, 2)

    def test_missing_lemma_forms(self) -> None:
        self._mutate("DROP TABLE lemma_forms")
        with self.assertRaises(ColeslawIndexError):
            ColeslawIndex(self.v2)

    def test_missing_pattern_stats(self) -> None:
        self._mutate("DROP TABLE pattern_stats")
        with self.assertRaises(ColeslawIndexError):
            ColeslawIndex(self.v2)

    def test_v2_wrong_columns(self) -> None:
        self._mutate("DROP TABLE pattern_stats")
        self._mutate("CREATE TABLE pattern_stats (bogus TEXT)")
        with self.assertRaises(ColeslawIndexError):
            ColeslawIndex(self.v2)

    def test_version_three_rejected(self) -> None:
        self._mutate(
            "UPDATE meta SET value = ? WHERE key = 'schema_version'", ("3",)
        )
        with self.assertRaises(ColeslawIndexError):
            ColeslawIndex(self.v2)

    def test_v1_extension_methods_refused(self) -> None:
        v1 = _make_v1_index(self.tmp)
        index = ColeslawIndex(v1)
        self.assertEqual(index.schema_version, 1)
        for call in (
            lambda: index.analyses("odločbe"),
            lambda: index.inflections("odločba", "NOUN"),
            lambda: index.pattern_count(
                PatternTag("ADJ"), PatternTag("NOUN")
            ),
        ):
            with self.assertRaises(ColeslawIndexError) as cm:
                call()
            self.assertEqual(str(cm.exception), "index extension is unavailable")

    def test_v1_form_stats_available(self) -> None:
        index = ColeslawIndex(_make_v1_index(self.tmp))
        self.assertEqual(index.form_stats("odločbe"), (40, 9))


class TestFormStats(unittest.TestCase):
    def setUp(self) -> None:
        import tempfile

        self._tmp = tempfile.TemporaryDirectory(prefix="coleslaw-test-")
        self.tmp = Path(self._tmp.name)
        self.index = ColeslawIndex(
            _make_index(
                self.tmp,
                list(_WORD_ROWS_A) + list(_PHRASE_WORDS),
                list(_PHRASE_PAIRS),
                _V2_LEMMA_FORMS,
                _V2_PATTERNS,
            )
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_known(self) -> None:
        self.assertEqual(self.index.form_stats("spornega"), (30, 5))

    def test_casefold(self) -> None:
        self.assertEqual(self.index.form_stats("Spornega"), (30, 5))

    def test_unknown(self) -> None:
        self.assertIsNone(self.index.form_stats("neznana"))

    def test_non_lexical(self) -> None:
        for form in ("", "a b", "a1", "-", "a" * 33):
            self.assertIsNone(self.index.form_stats(form))

    def test_non_string(self) -> None:
        with self.assertRaises(TypeError):
            self.index.form_stats(123)  # type: ignore[arg-type]


class TestAnalyses(unittest.TestCase):
    def setUp(self) -> None:
        import tempfile

        self._tmp = tempfile.TemporaryDirectory(prefix="coleslaw-test-")
        self.tmp = Path(self._tmp.name)
        self.index = ColeslawIndex(
            _make_index(
                self.tmp,
                list(_WORD_ROWS_A),
                [],
                _V2_LEMMA_FORMS,
                _V2_PATTERNS,
            )
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_rows_and_order(self) -> None:
        self.assertEqual(
            self.index.analyses("spornega"),
            (
                LemmaForm("spornega", "sporen", "ADJ", "Gen", "Masc", "Sing", None, None, 12, 5),
                LemmaForm("spornega", "sporen", "ADJ", "Gen", "Neut", "Sing", None, None, 7, 3),
            ),
        )

    def test_nulls_first_within_columns(self) -> None:
        self.assertEqual(
            self.index.analyses("sporel"),
            (
                LemmaForm("sporel", "sporen", "ADJ", None, None, None, "Part", None, 5, 2),
                LemmaForm("sporel", "sporen", "ADJ", "Nom", None, None, None, None, 4, 2),
            ),
        )

    def test_hard_cap(self) -> None:
        rows = [
            _lemma_form_row(
                "zakonski", "zakon", "ADJ", "Nom", "Masc", f"n{i:02d}", None, None, i, 1
            )
            for i in range(1, 71)
        ]
        out = _make_index(self.tmp, [_word_row("zakonski", 1, 1)], [], rows, [])
        self.assertEqual(len(ColeslawIndex(out).analyses("zakonski")), ANALYSES_MAX_ROWS)

    def test_lowercase_only(self) -> None:
        self.assertEqual(self.index.analyses("Spornega"), ())
        self.assertEqual(self.index.analyses("sporne!"), ())
        self.assertEqual(self.index.analyses("a" * 33), ())

    def test_v1_refused(self) -> None:
        v1 = _make_v1_index(self.tmp)
        with self.assertRaises(ColeslawIndexError):
            ColeslawIndex(v1).analyses("odločbe")


class TestInflections(unittest.TestCase):
    def setUp(self) -> None:
        import tempfile

        self._tmp = tempfile.TemporaryDirectory(prefix="coleslaw-test-")
        self.tmp = Path(self._tmp.name)
        self.index = ColeslawIndex(
            _make_index(
                self.tmp, list(_WORD_ROWS_A), [], _V2_LEMMA_FORMS, _V2_PATTERNS
            )
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_default_min_occ_and_order(self) -> None:
        # The hapax "sporen" (occ 1) is excluded at the default
        # min_occurrences=2; order is (-occurrences, form, feats).
        self.assertEqual(
            self.index.inflections("sporen", "ADJ"),
            (
                ("sporne", ("Nom", "Fem", "Sing", None, None), 30),
                ("sporna", ("Nom", "Fem", "Sing", None, None), 25),
                ("spornega", ("Gen", "Masc", "Sing", None, None), 12),
                ("spornih", ("Gen", "Fem", "Plur", None, None), 8),
                ("spornega", ("Gen", "Neut", "Sing", None, None), 7),
                ("sporel", (None, None, None, "Part", None), 5),
                ("sporednejša", (None, "Fem", "Sing", None, "Cmp"), 4),
                ("sporel", ("Nom", None, None, None, None), 4),
            ),
        )

    def test_exact_filters(self) -> None:
        self.assertEqual(
            self.index.inflections("sporen", "ADJ", case="Gen", gender="Neut"),
            (("spornega", ("Gen", "Neut", "Sing", None, None), 7),),
        )

    def test_value_filter_never_matches_null(self) -> None:
        self.assertEqual(
            self.index.inflections("sporen", "ADJ", verbform="Part"),
            (("sporel", (None, None, None, "Part", None), 5),),
        )

    def test_wildcard_matches_null_and_values(self) -> None:
        self.assertEqual(
            self.index.inflections("sporen", "ADJ", case="Nom"),
            (
                ("sporne", ("Nom", "Fem", "Sing", None, None), 30),
                ("sporna", ("Nom", "Fem", "Sing", None, None), 25),
                ("sporel", ("Nom", None, None, None, None), 4),
            ),
        )

    def test_min_occurrences_one_includes_hapax(self) -> None:
        got = self.index.inflections("sporen", "ADJ", min_occurrences=1, limit=32)
        self.assertIn(("sporen", ("Nom", "Masc", "Sing", None, None), 1), got)
        self.assertEqual(len(got), 9)

    def test_limit_default_and_cap(self) -> None:
        self.assertEqual(len(self.index.inflections("sporen", "ADJ", limit=3)), 3)
        rows = [
            _lemma_form_row(
                f"oblika{i:02d}", "oblika", "NOUN", "Nom", "Fem", "Sing", None, None,
                100 - i, 1,
            )
            for i in range(40)
        ]
        out = _make_index(self.tmp, [_word_row("oblika00", 1, 1)], [], rows, [])
        index = ColeslawIndex(out)
        self.assertEqual(len(index.inflections("oblika", "NOUN")), 16)
        self.assertEqual(len(index.inflections("oblika", "NOUN", limit=100)), 32)

    def test_empty_group(self) -> None:
        self.assertEqual(self.index.inflections("neznana", "NOUN"), ())
        self.assertEqual(self.index.inflections("", "NOUN"), ())

    def test_argument_refusals(self) -> None:
        with self.assertRaises(TypeError):
            self.index.inflections("sporen", 1)  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            self.index.inflections("sporen", "ADJ", case=1)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            self.index.inflections("sporen", "ADJ", min_occurrences=0)
        with self.assertRaises(ValueError):
            self.index.inflections("sporen", "ADJ", limit=0)

    def test_v1_refused(self) -> None:
        v1 = _make_v1_index(self.tmp)
        with self.assertRaises(ColeslawIndexError):
            ColeslawIndex(v1).inflections("odločba", "NOUN")


class TestPatternCount(unittest.TestCase):
    def setUp(self) -> None:
        import tempfile

        self._tmp = tempfile.TemporaryDirectory(prefix="coleslaw-test-")
        self.tmp = Path(self._tmp.name)
        self.index = ColeslawIndex(
            _make_index(
                self.tmp, list(_WORD_ROWS_A), [], _V2_LEMMA_FORMS, _V2_PATTERNS
            )
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_hit(self) -> None:
        self.assertEqual(
            self.index.pattern_count(
                PatternTag("ADJ", case="Gen", gender="Fem", number="Sing"),
                PatternTag("NOUN", case="Gen", gender="Fem", number="Sing"),
            ),
            42,
        )

    def test_null_features_match_nulls(self) -> None:
        self.assertEqual(
            self.index.pattern_count(
                PatternTag("VERB", number="Sing", verbform="Part"),
                PatternTag("NOUN", case="Acc", gender="Fem", number="Sing"),
            ),
            7,
        )

    def test_missing_is_zero(self) -> None:
        self.assertEqual(
            self.index.pattern_count(
                PatternTag("NOUN", case="Gen", gender="Fem", number="Sing"),
                PatternTag("ADJ", case="Gen", gender="Fem", number="Sing"),
            ),
            0,
        )
        self.assertEqual(
            self.index.pattern_count(PatternTag("X"), PatternTag("Y")), 0
        )

    def test_argument_refusals(self) -> None:
        with self.assertRaises(TypeError):
            self.index.pattern_count("ADJ", PatternTag("NOUN"))  # type: ignore[arg-type]

    def test_v1_refused(self) -> None:
        v1 = _make_v1_index(self.tmp)
        with self.assertRaises(ColeslawIndexError):
            ColeslawIndex(v1).pattern_count(PatternTag("ADJ"), PatternTag("NOUN"))


class TestV2EndToEnd(unittest.TestCase):
    def setUp(self) -> None:
        import tempfile

        self._tmp = tempfile.TemporaryDirectory(prefix="coleslaw-test-")
        self.tmp = Path(self._tmp.name)
        self.out = _make_index(
            self.tmp,
            list(_WORD_ROWS_A) + list(_PHRASE_WORDS),
            list(_PHRASE_PAIRS),
            _V2_LEMMA_FORMS,
            _V2_PATTERNS,
        )
        self.index = ColeslawIndex(self.out)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_meta_scope(self) -> None:
        connection = sqlite3.connect(f"{self.out.as_uri()}?mode=ro", uri=True)
        meta = dict(connection.execute("SELECT key, value FROM meta"))
        connection.close()
        self.assertEqual(meta["schema_version"], "2")
        self.assertEqual(meta["schema"], "2")
        self.assertEqual(int(meta["lemma_form_rows"]), len(_V2_LEMMA_FORMS))
        self.assertEqual(int(meta["pattern_rows"]), len(_V2_PATTERNS))

    def test_v1_api_unchanged_on_v2(self) -> None:
        self.assertEqual(self.index.word("aple")[:1], ("apple",))
        self.assertEqual(
            self.index.phrase("spornega", "odločbe"),
            ("sporni odločbe", "sporne odločbe"),
        )

    def test_lookups_agree_with_word_stats(self) -> None:
        self.assertEqual(self.index.form_stats("odločbe"), (40, 9))
        self.assertIn(
            ("spornega", ("Gen", "Masc", "Sing", None, None), 12),
            self.index.inflections("sporen", "ADJ"),
        )
        self.assertEqual(
            self.index.pattern_count(
                PatternTag("ADJ", case="Gen", gender="Masc", number="Sing"),
                PatternTag("NOUN", case="Gen", gender="Masc", number="Sing"),
            ),
            9,
        )


if __name__ == "__main__":
    unittest.main()

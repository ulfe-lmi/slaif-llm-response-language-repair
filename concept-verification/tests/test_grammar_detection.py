"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE.

Order 051-a, R2/R5: focused grammar-route tests over a bounded
test-double of the index v2 lookups (``analyses`` / ``inflections`` /
``pattern_count``): the six demonstrated constructions (numeral,
adjective, determiner, preposition, participle, coordinated
participle), the demonstrated compatibilities that veto a target
(agreement, dominant verb reading, dual reading), the comma-ambiguity
veto, the fail-closed lookup boundary and the recheck after
interacting edits (order 051-a, R2).
"""

from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import coleslaw_index  # noqa: E402
from detector import Candidate, tokenize  # noqa: E402
from grammar_detection import (  # noqa: E402
    GRAMMAR_LOOKUP_FAILED,
    GRAMMAR_SCORE,
    GrammarLookupError,
    ModifierGroup,
    derive_modifier_group,
    grammar_candidates,
    modifier_options,
    rederive_grammar,
)
from protected import Interval  # noqa: E402
from protection_policy import DEFAULT_PROTECTION_POLICY  # noqa: E402

L = coleslaw_index.LemmaForm
P = coleslaw_index.PatternTag


def _row(
    form: str,
    lemma: str,
    upos: str,
    case: str | None = None,
    gender: str | None = None,
    number: str | None = None,
    verbform: str | None = None,
    degree: str | None = None,
    occ: int = 10,
) -> L:
    return L(
        form=form,
        lemma=lemma,
        upos=upos,
        case=case,
        gender=gender,
        number=number,
        verbform=verbform,
        degree=degree,
        occurrences=occ,
        documents=2,
    )


class _StubIndex:
    """Bounded test double over the three index v2 lookups the route
    uses (no other surface); keys are casefolded word forms."""

    def __init__(
        self,
        analyses: dict | None = None,
        inflections: dict | None = None,
        patterns: dict | None = None,
    ) -> None:
        self._analyses = {k.casefold(): tuple(v) for k, v in (analyses or {}).items()}
        self._inflections = dict(inflections or {})
        self._patterns = dict(patterns or {})

    def analyses(self, form: str):
        return self._analyses.get(form.casefold(), ())

    def inflections(
        self,
        lemma: str,
        upos: str,
        *,
        case=None,
        gender=None,
        number=None,
        verbform=None,
        min_occurrences=2,
        limit=16,
    ):
        rows = self._inflections.get((lemma, upos), ())
        out = []
        for form, feats, occ in rows:
            if case is not None and feats[0] != case:
                continue
            if gender is not None and feats[1] != gender:
                continue
            if number is not None and feats[2] != number:
                continue
            if verbform is not None and feats[3] != verbform:
                continue
            if occ < min_occurrences:
                continue
            out.append((form, feats, occ))
            if len(out) >= limit:
                break
        return tuple(out)

    def pattern_count(self, left, right):
        key = (
            P(left.upos, left.case, left.gender, left.number, left.verbform),
            P(right.upos, right.case, right.gender, right.number, right.verbform),
        )
        return self._patterns.get(key, 0)


def _routes(text: str, index) -> list:
    tokens = tokenize(text, [])
    return grammar_candidates(text, tokens, [], index, DEFAULT_PROTECTION_POLICY)


class GrammarRouteRuleTests(unittest.TestCase):
    """The six demonstrated constructions and their vetoes."""

    def test_adjective_mismatch_pair(self) -> None:
        index = _StubIndex(
            analyses={
                "spornega": [
                    _row("spornega", "sporen", "ADJ", "Gen", "Masc", "Sing", degree="Pos", occ=5),
                ],
                "odločbe": [_row("odločbe", "odločba", "NOUN", "Gen", "Fem", "Sing", occ=10)],
                "sporne": [
                    _row("sporne", "sporen", "ADJ", "Gen", "Fem", "Sing", degree="Pos", occ=20),
                ],
            },
            inflections={
                ("sporen", "ADJ"): (
                    ("spornega", ("Gen", "Masc", "Sing", None, "Pos"), 5),
                    ("sporne", ("Gen", "Fem", "Sing", None, "Pos"), 20),
                ),
                ("odločba", "NOUN"): (
                    ("odločba", ("Nom", "Fem", "Sing", None, None), 8),
                    ("odločbe", ("Gen", "Fem", "Sing", None, None), 10),
                ),
            },
        )
        found = _routes("To je spornega odločbe.", index)
        self.assertEqual(len(found), 1)
        cand = found[0]
        self.assertEqual((cand.start, cand.end, cand.text), (6, 22, "spornega odločbe"))
        self.assertEqual(cand.score, GRAMMAR_SCORE)
        self.assertEqual(cand.evidence["grammar_route"], "adjective")
        self.assertEqual(cand.evidence["grammar_units"], ["spornega", "odločbe"])
        self.assertEqual(cand.evidence["coleslaw_suggestions"], ("sporne odločbe",))

    def test_adjective_agreement_is_rejected(self) -> None:
        index = _StubIndex(
            analyses={
                "sporna": [
                    _row("sporna", "sporen", "ADJ", "Nom", "Fem", "Sing", degree="Pos", occ=5),
                ],
                "odločba": [_row("odločba", "odločba", "NOUN", "Nom", "Fem", "Sing", occ=8)],
            },
        )
        self.assertEqual(_routes("To je sporna odločba.", index), [])

    def test_numeral_mismatch_pair(self) -> None:
        index = _StubIndex(
            analyses={
                "tri": [_row("tri", "trije", "NUM", "Acc", "Fem", "Plur", occ=8)],
                "odločbo": [_row("odločbo", "odločba", "NOUN", "Acc", "Fem", "Sing", occ=10)],
                "odločbe": [_row("odločbe", "odločba", "NOUN", "Acc", "Fem", "Plur", occ=15)],
            },
            inflections={
                ("trije", "NUM"): (("tri", ("Acc", "Fem", "Plur", None, None), 8),),
                ("odločba", "NOUN"): (
                    ("odločbo", ("Acc", "Fem", "Sing", None, None), 10),
                    ("odločbe", ("Acc", "Fem", "Plur", None, None), 15),
                    ("odločba", ("Nom", "Fem", "Sing", None, None), 8),
                ),
            },
        )
        found = _routes("Potrdil je tri odločbo.", index)
        self.assertEqual(len(found), 1)
        cand = found[0]
        self.assertEqual((cand.start, cand.end, cand.text), (11, 22, "tri odločbo"))
        self.assertEqual(cand.evidence["grammar_route"], "numeral")
        self.assertEqual(cand.evidence["coleslaw_suggestions"], ("tri odločbe",))

    def test_determiner_mismatch_pair(self) -> None:
        index = _StubIndex(
            analyses={
                "ta": [_row("ta", "ta", "DET", "Gen", None, "Plur", occ=9)],
                "odločbe": [_row("odločbe", "odločba", "NOUN", "Gen", "Fem", "Sing", occ=10)],
                "tako": [_row("tako", "ta", "DET", "Gen", "Fem", "Sing", occ=12)],
            },
            inflections={
                ("ta", "DET"): (("tako", ("Gen", "Fem", "Sing", None, None), 12),),
                ("odločba", "NOUN"): (
                    ("odločbe", ("Gen", "Fem", "Sing", None, None), 10),
                    ("odločba", ("Nom", "Fem", "Sing", None, None), 8),
                ),
            },
        )
        found = _routes("To je ta odločbe.", index)
        self.assertEqual(len(found), 1)
        cand = found[0]
        self.assertEqual((cand.start, cand.end, cand.text), (6, 16, "ta odločbe"))
        self.assertEqual(cand.evidence["grammar_route"], "determiner")
        self.assertEqual(cand.evidence["coleslaw_suggestions"], ("tako odločbe",))

    def test_dominant_verb_reading_of_noun_vetoes_pair(self) -> None:
        # The actual v2 sample smoke trigger: the following word has a
        # verb reading whose stored support dominates the form.
        index = _StubIndex(
            analyses={
                "spornega": [
                    _row("spornega", "sporen", "ADJ", "Gen", "Masc", "Sing", degree="Pos", occ=5),
                ],
                "odločbe": (
                    [_row("odločbe", "odločba", "NOUN", "Gen", "Fem", "Sing", occ=3)]
                    + [
                        _row("odločbe", "odločiti", "VERB", None,
                        None, "Plur", verbform="Fin", occ=100)
                    ]
                ),
            },
        )
        self.assertEqual(_routes("Potrdil je spornega odločbe.", index), [])

    def test_minor_verb_reading_keeps_pair(self) -> None:
        index = _StubIndex(
            analyses={
                "spornega": [
                    _row("spornega", "sporen", "ADJ", "Gen", "Masc", "Sing", degree="Pos", occ=5),
                ],
                "odločbe": (
                    [_row("odločbe", "odločba", "NOUN", "Gen", "Fem", "Sing", occ=10)]
                    + [
                        _row("odločbe", "odločiti", "VERB", None,
                        None, "Plur", verbform="Fin", occ=2)
                    ]
                ),
                "sporne": [
                    _row("sporne", "sporen", "ADJ", "Gen", "Fem", "Sing", degree="Pos", occ=20),
                ],
            },
            inflections={
                ("sporen", "ADJ"): (
                    ("spornega", ("Gen", "Masc", "Sing", None, "Pos"), 5),
                    ("sporne", ("Gen", "Fem", "Sing", None, "Pos"), 20),
                ),
                ("odločba", "NOUN"): (
                    ("odločbe", ("Gen", "Fem", "Sing", None, None), 10),
                ),
            },
        )
        found = _routes("Potrdil je spornega odločbe.", index)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].evidence["coleslaw_suggestions"], ("sporne odločbe",))

    def test_dual_reading_agreement_is_rejected(self) -> None:
        index = _StubIndex(
            analyses={
                "nova": [_row("nova", "nov", "ADJ", "Nom", "Fem", "Dual", degree="Pos", occ=5)],
                "odločbe": (
                    [_row("odločbe", "odločba", "NOUN", "Gen", "Fem", "Sing", occ=5)]
                    + [_row("odločbe", "odločba", "NOUN", "Nom", "Fem", "Dual", occ=3)]
                ),
            },
        )
        self.assertEqual(_routes("To je nova odločbe.", index), [])

    def test_dual_noise_control_still_fires(self) -> None:
        index = _StubIndex(
            analyses={
                "nova": [_row("nova", "nov", "ADJ", "Nom", "Fem", "Sing", degree="Pos", occ=5)],
                "odločbe": (
                    [_row("odločbe", "odločba", "NOUN", "Gen", "Fem", "Sing", occ=5)]
                    + [_row("odločbe", "odločba", "NOUN", "Nom", "Fem", "Dual", occ=3)]
                ),
                "novi": [_row("novi", "nov", "ADJ", "Nom", "Masc", "Sing", degree="Pos", occ=6)],
            },
            inflections={
                ("nov", "ADJ"): (
                    ("nova", ("Nom", "Fem", "Sing", None, "Pos"), 5),
                    ("novi", ("Nom", "Masc", "Sing", None, "Pos"), 6),
                ),
                ("odločba", "NOUN"): (
                    ("odločbe", ("Gen", "Fem", "Sing", None, None), 5),
                    ("odločbe", ("Nom", "Fem", "Dual", None, None), 3),
                    ("odločba", ("Nom", "Fem", "Sing", None, None), 8),
                ),
            },
        )
        found = _routes("To je nova odločbe.", index)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].evidence["coleslaw_suggestions"], ("nova odločba",))

    def test_preposition_case_binding(self) -> None:
        index = _StubIndex(
            analyses={
                "za": [_row("za", "za", "ADP", "Acc")],
                "odločo": [_row("odločo", "odločba", "NOUN", "Nom", "Fem", "Sing", occ=10)],
            },
            inflections={
                ("odločba", "NOUN"): (
                    ("odločbo", ("Acc", "Fem", "Sing", None, None), 20),
                    ("odločba", ("Nom", "Fem", "Sing", None, None), 8),
                ),
            },
        )
        found = _routes("To gre za odločo.", index)
        self.assertEqual(len(found), 1)
        cand = found[0]
        self.assertEqual((cand.start, cand.end, cand.text), (10, 16, "odločo"))
        self.assertEqual(cand.evidence["grammar_route"], "preposition")
        self.assertEqual(cand.evidence["coleslaw_suggestions"], ("odločbo",))

    def test_preposition_bound_case_is_rejected(self) -> None:
        index = _StubIndex(
            analyses={
                "za": [_row("za", "za", "ADP", "Acc")],
                "odločbo": [_row("odločbo", "odločba", "NOUN", "Acc", "Fem", "Sing", occ=20)],
            },
        )
        self.assertEqual(_routes("To gre za odločbo.", index), [])

    def test_participle_subject_agreement(self) -> None:
        index = _StubIndex(
            analyses={
                "trg": [_row("trg", "trg", "NOUN", "Nom", "Masc", "Sing", occ=20)],
                "je": [_row("je", "biti", "AUX", None, None, "Sing", verbform="Fin", occ=100)],
                "zgrajna": [
                    _row(
                        "zgrajna",
                        "zgraditi",
                        "VERB",
                        None,
                        "Fem",
                        "Sing",
                        verbform="Part",
                        occ=5,
                    ),
                ],
            },
            inflections={
                ("zgraditi", "VERB"): (
                    ("zgrajen", (None, "Masc", "Sing", "Part", None), 50),
                    ("zgrajna", (None, "Fem", "Sing", "Part", None), 5),
                ),
            },
            patterns={
                (
                    P("AUX", None, None, "Sing", "Fin"),
                    P("VERB", None, "Masc", "Sing", "Part"),
                ): 10,
            },
        )
        found = _routes("Trg je zgrajna.", index)
        self.assertEqual(len(found), 1)
        cand = found[0]
        self.assertEqual((cand.start, cand.end, cand.text), (7, 14, "zgrajna"))
        self.assertEqual(cand.evidence["grammar_route"], "participle")
        self.assertEqual(cand.evidence["coleslaw_suggestions"], ("zgrajen",))

    def test_participle_without_auxiliary_is_rejected(self) -> None:
        index = _StubIndex(
            analyses={
                "trg": [_row("trg", "trg", "NOUN", "Nom", "Masc", "Sing", occ=20)],
                "zgrajna": [
                    _row(
                        "zgrajna",
                        "zgraditi",
                        "VERB",
                        None,
                        "Fem",
                        "Sing",
                        verbform="Part",
                        occ=5,
                    ),
                ],
            },
        )
        self.assertEqual(_routes("Trg zgrajna.", index), [])

    def test_coordinated_participle(self) -> None:
        index = _StubIndex(
            analyses={
                "trg": [_row("trg", "trg", "NOUN", "Nom", "Masc", "Sing", occ=20)],
                "je": [_row("je", "biti", "AUX", None, None, "Sing", verbform="Fin", occ=100)],
                "zgrajen": [
                    _row(
                        "zgrajen",
                        "zgraditi",
                        "VERB",
                        None,
                        "Masc",
                        "Sing",
                        verbform="Part",
                        occ=50,
                    ),
                ],
                "zgrajna": [
                    _row(
                        "zgrajna",
                        "zgraditi",
                        "VERB",
                        None,
                        "Fem",
                        "Sing",
                        verbform="Part",
                        occ=5,
                    ),
                ],
            },
            inflections={
                ("zgraditi", "VERB"): (
                    ("zgrajen", (None, "Masc", "Sing", "Part", None), 50),
                    ("zgrajna", (None, "Fem", "Sing", "Part", None), 5),
                ),
            },
            patterns={
                (
                    P("AUX", None, None, "Sing", "Fin"),
                    P("VERB", None, "Masc", "Sing", "Part"),
                ): 10,
            },
        )
        found = _routes("Trg je zgrajen in zgrajna.", index)
        self.assertEqual(len(found), 1)
        cand = found[0]
        self.assertEqual((cand.start, cand.end, cand.text), (18, 25, "zgrajna"))
        self.assertEqual(cand.evidence["grammar_route"], "coordination")
        self.assertEqual(cand.evidence["coleslaw_suggestions"], ("zgrajen",))

    def test_comma_ambiguity_veto(self) -> None:
        index = _StubIndex(
            analyses={
                "staro": (
                    [_row("staro", "star", "ADJ", "Nom", "Neut", "Sing", degree="Pos", occ=8)]
                    + [_row("staro", "star", "ADJ", "Acc", "Fem", "Sing", degree="Pos", occ=12)]
                ),
                "hišo": [_row("hišo", "hiša", "NOUN", "Acc", "Fem", "Sing", occ=15)],
                "odločba": [_row("odločba", "odločba", "NOUN", "Nom", "Fem", "Sing", occ=20)],
                "stara": [_row("stara", "star", "ADJ", "Nom", "Fem", "Sing", degree="Pos", occ=15)],
            },
            inflections={
                ("star", "ADJ"): (
                    ("stara", ("Nom", "Fem", "Sing", None, "Pos"), 15),
                    ("staro", ("Nom", "Neut", "Sing", None, "Pos"), 8),
                    ("staro", ("Acc", "Fem", "Sing", None, "Pos"), 12),
                ),
                ("odločba", "NOUN"): (
                    ("odločba", ("Nom", "Fem", "Sing", None, None), 20),
                ),
            },
        )
        # The pre-comma noun morphology intersects the modifier's, so
        # the modifier may agree with it: the pair is not a safe target.
        self.assertEqual(_routes("Za staro hišo, staro odločba.", index), [])
        # The same pair without the comma is a target.
        found = _routes("Za staro odločba.", index)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].evidence["coleslaw_suggestions"], ("stara odločba",))


PROTECTION_TEXT = "To je spornega odločbe."


def _protection_index() -> _StubIndex:
    """The adjective fixture: one target at (6, 22) in
    ``PROTECTION_TEXT`` when nothing is protected."""
    return _StubIndex(
        analyses={
            "spornega": [
                _row("spornega", "sporen", "ADJ", "Gen", "Masc", "Sing", degree="Pos", occ=5),
            ],
            "odločbe": [_row("odločbe", "odločba", "NOUN", "Gen", "Fem", "Sing", occ=10)],
            "sporne": [
                _row("sporne", "sporen", "ADJ", "Gen", "Fem", "Sing", degree="Pos", occ=20),
            ],
        },
        inflections={
            ("sporen", "ADJ"): (
                ("spornega", ("Gen", "Masc", "Sing", None, "Pos"), 5),
                ("sporne", ("Gen", "Fem", "Sing", None, "Pos"), 20),
            ),
            ("odločba", "NOUN"): (
                ("odločba", ("Nom", "Fem", "Sing", None, None), 8),
                ("odločbe", ("Gen", "Fem", "Sing", None, None), 10),
            ),
        },
    )


class GrammarRouteProtectionTests(unittest.TestCase):
    """Order 051-a, R5: a protected exact span is proof the route must
    respect - it never targets across a protected gap and never over a
    protected unit."""

    def test_protected_gap_between_pair_tokens_is_never_targeted(self) -> None:
        index = _protection_index()
        # Unprotected: the demonstrated disagreement is a target.
        self.assertEqual(
            [c.text for c in _routes(PROTECTION_TEXT, index)],
            ["spornega odločbe"],
        )
        # The protected interval covers EXACTLY the single space
        # between the two pair tokens: both units stay tokenized, but
        # the gap is no longer open, so the route produces nothing.
        tokens = tokenize(PROTECTION_TEXT, [Interval(14, 15, "test")])
        self.assertEqual([t.text for t in tokens], ["To", "je", "spornega", "odločbe"])
        self.assertEqual(
            grammar_candidates(
                PROTECTION_TEXT,
                tokens,
                [Interval(14, 15, "test")],
                index,
                DEFAULT_PROTECTION_POLICY,
            ),
            [],
        )

    def test_protected_target_unit_is_never_targeted(self) -> None:
        index = _protection_index()
        # The protected interval covers the modifier token exactly:
        # it is dropped from the tokenization, the adjacency is gone
        # and the route produces nothing.
        protected = [Interval(6, 14, "test")]
        tokens = tokenize(PROTECTION_TEXT, protected)
        self.assertEqual([t.text for t in tokens], ["To", "je", "odločbe"])
        self.assertEqual(
            grammar_candidates(
                PROTECTION_TEXT,
                tokens,
                protected,
                index,
                DEFAULT_PROTECTION_POLICY,
            ),
            [],
        )


class GrammarRouteBoundaryTests(unittest.TestCase):
    """Fail-closed lookup and the recheck after interacting edits."""

    def test_lookup_failure_is_fail_closed_with_fixed_label(self) -> None:
        class _FailingIndex:
            def analyses(self, form):
                raise sqlite3.OperationalError("simulated index failure")

            def inflections(self, *args, **kwargs):
                raise sqlite3.OperationalError("simulated index failure")

            def pattern_count(self, left, right):
                raise sqlite3.OperationalError("simulated index failure")

        with self.assertRaises(GrammarLookupError) as ctx:
            _routes("To je spornega odločbe.", _FailingIndex())
        self.assertEqual(ctx.exception.reason, GRAMMAR_LOOKUP_FAILED)

    def test_rederive_keeps_still_supported_target(self) -> None:
        index = _StubIndex(
            analyses={
                "tri": [_row("tri", "trije", "NUM", "Acc", "Fem", "Plur", occ=8)],
                "odločbo": [_row("odločbo", "odločba", "NOUN", "Acc", "Fem", "Sing", occ=10)],
                "odločbe": [_row("odločbe", "odločba", "NOUN", "Acc", "Fem", "Plur", occ=15)],
                "spornega": [
                    _row("spornega", "sporen", "ADJ", "Gen", "Masc", "Sing", degree="Pos", occ=5),
                ],
                "sporne": [
                    _row("sporne", "sporen", "ADJ", "Gen", "Fem", "Sing", degree="Pos", occ=20),
                ],
            },
            inflections={
                ("trije", "NUM"): (("tri", ("Acc", "Fem", "Plur", None, None), 8),),
                ("sporen", "ADJ"): (
                    ("spornega", ("Gen", "Masc", "Sing", None, "Pos"), 5),
                    ("sporne", ("Gen", "Fem", "Sing", None, "Pos"), 20),
                ),
                ("odločba", "NOUN"): (
                    ("odločbo", ("Acc", "Fem", "Sing", None, None), 10),
                    ("odločbe", ("Acc", "Fem", "Plur", None, None), 15),
                    ("odločbe", ("Gen", "Fem", "Sing", None, None), 10),
                    ("odločba", ("Nom", "Fem", "Sing", None, None), 8),
                ),
            },
        )
        text = "To je tri odločbo in spornega odločbe."
        found = _routes(text, index)
        self.assertEqual([c.text for c in found], ["tri odločbo", "spornega odločbe"])
        first, second = found
        # The FIRST edit is applied: the view still supports the second
        # target at its rebased span with the same options.
        view = text[: first.start] + "tri odločbe" + text[first.end :]
        rebased = (second.start + len("tri odločbe") - (first.end - first.start),
                   second.end + len("tri odločbe") - (first.end - first.start))
        self.assertEqual(
            rederive_grammar(
                view, rebased[0], rebased[1], index, [], DEFAULT_PROTECTION_POLICY
            ),
            ("sporne odločbe",),
        )
        # The applied target no longer fires on the view: the view no
        # longer positively supports it.
        self.assertEqual(
            rederive_grammar(
                view, first.start, first.end + 1, index, [], DEFAULT_PROTECTION_POLICY
            ),
            (),
        )


# ---------------------------------------------------------------------------
# Order 056-a, R1: the pure two-modifier fixed-noun group proof.  The
# proof reads the REAL COLESLAW phrase evidence (a tiny real SQLite
# index, v1 layout), so the established supported-set policy itself
# runs: compatible-agreement veto, lemma/POS ambiguity veto, the
# repeated-attestation floor and the anchored-noun CNG match.
# ---------------------------------------------------------------------------

GROUP_TEXT = "To je modrega velikega kuča."
# Frozen tokens: To(0,2) je(3,5) modrega(6,13) velikega(14,22) kuča(23,27).
GROUP_ANCHOR = Candidate(14, 27, "velikega kuča", GRAMMAR_SCORE, {})


def _group_index_db(
    root: Path,
    *,
    anchor_cng: str = "Case=Gen|Gender=Masc|Number=Sing",
    anchor_groups: int = 1,
    anchor_pair_docs: int = 15,
    anchor_pair_cng: str = "Case=Nom|Gender=Fem|Number=Sing",
    lead_pair_docs: int = 8,
    with_lead_pair: bool = True,
) -> Path:
    """Tiny real COLESLAW index: the observed pair (velikega/masc) x
    (kuča/fem) has NO supported compatible agreement, and the
    repeatedly attested pairs (velika, kuča) and (modra, kuča) agree
    with the observed noun's supported morphology."""
    db = root / "group-phrase-index.sqlite"
    connection = sqlite3.connect(db)
    connection.executescript(
        """
        CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE word_stats (form TEXT PRIMARY KEY, occurrences INTEGER,
            documents INTEGER, groups INTEGER, upos TEXT, lemma TEXT, cng TEXT);
        CREATE TABLE pair_stats (left_form TEXT, right_form TEXT,
            occurrences INTEGER, documents INTEGER, left_lemma TEXT,
            right_lemma TEXT, cng TEXT);
        INSERT INTO meta VALUES
            ('index_format', 'coleslaw-index'),
            ('schema_version', '1');
        INSERT INTO word_stats VALUES
            ('kuča', 60, 12, 1, 'NOUN', 'kuča', 'Case=Nom|Gender=Fem|Number=Sing'),
            ('modrega', 8, 3, 1, 'ADJ', 'moder', 'Case=Gen|Gender=Masc|Number=Sing');
        """
    )
    connection.execute(
        "INSERT INTO word_stats VALUES"
        " ('velikega', 10, 3, ?, 'ADJ', 'velik', ?)",
        (anchor_groups, anchor_cng),
    )
    connection.execute(
        "INSERT INTO pair_stats VALUES"
        " ('velika', 'kuča', 80, ?, 'velik', 'kuča', ?)",
        (anchor_pair_docs, anchor_pair_cng),
    )
    if with_lead_pair:
        connection.execute(
            "INSERT INTO pair_stats VALUES"
            " ('modra', 'kuča', 40, ?, 'moder', 'kuča',"
            " 'Case=Nom|Gender=Fem|Number=Sing')",
            (lead_pair_docs,),
        )
    connection.commit()
    connection.close()
    return db


def _group(
    index: object,
    text: str = GROUP_TEXT,
    anchor: Candidate = GROUP_ANCHOR,
    tokens: list | None = None,
    intervals: list = (),
) -> object:
    if tokens is None:
        tokens = tokenize(text, list(intervals))
    return derive_modifier_group(
        text,
        tokens,
        list(intervals),
        index,  # type: ignore[arg-type]
        anchor,
        DEFAULT_PROTECTION_POLICY,
    )


class ModifierGroupProofTests(unittest.TestCase):
    """Order 056-a, R1: the proven group records exact original
    offsets and BOTH members' proved options; every veto, ambiguity,
    stale-input and non-lowercase case retains the established
    ordinary route (None)."""

    def _index(self, **kwargs: object) -> coleslaw_index.ColeslawIndex:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        return coleslaw_index.ColeslawIndex(
            _group_index_db(Path(temp.name), **kwargs)
        )

    def test_proven_group_records_offsets_and_proved_options(self) -> None:
        group = _group(self._index())
        self.assertIsInstance(group, ModifierGroup)
        lead, exact = group.members
        self.assertEqual(
            (lead.token.start, lead.token.end, lead.token.text),
            (6, 13, "modrega"),
        )
        self.assertEqual(lead.options, ("modra",))
        self.assertEqual(
            (exact.token.start, exact.token.end, exact.token.text),
            (14, 22, "velikega"),
        )
        self.assertEqual(exact.options, ("velika",))
        self.assertEqual(
            (group.noun.start, group.noun.end, group.noun.text),
            (23, 27, "kuča"),
        )
        # Source order: lead before exact, exact before the preserved
        # (read-only) noun.
        self.assertLess(lead.token.start, exact.token.start)
        self.assertLess(exact.token.end, group.noun.start)

    def test_modifier_options_filters_same_noun_surface(self) -> None:
        index = self._index()
        self.assertEqual(modifier_options("velikega", "kuča", index), ("velika",))
        self.assertEqual(modifier_options("modrega", "kuča", index), ("modra",))
        # An unattested noun surface yields no anchored-noun proof.
        self.assertEqual(modifier_options("velikega", "dom", index), ())
        with self.assertRaises(TypeError):
            modifier_options(None, "kuča", index)  # type: ignore[arg-type]

    def test_compatible_agreement_keeps_ordinary_route(self) -> None:
        index = self._index(anchor_cng="Case=Nom|Gender=Fem|Number=Sing")
        self.assertIsNone(_group(index))

    def test_ambiguous_lemma_pos_keeps_ordinary_route(self) -> None:
        index = self._index(anchor_groups=2)
        self.assertIsNone(_group(index))

    def test_pair_below_repeated_attestation_keeps_ordinary_route(self) -> None:
        index = self._index(anchor_pair_docs=1)
        self.assertIsNone(_group(index))

    def test_pair_cng_mismatch_is_not_the_anchored_noun(self) -> None:
        index = self._index(anchor_pair_cng="Case=Gen|Gender=Fem|Number=Sing")
        self.assertIsNone(_group(index))

    def test_missing_lead_evidence_keeps_ordinary_route(self) -> None:
        index = self._index(with_lead_pair=False)
        self.assertIsNone(_group(index))

    def test_no_preceding_modifier_keeps_ordinary_route(self) -> None:
        index = self._index()
        # A preceding token with no anchored-noun proof.
        anchor = Candidate(6, 19, "velikega kuča", GRAMMAR_SCORE, {})
        self.assertIsNone(
            _group(index, text="To je velikega kuča.", anchor=anchor)
        )
        # No preceding token at all.
        anchor = Candidate(0, 13, "velikega kuča", GRAMMAR_SCORE, {})
        self.assertIsNone(
            _group(index, text="velikega kuča.", anchor=anchor)
        )

    def test_unproved_contiguity_keeps_ordinary_route(self) -> None:
        index = self._index()
        # A two-space gap is not proved single-space contiguity.
        text = "To je modrega  velikega kuča."
        anchor = Candidate(15, 28, "velikega kuča", GRAMMAR_SCORE, {})
        self.assertIsNone(_group(index, text=text, anchor=anchor))
        # A protected gap is rejected by the existing open-gap proof.
        self.assertIsNone(
            _group(index, intervals=[Interval(13, 14, "test")])
        )
        self.assertIsNone(
            _group(index, intervals=[Interval(22, 23, "test")])
        )

    def test_protected_overlap_rejected_even_with_stale_tokens(self) -> None:
        index = self._index()
        tokens = tokenize(GROUP_TEXT, [])  # derived before the interval
        # Protection overlapping a member span (NOT a gap): only the
        # direct region rejection catches it.
        self.assertIsNone(
            _group(index, tokens=tokens, intervals=[Interval(6, 9, "test")])
        )
        self.assertIsNone(
            _group(index, tokens=tokens, intervals=[Interval(25, 27, "test")])
        )
        # A stale token whose slice no longer equals the original text.
        stale = list(tokens)
        stale[2] = replace(stale[2], text="stale")
        self.assertIsNone(_group(index, tokens=stale))

    def test_stale_or_partial_anchor_keeps_ordinary_route(self) -> None:
        index = self._index()
        stale = Candidate(14, 27, "stale text", GRAMMAR_SCORE, {})
        self.assertIsNone(_group(index, anchor=stale))
        partial = Candidate(18, 27, "likega kuča", GRAMMAR_SCORE, {})
        self.assertIsNone(_group(index, anchor=partial))
        triple = Candidate(6, 27, "modrega velikega kuča", GRAMMAR_SCORE, {})
        self.assertIsNone(_group(index, anchor=triple))

    def test_non_lowercase_unit_abstains(self) -> None:
        index = self._index()
        # Titlecase lead: the phrase evidence qualifies lowercase
        # only - abstain, keep the established ordinary route.
        anchor = Candidate(14, 27, "velikega kuča", GRAMMAR_SCORE, {})
        self.assertIsNone(
            _group(index, text="To je Modrega velikega kuča.", anchor=anchor)
        )
        # Titlecase noun: same abstention.
        anchor = Candidate(14, 27, "velikega Kuča", GRAMMAR_SCORE, {})
        self.assertIsNone(
            _group(index, text="To je modrega velikega Kuča.", anchor=anchor)
        )

    def test_lookup_failure_is_fail_closed(self) -> None:
        class _FailingIndex:
            def phrase(self, left: str, right: str) -> tuple[str, ...]:
                raise sqlite3.OperationalError("boom")

        tokens = tokenize(GROUP_TEXT, [])
        with self.assertRaises(GrammarLookupError):
            _group(_FailingIndex(), tokens=tokens)
        with self.assertRaises(GrammarLookupError):
            modifier_options("velikega", "kuča", _FailingIndex())


if __name__ == "__main__":
    unittest.main()

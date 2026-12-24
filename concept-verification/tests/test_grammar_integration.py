"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE.

Order 051-a, R5: the opt-in COLESLAW grammar route through the
ACTUAL runnable chain core - real read-only tiny SQLite corpus, real
repair policy, real runtime detection, real preparation
(``prepare_targets``), real acceptance and composed validation, real
read-only COLESLAW schema-v2 index (synthetic SQLite file) and a fake
structural reviewer capturing the prepared ``BatchTarget``s.

Ordered evidence (primary): the demonstrated disagreement
``spornega odločbe`` becomes the EXACT two-word target carrying the
bounded same-lemma options in the target's ``suggestions`` (exactly
what the GaMS ``moznosti`` array serializes), ONE review call for the
whole answer, the keep decision returns the exact completed original,
and the no-grammar control keeps the historical single-word
selection with EMPTY suggestions.

Order 056-a additions (secondary): the bounded two-modifier
fixed-noun group through the same actual chain core - the exact
length-expanding first edit (second call on the updated local view),
the group preserved when the second member is kept or refused
(no partial group edit), the established group skipped as a unit
under a one-call cap, the strict-mode plus concurrency-2 group run
without exception, and the cancellation-between-members usage
ledger (completed first call known, mid-second unknown).
"""

from __future__ import annotations

import os
import sqlite3
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from socket import socketpair
from typing import cast
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import coleslaw_index  # noqa: E402
import composed_validation  # noqa: E402
import proxy  # noqa: E402
import review_policy  # noqa: E402
from batch_review import (  # noqa: E402
    BatchProposal,
    BatchResult,
    BatchTarget,
    BatchUsage,
)
from request_lifecycle import (  # noqa: E402
    CancellationScope,
    RequestCancelled,
)
from tests.test_coleslaw_index import (  # noqa: E402
    _lemma_form_row,
    _make_index,
    _pattern_row,
    _word_row,
)
from tests.test_coleslaw_integration import (  # noqa: E402
    GROUP_ANSWER,
    GROUP_EXACT,
    GROUP_EXACT_REPLACEMENT,
    GROUP_LEAD,
    GROUP_LEAD_REPLACEMENT,
    _group_index_db,
)
from tests.test_review_batch import _real_spec  # noqa: E402

# Synthetic fixture: one demonstrated adjective/noun disagreement
# (``spornega`` Gen-Masc vs ``odločbe`` Gen-Fem); the filler words are
# corpus-known, so the only legacy suspicions are the two unknown
# single words the grammar phrase out-scores and subsumes.
ANSWER = "To je spornega odločbe."
PHRASE_TARGET = "spornega odločbe"
PHRASE_REPLACEMENT = "sporne odločbe"

# Order 056-a: the EXACT length-expanding group variant.  The
# published HTTP group regression's lead edit shrinks (modrega 7 ->
# modra 5); here the observed lead ``mal`` (ADJ Gen-Masc-Sing,
# lemma ``mal``) is SHORTER than its attested same-noun option
# ``mala`` (Nom-Fem-Sing), so the group's first edit GROWS the
# local view that the second member call is prepared on.
EXPAND_ANSWER = "To je mal velikega kuča."
EXPAND_REPAIRED = "To je mala velika kuča."


def _grammar_corpus(root: Path) -> Path:
    """Owned tiny real SQLite corpus: known filler words only, so the
    two fixture words are UNAVAILABLE (the legacy single-word
    suspicions the grammar phrase must win over)."""
    db = root / "tiny-grammar.sqlite"
    connection = sqlite3.connect(db)
    connection.executescript(
        """
        CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE unigram (word TEXT PRIMARY KEY, count INTEGER NOT NULL);
        CREATE TABLE bigram (phrase TEXT PRIMARY KEY, count INTEGER NOT NULL);
        CREATE TABLE trigram (phrase TEXT PRIMARY KEY, count INTEGER NOT NULL);
        CREATE TABLE middle (left_word TEXT, right_word TEXT, middle_word TEXT, count INTEGER,
            PRIMARY KEY(left_word,right_word,middle_word));
        INSERT INTO unigram VALUES ('to',100),('je',100);
        """
    )
    connection.commit()
    connection.close()
    return db


def _grammar_index(root: Path) -> Path:
    """Synthetic COLESLAW schema-v2 index (the demonstrated fixture):
    the lemma ``sporen`` ADJ carries the attested Gen-Fem-Sing form
    ``sporne`` and the Gen-Masc-Sing form ``spornega``; the lemma
    ``odločba`` NOUN carries the Gen-Fem-Sing form ``odločbe``; the
    ADJ Gen-Fem-Sing -> NOUN Gen-Fem-Sing pattern is attested.  No
    ``pair_stats`` rows: the legacy COLESLAW phrase route has no
    evidence and abstains."""
    return _make_index(
        root,
        [
            _word_row("spornega", 12, 5, upos="ADJ", lemma="sporen"),
            _word_row("sporne", 30, 9, upos="ADJ", lemma="sporen"),
            _word_row("odločbe", 40, 9, upos="NOUN", lemma="odločba"),
        ],
        [],
        [
            _lemma_form_row(
                "spornega", "sporen", "ADJ", "Gen", "Masc", "Sing", None, None, 12, 5
            ),
            _lemma_form_row(
                "sporne", "sporen", "ADJ", "Gen", "Fem", "Sing", None, None, 30, 9
            ),
            _lemma_form_row(
                "odločbe", "odločba", "NOUN", "Gen", "Fem", "Sing", None, None, 40, 9
            ),
        ],
        [
            _pattern_row(
                ("ADJ", "Gen", "Fem", "Sing", None),
                ("NOUN", "Gen", "Fem", "Sing", None),
                42,
            ),
        ],
    )


def _expand_group_index_db(root: Path) -> Path:
    """The 056-a group fixture with the observed lead swapped to the
    shorter ``mal`` (lemma ``mal``): the pair (velikega/masc) x
    (kuča/fem) keeps its attested same-noun support (velika, kuča)
    and the lead's attested option is the EXPANDING form mala -
    pattern_stats stays empty (a missing pattern is 0, never
    support), exactly like the base group fixture."""
    db = root / "group-expand-index.sqlite"
    connection = sqlite3.connect(db)
    connection.executescript(
        """
        CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE word_stats (form TEXT PRIMARY KEY, occurrences INTEGER,
            documents INTEGER, groups INTEGER, upos TEXT, lemma TEXT, cng TEXT);
        CREATE TABLE pair_stats (left_form TEXT, right_form TEXT,
            occurrences INTEGER, documents INTEGER, left_lemma TEXT,
            right_lemma TEXT, cng TEXT);
        CREATE TABLE lemma_forms (form TEXT, lemma TEXT, upos TEXT,
            "case" TEXT, gender TEXT, number TEXT, verbform TEXT,
            degree TEXT, occurrences INTEGER, documents INTEGER);
        CREATE TABLE pattern_stats (left_upos TEXT, left_case TEXT,
            left_gender TEXT, left_number TEXT, left_verbform TEXT,
            right_upos TEXT, right_case TEXT, right_gender TEXT,
            right_number TEXT, right_verbform TEXT, occurrences INTEGER);
        INSERT INTO meta VALUES
            ('index_format', 'coleslaw-index'),
            ('schema_version', '2');
        INSERT INTO word_stats VALUES
            ('kuča', 60, 12, 1, 'NOUN', 'kuča', 'Case=Nom|Gender=Fem|Number=Sing'),
            ('mal', 6, 2, 1, 'ADJ', 'mal', 'Case=Gen|Gender=Masc|Number=Sing'),
            ('velikega', 10, 3, 1, 'ADJ', 'velik', 'Case=Gen|Gender=Masc|Number=Sing');
        INSERT INTO pair_stats VALUES
            ('mala', 'kuča', 40, 8, 'mal', 'kuča',
                'Case=Nom|Gender=Fem|Number=Sing'),
            ('velika', 'kuča', 80, 15, 'velik', 'kuča',
                'Case=Nom|Gender=Fem|Number=Sing');
        INSERT INTO lemma_forms VALUES
            ('mal', 'mal', 'ADJ', 'Gen', 'Masc', 'Sing', NULL, 'Pos', 6, 2),
            ('mala', 'mal', 'ADJ', 'Nom', 'Fem', 'Sing', NULL, 'Pos', 40, 8),
            ('velikega', 'velik', 'ADJ', 'Gen', 'Masc', 'Sing', NULL, 'Pos', 10, 3),
            ('velika', 'velik', 'ADJ', 'Nom', 'Fem', 'Sing', NULL, 'Pos', 80, 15),
            ('kuča', 'kuča', 'NOUN', 'Nom', 'Fem', 'Sing', NULL, NULL, 60, 12);
        """
    )
    connection.commit()
    connection.close()
    return db


class _GroupScriptReviewer:
    """Fake structural reviewer for the 056-a group cases: one exact
    scripted replacement per target text (keep everywhere else - the
    null/keep second member) with every dispatched (sentence,
    target text) pair recorded - the direct-core stand-in for the
    GaMS wire's pred/za context proof."""

    def __init__(self, replacements: dict[str, str]) -> None:
        self.replacements = replacements
        self.calls = 0
        self.sent: list[tuple[str, str]] = []

    def review_batch(
        self, sentence: str, targets: tuple[BatchTarget, ...]
    ) -> BatchResult:
        self.calls += 1
        for target in targets:
            self.sent.append((sentence, target.target))
        return BatchResult(
            {
                item.id: BatchProposal(
                    item.id,
                    item.target not in self.replacements,
                    self.replacements.get(item.target),
                    False,
                )
                for item in targets
            },
            None,
        )


class _KeepReviewer:
    """Fake structural reviewer: keeps every target (no edits) and
    records every prepared batch exactly as dispatched."""

    def __init__(self) -> None:
        self.calls = 0
        self.sent: list[tuple[str, tuple[BatchTarget, ...]]] = []

    def review_batch(
        self, sentence: str, targets: tuple[BatchTarget, ...]
    ) -> BatchResult:
        self.calls += 1
        self.sent.append((sentence, targets))
        return BatchResult(
            {
                t.id: BatchProposal(t.id, True, None, False)
                for t in targets
            },
            None,
        )


class _FixedReviewer:
    """Fake structural reviewer: a scripted replacement for each
    target text it is given (keep=False exactly there, keep=True
    everywhere else) - the minimal two-edit scenario of order
    054-a, R1 (one earlier length-changing spelling edit plus the
    accepted grammar phrase edit)."""

    def __init__(self, replacements: dict[str, str]) -> None:
        self.replacements = replacements

    def review_batch(
        self, sentence: str, targets: tuple[BatchTarget, ...]
    ) -> BatchResult:
        return BatchResult(
            {
                item.id: BatchProposal(
                    item.id,
                    item.target not in self.replacements,
                    self.replacements.get(item.target),
                    False,
                )
                for item in targets
            },
            None,
        )


class GrammarIntegrationTests(unittest.TestCase):
    """Order 051-a, R5: grammar route suggestions through the actual
    runnable chain core (detection -> preparation -> review ->
    acceptance -> composed validation)."""

    def setUp(self) -> None:
        configured = os.environ.get("CONCEPT_PANDOC", "").strip()
        if not configured:
            raise unittest.SkipTest("qualified CONCEPT_PANDOC not configured")
        self._temp = tempfile.TemporaryDirectory()
        root = Path(self._temp.name)
        self.db = _grammar_corpus(root)
        self.index = coleslaw_index.ColeslawIndex(_grammar_index(root))
        self.reviewer = _KeepReviewer()
        self._group_index_count = 0

    def tearDown(self) -> None:
        self._temp.cleanup()

    def test_disagreement_pair_is_one_phrase_target_with_options(self) -> None:
        engine = proxy.RepairEngine(
            self.db,
            self.reviewer,
            pandoc=_real_spec(),
            policy=review_policy.DEFAULT_POLICY,
            grammar=self.index,
        )
        engine.begin_request()
        repaired = engine.repair(ANSWER)
        # The keep decision applies no edit: the exact completed
        # original comes back.
        self.assertEqual(repaired, ANSWER)
        self.assertEqual(self.reviewer.calls, 1)
        sentence, targets = self.reviewer.sent[0]
        self.assertEqual(sentence, ANSWER)
        # ONE target: the exact two-word phrase (the legacy single
        # word suspicions are subsumed by the higher-scored phrase),
        # carrying the bounded same-lemma options - exactly what the
        # GaMS moznosti array serializes.
        self.assertEqual(len(targets), 1)
        target = targets[0]
        self.assertEqual(target.id, "t0")
        self.assertEqual(target.target, PHRASE_TARGET)
        self.assertEqual(target.suggestions, (PHRASE_REPLACEMENT,))
        details = engine.take_details()
        self.assertEqual(len(details), 1)
        batch = cast(dict[str, object], details[0]["review_batch"])
        self.assertEqual(
            batch,
            {
                "calls": 1,
                "targets": 1,
                "outcome": "ok",
                "reason": None,
                "usage": "unknown",
            },
        )

    def test_without_grammar_route_the_singles_stay_single(self) -> None:
        # Control: the same chain with the grammar route disabled
        # (and an explicit allowance for both single-word suspicions)
        # keeps the historical single-word selection with EMPTY
        # suggestions - the phrase and its options exist ONLY on the
        # enabled route.
        policy = replace(
            review_policy.DEFAULT_POLICY,
            targets_per_call=2,
            characters_per_call=8,
        )
        engine = proxy.RepairEngine(
            self.db,
            self.reviewer,
            pandoc=_real_spec(),
            policy=policy,
        )
        engine.begin_request()
        repaired = engine.repair(ANSWER)
        self.assertEqual(repaired, ANSWER)
        self.assertEqual(self.reviewer.calls, 1)
        _sentence, targets = self.reviewer.sent[0]
        self.assertEqual([t.target for t in targets], ["spornega", "odločbe"])
        self.assertTrue(all(t.suggestions == () for t in targets))

    def test_rebased_composed_recheck_under_length_changes(self) -> None:
        # Order 054-a, R1: an accepted grammar phrase edit must
        # survive composed-result validation when an EARLIER
        # length-changing spelling edit shifts its rebased
        # coordinates - the shrinking ("Napaakk"->"Napaka") and the
        # expanding ("Napk"->"Napaka") prefix both prove the exact
        # rebased slice.  An injected rederive veto (the composed
        # view re-derives no options) then rejects exactly the
        # grammar edit with its group, preserves the spelling edit
        # and the immutable original, and the hook must have seen
        # the exact rebased phrase slice of the composed view.
        for noisy, clean in (("Napaakk", "Napaka"), ("Napk", "Napaka")):
            with self.subTest(noisy=noisy):
                original = f"{noisy} tu je spornega odločbe."
                fixes = {noisy: clean, PHRASE_TARGET: PHRASE_REPLACEMENT}
                policy = replace(
                    review_policy.DEFAULT_POLICY,
                    characters_per_call=8,
                    post_llm_verification=False,
                )
                engine = proxy.RepairEngine(
                    self.db,
                    _FixedReviewer(fixes),
                    pandoc=_real_spec(),
                    policy=policy,
                    grammar=self.index,
                )
                engine.begin_request()
                self.assertEqual(
                    engine.repair(original),
                    f"{clean} tu je sporne odločbe.",
                )
                # The veto pass: the same edits, but the composed
                # re-derivation refuses support for the grammar
                # slice - only the spelling edit may survive.
                engine = proxy.RepairEngine(
                    self.db,
                    _FixedReviewer(fixes),
                    pandoc=_real_spec(),
                    policy=policy,
                    grammar=self.index,
                )
                engine.begin_request()
                with patch.object(
                    proxy, "rederive_grammar", return_value=()
                ) as recheck:
                    self.assertEqual(
                        engine.repair(original),
                        f"{clean} tu je spornega odločbe.",
                    )
                view, start, end = recheck.call_args.args[:3]
                self.assertEqual(view[start:end], PHRASE_TARGET)
                self.assertEqual(start, len(f"{clean} tu je "))

    def test_adjective_only_grammar_replacement_leaves_phrase_unchanged(self) -> None:
        # Order 055-a, R3: a mistaken replacement containing ONLY
        # the adjective (a different token count from the proved
        # two-unit phrase target) must leave the entire phrase
        # unchanged, with the fixed content-free topology reason -
        # even with the legacy corpus veto disabled.  The validated
        # full-phrase replacement (the 054-a rebase test) stays
        # eligible.
        engine = proxy.RepairEngine(
            self.db,
            _FixedReviewer({PHRASE_TARGET: "sporne"}),
            pandoc=_real_spec(),
            policy=replace(
                review_policy.DEFAULT_POLICY,
                characters_per_call=8,
                post_llm_verification=False,
            ),
            grammar=self.index,
        )
        engine.begin_request()
        self.assertEqual(engine.repair(ANSWER), ANSWER)
        details = engine.take_details()
        decisions = cast(
            list[dict[str, object]], details[0]["reviewer_decisions"]
        )
        acceptance = cast(dict[str, object], decisions[0]["acceptance"])
        self.assertEqual(acceptance["accepted"], False)
        self.assertEqual(acceptance["reason"], proxy.PROPOSAL_TOPOLOGY_REJECTED)
        self.assertEqual(acceptance["replacement"], None)

    def test_malicious_grammar_edit_does_not_shadow_spelling_edit(self) -> None:
        # Order 055-a, R3: the adjacent UNRELATED accepted spelling
        # edit (earlier, length-changing) must survive while the
        # malicious adjective-only grammar replacement is rejected -
        # the phrase stays byte-exact in the repaired answer.
        engine = proxy.RepairEngine(
            self.db,
            _FixedReviewer({"Napaakk": "Napaka", PHRASE_TARGET: "sporne"}),
            pandoc=_real_spec(),
            policy=replace(
                review_policy.DEFAULT_POLICY,
                characters_per_call=8,
                post_llm_verification=False,
            ),
            grammar=self.index,
        )
        engine.begin_request()
        self.assertEqual(
            engine.repair("Napaakk tu je spornega odločbe."),
            "Napaka tu je spornega odločbe.",
        )
        details = engine.take_details()
        decisions = cast(
            list[dict[str, object]], details[0]["reviewer_decisions"]
        )
        reasons = {
            cast(str, cast(dict[str, object], d["acceptance"])["reason"])
            for d in decisions
        }
        self.assertIn(proxy.PROPOSAL_TOPOLOGY_REJECTED, reasons)

    # ------------------------------------------------------------------
    # Order 056-a: the bounded two-modifier fixed-noun group through
    # the same actual chain core (sequential source-order single-
    # target calls, the second on the updated local view, the
    # anchored noun never edited).
    # ------------------------------------------------------------------

    def _group_index(
        self, *, expand: bool = False
    ) -> coleslaw_index.ColeslawIndex:
        # One fresh private subdirectory per build: the fixture
        # builders write fixed file names into their root, so
        # repeated builds inside one test (subtests, cancellation
        # runs) need distinct roots.
        self._group_index_count += 1
        sub = Path(self._temp.name) / f"group-{self._group_index_count}"
        sub.mkdir()
        builder = _expand_group_index_db if expand else _group_index_db
        return coleslaw_index.ColeslawIndex(builder(sub))

    def test_group_expansion_first_edit_rebases_second_call(self) -> None:
        # Order 056-a: the EXACT length-expanding group variant -
        # the first member edit GROWS the local view (mal 3 -> mala
        # 4) before the second member is prepared on the rebased
        # coordinates; the anchored noun stays and the final edits
        # ride the EXACT original spans.
        index = self._group_index(expand=True)
        reviewer = _GroupScriptReviewer(
            {"mal": "mala", GROUP_EXACT: GROUP_EXACT_REPLACEMENT}
        )
        engine = proxy.RepairEngine(
            self.db,
            reviewer,
            pandoc=_real_spec(),
            policy=replace(
                review_policy.DEFAULT_POLICY, characters_per_call=16
            ),
            gams_edge_trim=True,
            coleslaw=index,
            grammar=index,
        )
        engine.begin_request()
        self.assertEqual(engine.repair(EXPAND_ANSWER), EXPAND_REPAIRED)
        self.assertEqual(reviewer.calls, 2)
        # Sequential source order: the lead first on the EXACT
        # original, the anchor second on the UPDATED local view (the
        # approved first edit already applied).
        self.assertEqual(reviewer.sent[0], (EXPAND_ANSWER, "mal"))
        self.assertEqual(
            reviewer.sent[1], ("To je mala velikega kuča.", GROUP_EXACT)
        )
        # The anchored noun is never edited: the authoritative
        # outcome keeps the exact ORIGINAL spans of both member
        # edits.
        self.assertEqual(
            engine.take_repair_outcome(),
            (
                EXPAND_ANSWER,
                (
                    (6, 9, "mala"),
                    (10, 18, GROUP_EXACT_REPLACEMENT),
                ),
                EXPAND_REPAIRED,
            ),
        )
        details = engine.take_details()
        self.assertEqual(
            cast(dict[str, object], details[0]["review_batch"]),
            {
                "calls": 2,
                "targets": 2,
                "outcome": "ok",
                "reason": None,
                "usage": "unknown",
            },
        )

    def test_group_second_keep_or_refusal_preserves_the_group(self) -> None:
        # Order 056-a: a proven group's edits stand ONLY when BOTH
        # members carry an accepted record.  The second member kept
        # (null) or topology-refused (a two-word reply for the
        # one-token member) leaves a partial group: the surviving
        # first member's record is dropped with the existing
        # composed-rejected disposition and the EXACT completed
        # original is delivered, anchored noun included.
        for label, script, second_reason in (
            (
                "second-kept",
                {GROUP_LEAD: GROUP_LEAD_REPLACEMENT},
                "reviewer-kept",
            ),
            (
                "second-refused",
                {
                    GROUP_LEAD: GROUP_LEAD_REPLACEMENT,
                    GROUP_EXACT: "velika kuča",
                },
                proxy.PROPOSAL_TOPOLOGY_REJECTED,
            ),
        ):
            with self.subTest(label=label):
                index = self._group_index()
                reviewer = _GroupScriptReviewer(script)
                engine = proxy.RepairEngine(
                    self.db,
                    reviewer,
                    pandoc=_real_spec(),
                    policy=replace(
                        review_policy.DEFAULT_POLICY,
                        characters_per_call=16,
                    ),
                    gams_edge_trim=True,
                    coleslaw=index,
                    grammar=index,
                )
                engine.begin_request()
                self.assertEqual(engine.repair(GROUP_ANSWER), GROUP_ANSWER)
                # Both members were dispatched sequentially; the
                # second ran on the updated local view (the first
                # edit already applied) even though no group edit
                # may survive.
                self.assertEqual(reviewer.calls, 2)
                self.assertEqual(
                    reviewer.sent[1],
                    ("To je modra velikega kuča.", GROUP_EXACT),
                )
                self.assertEqual(
                    engine.take_repair_outcome(),
                    (GROUP_ANSWER, (), GROUP_ANSWER),
                )
                details = engine.take_details()
                decisions = cast(
                    list[dict[str, object]],
                    details[0]["reviewer_decisions"],
                )
                self.assertEqual(len(decisions), 2)
                self.assertEqual(
                    cast(dict[str, object], decisions[0]["acceptance"]),
                    {
                        "accepted": False,
                        "reason": composed_validation.COMPOSED_REJECTED,
                        "replacement": None,
                    },
                )
                self.assertEqual(
                    cast(dict[str, object], decisions[1]["acceptance"]),
                    {
                        "accepted": False,
                        "reason": second_reason,
                        "replacement": None,
                    },
                )

    def test_low_cap_skips_established_group_as_unit(self) -> None:
        # Order 056-a: with B = 1 the established group's FULL
        # two-call reservation does not fit at its rank: the group
        # is skipped AS A UNIT - neither member rides the ordinary
        # route alone (the no-partial-fallback rule) and the anchor
        # alarm is not reviewed through the ordinary route either -
        # and the exact completed original returns with ZERO review
        # calls.
        index = self._group_index()
        reviewer = _GroupScriptReviewer(
            {
                GROUP_LEAD: GROUP_LEAD_REPLACEMENT,
                GROUP_EXACT: GROUP_EXACT_REPLACEMENT,
            }
        )
        engine = proxy.RepairEngine(
            self.db,
            reviewer,
            pandoc=_real_spec(),
            policy=replace(
                review_policy.DEFAULT_POLICY, characters_per_call=29
            ),
            gams_edge_trim=True,
            coleslaw=index,
            grammar=index,
        )
        engine.begin_request()
        self.assertEqual(engine.repair(GROUP_ANSWER), GROUP_ANSWER)
        self.assertEqual(reviewer.calls, 0)
        self.assertEqual(
            engine.take_repair_outcome(), (GROUP_ANSWER, (), GROUP_ANSWER)
        )
        details = engine.take_details()
        # No ordinary candidate survived the unit-skip: the anchor
        # stays dropped, the member spans exclude their singles
        # (no partial member review) and nothing else was eligible.
        self.assertEqual(
            cast(list[dict[str, object]], details[0]["reviewer_decisions"]),
            [],
        )
        # No review was dispatched at all: the aggregate record
        # keeps its initial skipped shape (zero calls, zero
        # targets, explicit unknown usage).
        self.assertEqual(
            cast(dict[str, object], details[0]["review_batch"]),
            {
                "calls": 0,
                "targets": 0,
                "outcome": "skipped",
                "reason": None,
                "usage": "unknown",
            },
        )

    def test_strict_concurrency_two_group_runs_without_exception(self) -> None:
        # Order 056-a (late strict-mode effect): with
        # post-verification ON and grouped work present the group's
        # view-edit evidence gate runs the existing owner-thread
        # corpus SQL, so the group's work item stays on the
        # request-owning thread even with the configured
        # process-wide concurrency of 2: NO exception, and both
        # member edits are rejected by the strict corpus gate
        # (modra/velika are absent from the tiny corpus) - the
        # exact completed original returns with both actual calls
        # accounted.
        index = self._group_index()
        reviewer = _GroupScriptReviewer(
            {
                GROUP_LEAD: GROUP_LEAD_REPLACEMENT,
                GROUP_EXACT: GROUP_EXACT_REPLACEMENT,
            }
        )
        engine = proxy.RepairEngine(
            self.db,
            reviewer,
            pandoc=_real_spec(),
            policy=replace(
                review_policy.DEFAULT_POLICY,
                characters_per_call=16,
                post_llm_verification=True,
                review_max_concurrency=2,
            ),
            gams_edge_trim=True,
            coleslaw=index,
            grammar=index,
        )
        engine.begin_request()
        self.assertEqual(engine.repair(GROUP_ANSWER), GROUP_ANSWER)
        self.assertEqual(reviewer.calls, 2)
        self.assertEqual(
            engine.take_repair_outcome(), (GROUP_ANSWER, (), GROUP_ANSWER)
        )
        details = engine.take_details()
        decisions = cast(
            list[dict[str, object]], details[0]["reviewer_decisions"]
        )
        self.assertEqual(len(decisions), 2)
        for decision in decisions:
            acceptance = cast(dict[str, object], decision["acceptance"])
            self.assertEqual(acceptance["accepted"], False)
            self.assertEqual(
                acceptance["reason"], "replacement-unigram-uncertain"
            )
            self.assertIsNone(acceptance["replacement"])
        self.assertEqual(
            cast(dict[str, object], details[0]["review_batch"]),
            {
                "calls": 2,
                "targets": 2,
                "outcome": "ok",
                "reason": None,
                "usage": "unknown",
            },
        )

    def test_cancellation_between_group_members_usage_ledger(self) -> None:
        # Order 056-a: cancellation never starts more work, and the
        # abort record keeps the EXISTING sticky-unknown /
        # completed-call usage semantics on the group's sequential
        # single-target exchanges: a cancel BETWEEN the members
        # keeps the completed first call's KNOWN usage, while a
        # cancel DURING the second member (attempted, no completed
        # result) stays explicit UNKNOWN - never partial-as-total.
        def run(cancel_at: str) -> dict[str, object]:
            calls: list[str] = []
            replacements = {
                GROUP_LEAD: GROUP_LEAD_REPLACEMENT,
                GROUP_EXACT: GROUP_EXACT_REPLACEMENT,
            }

            class Reviewer:
                def review_batch(self, text, targets):
                    target, = targets
                    calls.append(target.id)
                    scope.mark_review_dispatch_attempted()
                    if cancel_at == "mid-second" and len(calls) == 2:
                        scope._cancelled.set()
                        scope.raise_if_cancelled()
                    if cancel_at == "after-first":
                        scope._cancelled.set()
                    proposal = BatchProposal(
                        target.id, False, replacements[target.target], False
                    )
                    return BatchResult(
                        {target.id: proposal}, BatchUsage(15, 5, 20)
                    )

            received: list[dict[str, object]] = []
            client, remote = socketpair()
            with client, remote:
                scope = CancellationScope(client)
                index = self._group_index()
                engine = proxy.RepairEngine(
                    self.db,
                    Reviewer(),
                    pandoc=_real_spec(),
                    policy=replace(
                        review_policy.DEFAULT_POLICY,
                        characters_per_call=16,
                    ),
                    gams_edge_trim=True,
                    coleslaw=index,
                    grammar=index,
                )
                engine.begin_request(scope)
                try:
                    engine.repair(GROUP_ANSWER)
                except RequestCancelled:
                    engine.abort_request(received.extend)
                else:
                    raise AssertionError("cancellation did not propagate")
                return cast(dict[str, object], received[0]["review_batch"])

        with self.subTest(cancel_at="after-first"):
            self.assertEqual(
                run("after-first"),
                {
                    "calls": 1,
                    "targets": 0,
                    "outcome": "cancelled",
                    "reason": None,
                    "usage": {
                        "input_tokens": 15,
                        "output_tokens": 5,
                        "total_tokens": 20,
                    },
                },
            )
        with self.subTest(cancel_at="mid-second"):
            self.assertEqual(
                run("mid-second"),
                {
                    "calls": 2,
                    "targets": 0,
                    "outcome": "cancelled",
                    "reason": None,
                    "usage": "unknown",
                },
            )


if __name__ == "__main__":
    unittest.main()

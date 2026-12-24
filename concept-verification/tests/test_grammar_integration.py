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
"""

from __future__ import annotations

import os
import sqlite3
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from typing import cast
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import coleslaw_index  # noqa: E402
import proxy  # noqa: E402
import review_policy  # noqa: E402
from batch_review import (  # noqa: E402
    BatchProposal,
    BatchResult,
    BatchTarget,
)
from tests.test_coleslaw_index import (  # noqa: E402
    _lemma_form_row,
    _make_index,
    _pattern_row,
    _word_row,
)
from tests.test_review_batch import _real_spec  # noqa: E402

# Synthetic fixture: one demonstrated adjective/noun disagreement
# (``spornega`` Gen-Masc vs ``odločbe`` Gen-Fem); the filler words are
# corpus-known, so the only legacy suspicions are the two unknown
# single words the grammar phrase out-scores and subsumes.
ANSWER = "To je spornega odločbe."
PHRASE_TARGET = "spornega odločbe"
PHRASE_REPLACEMENT = "sporne odločbe"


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


if __name__ == "__main__":
    unittest.main()

"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE.

Order 055-a, R4 individual approval: the ACTUAL runnable engine core
with the enabled foreign route (fake operator tools from the
test_foreign_detection harness, one bounded list-mode scan per
request) proves that a positively attested (positive EXACT unigram)
Slovenian-PROVEN-known word - the actual scan's request-local
verdict - may be replaced only by a positively supported same-lemma
form (v2 attestation) or exact comparable context evidence (strictly
greater support in the same frozen-neighbor context).  Every other
replacement, including an unsupported synonym, is the fixed
content-free ``proposal-evidence-unproven`` rejection; absent
evidence is never an implicit veto.  No live tools, no network,
synthetic words only.
"""

from __future__ import annotations

import os
import sqlite3
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from typing import cast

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
from foreign_detection import ForeignRoute  # noqa: E402
from tests.test_coleslaw_index import (  # noqa: E402
    _lemma_form_row,
    _make_index,
)
from tests.test_foreign_detection import _ForeignHarness  # noqa: E402
from tests.test_review_batch import _real_spec  # noqa: E402


class _ReplacementReviewer:
    """A scripted single-target reviewer: one replacement for the
    word target under test (``krajna``/``glasna``); every other
    target is kept."""

    def __init__(self, replacement: str) -> None:
        self.replacement = replacement

    def review_batch(
        self, sentence: str, targets: tuple[BatchTarget, ...]
    ) -> BatchResult:
        return BatchResult(
            {
                item.id: BatchProposal(
                    item.id,
                    item.target not in ("krajna", "glasna"),
                    self.replacement
                    if item.target in ("krajna", "glasna")
                    else None,
                    False,
                )
                for item in targets
            },
            None,
        )


def _gate_corpus(root: Path, glasno_tu: int | None) -> Path:
    """Owned tiny real SQLite corpus: known filler words, the two
    positively attested rarity words (count 2, the R4 trigger) and
    the anchored bigram counts for the comparative context
    control."""
    db = root / "tiny-gate.sqlite"
    if db.exists():
        db.unlink()
    connection = sqlite3.connect(db)
    connection.executescript(
        """
        CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE unigram (word TEXT PRIMARY KEY, count INTEGER NOT NULL);
        CREATE TABLE bigram (phrase TEXT PRIMARY KEY, count INTEGER NOT NULL);
        CREATE TABLE trigram (phrase TEXT PRIMARY KEY, count INTEGER NOT NULL);
        CREATE TABLE middle (left_word TEXT, right_word TEXT, middle_word TEXT, count INTEGER,
            PRIMARY KEY(left_word,right_word,middle_word));
        INSERT INTO unigram VALUES ('to',100),('je',100),('tu',100),
            ('krajna',2),('glasna',2);
        INSERT INTO bigram VALUES ('glasna tu',3);
        """
    )
    if glasno_tu is not None:
        connection.execute(
            "INSERT INTO bigram VALUES ('glasno tu', ?)", (glasno_tu,)
        )
    connection.commit()
    connection.close()
    return db


def _gate_index(root: Path) -> Path:
    """Synthetic COLESLAW schema-v2 index: the two rarity words plus
    the supported same-lemma forms (lemma ``krajn`` NOUN), the
    different-lemma control pair (``glasna`` NOUN vs ``glasn``
    ADV) and NO row for the unsupported replacement ``samo``."""
    return _make_index(
        root,
        [],
        [],
        [
            _lemma_form_row(
                "krajna", "krajn", "NOUN", "Nom", "Fem", "Sing", None, None, 5, 2
            ),
            _lemma_form_row(
                "krajnih", "krajn", "NOUN", "Gen", "Fem", "Plur", None, None, 5, 2
            ),
            _lemma_form_row(
                "glasna", "glasna", "NOUN", "Nom", "Fem", "Sing", None, None, 5, 2
            ),
            _lemma_form_row(
                "glasno", "glasn", "ADV", None, None, "Sing", None, None, 5, 2
            ),
        ],
    )


class ProposalEvidenceGateTests(_ForeignHarness, unittest.TestCase):
    """Order 055-a, R4 individual approval through the actual engine
    (detection -> review -> topology-guard-free acceptance -> the
    individual approval gate -> composed validation)."""

    def setUp(self) -> None:
        super().setUp()
        configured = os.environ.get("CONCEPT_PANDOC", "").strip()
        if not configured:
            raise unittest.SkipTest("qualified CONCEPT_PANDOC not configured")
        self.hr_dic.write_text("", encoding="utf-8")
        self.sl_dic.write_text("krajna\nglasna\nglasno\n", encoding="utf-8")
        self.index = coleslaw_index.ColeslawIndex(_gate_index(Path(self.temp.name)))

    def _engine(self, db: Path, replacement: str):
        return proxy.RepairEngine(
            db,
            _ReplacementReviewer(replacement),
            pandoc=_real_spec(),
            policy=replace(
                review_policy.DEFAULT_POLICY,
                characters_per_call=8,
                post_llm_verification=False,
            ),
            coleslaw=self.index,
            foreign=ForeignRoute(index=self.index, policy=self.policy()),
        )

    def _decision_reasons(self, engine) -> dict[str, str]:
        details = engine.take_details()
        decisions = cast(list[dict[str, object]], details[0]["reviewer_decisions"])
        return {
            cast(str, cast(dict[str, object], d["candidate"])["text"]): cast(
                str, cast(dict[str, object], d["acceptance"])["reason"]
            )
            for d in decisions
        }

    def test_attested_known_word_refuses_unsupported_replacement(self) -> None:
        db = _gate_corpus(Path(self.temp.name), None)
        engine = self._engine(db, "samo")
        engine.begin_request()
        self.assertEqual(engine.repair("To je krajna tu."), "To je krajna tu.")
        reasons = self._decision_reasons(engine)
        self.assertEqual(reasons["krajna"], proxy.PROPOSAL_EVIDENCE_UNPROVEN)

    def test_same_lemma_form_stays_eligible(self) -> None:
        db = _gate_corpus(Path(self.temp.name), None)
        engine = self._engine(db, "krajnih")
        engine.begin_request()
        self.assertEqual(engine.repair("To je krajna tu."), "To je krajnih tu.")
        reasons = self._decision_reasons(engine)
        self.assertNotIn(proxy.PROPOSAL_EVIDENCE_UNPROVEN, reasons.values())

    def test_comparable_context_requires_greater_count(self) -> None:
        # The replacement co-occurring in the EXACT same context
        # still loses while its count does not exceed the attested
        # original's (no positive comparative support); strictly
        # greater support in the same context is the valid
        # near-miss.
        for glasno_tu, expected in ((1, "To je glasna tu."), (5, "To je glasno tu.")):
            with self.subTest(glasno_tu=glasno_tu):
                db = _gate_corpus(Path(self.temp.name), glasno_tu)
                engine = self._engine(db, "glasno")
                engine.begin_request()
                self.assertEqual(engine.repair("To je glasna tu."), expected)


if __name__ == "__main__":
    unittest.main()

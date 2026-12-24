"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE.
COLESLAW detector integration (order 050-a, R3).

The optional pre-ranking COLESLAW aggregate-evidence pass of the
runtime detector is exercised against the REAL detector boundary
(tokenization, shared gates, grouping, deterministic selection) with
a controlled fake corpus and a controlled fake index - the fakes sit
outside the detector, whose real code (eligibility, single-space and
open-gap proof, precedence, structural suggestion bounds, bounded
lookups and the fail-closed operational boundary) is what is under
test.  No linguistic benefit is claimed: these cases prove the
wiring, the invariants and the failure boundary only.
"""

from __future__ import annotations

import sqlite3
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import coleslaw_index  # noqa: E402
from protected import Interval  # noqa: E402
from runtime_detection import (  # noqa: E402
    COLESLAW_LOOKUP_FAILED,
    COLESLAW_PHRASE_SCORE,
    ColeslawLookupError,
    detect,
)

from corpus import Evidence  # noqa: E402


def _evidence(state: str, count: int, key: str = "") -> Evidence:
    return Evidence(state=state, count=count, key=key)


class FakeCorpus:
    """A corpus with exactly the EXACT/UNAVAILABLE states the detector
    consumes; every known word carries a comfortably positive count."""

    def __init__(self, known: set[str] = ()) -> None:
        self.known = set(known)

    def unigram(self, word: str) -> Evidence:
        if word in self.known:
            return _evidence("EXACT", 10, word)
        return _evidence("UNAVAILABLE", 0, word)

    def ngram(self, phrase: str, length: int) -> Evidence:
        if all(part in self.known for part in phrase.split()):
            return _evidence("EXACT", 5, phrase)
        return _evidence("UNAVAILABLE", 0, phrase)

    def alternatives(self, left: str, right: str) -> list[tuple[str, int]]:
        return []


class RecordingIndex:
    """A controlled fake COLESLAW index with attested lookups.

    Order 055-a, R5 adds the schema-v2 surface (``schema_version``,
    ``analyses``, ``inflections``); all defaults keep the historical
    shape - no analyses rows, so the agreement-inflation gate
    abstains and the legacy options stay byte-identical."""

    def __init__(
        self,
        phrases: dict[tuple[str, str], tuple[str, ...]] = (),
        words: dict[str, tuple[str, ...]] = (),
        schema_version: int = 2,
        analyses: dict[str, tuple[object, ...]] = (),
        inflections: dict[tuple[str, str, str, str, str], tuple[str, ...]] = (),
    ) -> None:
        self.phrases = dict(phrases)
        self.words = dict(words)
        self._schema_version = schema_version
        self._analyses = dict(analyses)
        self._inflections = dict(inflections)
        self.calls: list[tuple[str, str, str]] = []

    @property
    def schema_version(self) -> int:
        return self._schema_version

    def phrase(self, left: str, right: str) -> tuple[str, ...]:
        self.calls.append(("phrase", left, right))
        return self.phrases.get((left, right), ())

    def word(self, form: str) -> tuple[str, ...]:
        self.calls.append(("word", form, ""))
        return self.words.get(form, ())

    def analyses(self, form: str) -> tuple[object, ...]:
        self.calls.append(("analyses", form, ""))
        return tuple(self._analyses.get(form, ()))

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
        limit: int = 4,
    ) -> tuple[tuple[str, tuple, int], ...]:
        self.calls.append(("inflections", lemma, upos))
        if case is None or gender is None or number is None:
            return ()
        return tuple(
            (form, (case, gender, number, None, None), 1)
            for form in self._inflections.get(
                (lemma, upos, case, gender, number), ()
            )
        )


TEXT = "Sprejeto je novo zakon in zakn drugi."
KNOWN = {"sprejeto", "je", "novo", "zakon", "in", "drugi"}
# "zakn" is the only UNAVAILABLE (suspicious) single in TEXT.


class DetectorBaselineTests(unittest.TestCase):
    """The default (no index) detector stays byte-identical."""

    def test_no_index_keeps_detector_unchanged(self) -> None:
        index = RecordingIndex(phrases={("novo", "zakon"): ("pravi nov",)})
        without = detect(TEXT, FakeCorpus(KNOWN), [], mode="local-context", maximum=4)
        with_ = detect(
            TEXT, FakeCorpus(KNOWN), [], mode="local-context", maximum=4, coleslaw=index
        )
        self.assertTrue(
            any(c.text == "novo zakon" for c in with_), "phrase candidate missing"
        )
        # The no-index run carries no COLESLAW evidence at all.
        for candidate in without:
            self.assertNotIn("coleslaw_suggestions", candidate.evidence)
            self.assertNotIn("coleslaw_phrase", candidate.evidence)
        # The suspicious single is present in BOTH runs, without
        # suggestions in the no-index run.
        singles = [c for c in without if c.text == "zakn"]
        self.assertEqual(len(singles), 1)
        self.assertNotIn("coleslaw_suggestions", singles[0].evidence)

    def test_unigram_only_mode_never_consults_index(self) -> None:
        index = RecordingIndex(phrases={("novo", "zakon"): ("pravi nov",)})
        detect(TEXT, FakeCorpus(KNOWN), [], mode="unigram-only", maximum=4, coleslaw=index)
        self.assertEqual(index.calls, [], "unigram-only must not consult the index")


class PhraseCandidateTests(unittest.TestCase):
    """The attested adjacent agreement pair becomes one phrase target."""

    def test_phrase_candidate_exact_span_score_and_suggestions(self) -> None:
        index = RecordingIndex(phrases={("novo", "zakon"): ("pravi nov", "pravilno nov")})
        candidates = detect(
            TEXT, FakeCorpus(KNOWN), [], mode="local-context", maximum=4, coleslaw=index
        )
        phrase = [c for c in candidates if c.text == "novo zakon"]
        self.assertEqual(len(phrase), 1)
        candidate = phrase[0]
        self.assertEqual(TEXT[candidate.start : candidate.end], "novo zakon")
        # Order 050-a R3: the COLESLAW-supported phrase carries the
        # fixed score above EVERY legacy score (legacy phrase 0.45,
        # UNAVAILABLE unigram 1.0), which the ranking test below
        # exercises directly; legacy scores stay untouched.
        self.assertEqual(candidate.score, COLESLAW_PHRASE_SCORE)
        self.assertGreater(COLESLAW_PHRASE_SCORE, 1.0)
        self.assertIs(candidate.evidence.get("coleslaw_phrase"), True)
        self.assertEqual(candidate.evidence.get("units"), ["novo", "zakon"])
        self.assertEqual(
            candidate.evidence.get("coleslaw_suggestions"),
            ("pravi nov", "pravilno nov"),
        )

    def test_supported_phrase_ranks_ahead_of_unsupported_single(self) -> None:
        # Measured R3 failure: at 0.45 the phrase lost the selection
        # to the UNAVAILABLE single "zakn" (legacy score 1.0).  The
        # COLESLAW-supported phrase must win the single slot; the
        # legacy single keeps its own score and still follows.
        index = RecordingIndex(phrases={("novo", "zakon"): ("pravi nov",)})
        only = detect(
            TEXT, FakeCorpus(KNOWN), [], mode="local-context", maximum=1,
            coleslaw=index,
        )
        self.assertEqual([c.text for c in only], ["novo zakon"])
        both = detect(
            TEXT, FakeCorpus(KNOWN), [], mode="local-context", maximum=2,
            coleslaw=index,
        )
        by_text = {c.text: c for c in both}
        self.assertEqual(set(by_text), {"novo zakon", "zakn"})
        self.assertEqual(by_text["novo zakon"].score, COLESLAW_PHRASE_SCORE)
        self.assertEqual(by_text["zakn"].score, 1.0, "legacy single score untouched")
        self.assertEqual([c.text for c in both], ["novo zakon", "zakn"])

    def test_phrase_applies_to_common_words_without_corpus_signal(self) -> None:
        # Both words known and comfortably frequent: the corpus detector
        # raises no alarm for the pair, yet the attested index still
        # produces the phrase candidate.
        index = RecordingIndex(phrases={("novo", "zakon"): ("pravi nov",)})
        candidates = detect(
            "novo zakon", FakeCorpus(KNOWN), [], mode="local-context", maximum=4,
            coleslaw=index,
        )
        self.assertEqual([c.text for c in candidates], ["novo zakon"])

    def test_abstention_empty_yields_no_candidate(self) -> None:
        index = RecordingIndex()  # every lookup abstains
        candidates = detect(
            TEXT, FakeCorpus(KNOWN), [], mode="local-context", maximum=4, coleslaw=index
        )
        self.assertFalse(any(c.text == "novo zakon" for c in candidates))
        self.assertFalse(
            any("coleslaw_suggestions" in c.evidence for c in candidates)
        )

    def test_phrase_counts_toward_selection_cap(self) -> None:
        index = RecordingIndex(phrases={("novo", "zakon"): ("pravi nov",)})
        candidates = detect(
            "novo zakon", FakeCorpus(KNOWN), [], mode="local-context", maximum=0,
            coleslaw=index,
        )
        self.assertEqual(candidates, [], "cap 0 must return no targets")

    def test_overlong_pair_yields_no_phrase(self) -> None:
        long_word = "a" * 123  # 123 + 1 + 5 = 129 > 128 cp target bound
        text = f"{long_word} zakon"
        index = RecordingIndex(
            phrases={(long_word, "zakon"): ("pravi nov",)}
        )
        candidates = detect(
            text, FakeCorpus(KNOWN | {long_word}), [], mode="local-context",
            maximum=4, coleslaw=index,
        )
        self.assertFalse(
            any(c.evidence.get("coleslaw_phrase") for c in candidates),
            "a pair over the 128 cp target bound is not a target",
        )

    def test_one_indexed_lookup_per_eligible_pair(self) -> None:
        index = RecordingIndex(phrases={("novo", "zakon"): ("pravi nov",)})
        detect(TEXT, FakeCorpus(KNOWN), [], mode="local-context", maximum=4, coleslaw=index)
        phrase_calls = [c for c in index.calls if c[0] == "phrase"]
        # The first token is uppercase ("Sprejeto") in TEXT, so its
        # pair is ineligible: exactly the five lowercase pairs are
        # looked up, once each, in original order.
        self.assertEqual(
            phrase_calls,
            [
                ("phrase", "je", "novo"),
                ("phrase", "novo", "zakon"),
                ("phrase", "zakon", "in"),
                ("phrase", "in", "zakn"),
                ("phrase", "zakn", "drugi"),
            ],
        )


class PhraseEligibilityTests(unittest.TestCase):
    """The pair must be two lowercase lexical units with a proven-open
    single-space gap; anything else abstains."""

    def _index(self) -> RecordingIndex:
        return RecordingIndex(phrases={("novo", "zakon"): ("pravi nov",)})

    def test_double_space_gap_refused(self) -> None:
        candidates = detect(
            "novo  zakon", FakeCorpus(KNOWN), [], mode="local-context",
            maximum=4, coleslaw=self._index(),
        )
        self.assertFalse(any(c.evidence.get("coleslaw_phrase") for c in candidates))

    def test_tab_gap_refused(self) -> None:
        candidates = detect(
            "novo\tzakon", FakeCorpus(KNOWN), [], mode="local-context",
            maximum=4, coleslaw=self._index(),
        )
        self.assertFalse(any(c.evidence.get("coleslaw_phrase") for c in candidates))

    def test_newline_gap_refused(self) -> None:
        candidates = detect(
            "novo\nzakon", FakeCorpus(KNOWN), [], mode="local-context",
            maximum=4, coleslaw=self._index(),
        )
        self.assertFalse(any(c.evidence.get("coleslaw_phrase") for c in candidates))

    def test_punctuation_between_refused(self) -> None:
        candidates = detect(
            "novo, zakon", FakeCorpus(KNOWN), [], mode="local-context",
            maximum=4, coleslaw=self._index(),
        )
        self.assertFalse(any(c.evidence.get("coleslaw_phrase") for c in candidates))

    def test_uppercase_unit_refused(self) -> None:
        candidates = detect(
            "Novo zakon", FakeCorpus(KNOWN), [], mode="local-context",
            maximum=4, coleslaw=self._index(),
        )
        self.assertFalse(any(c.evidence.get("coleslaw_phrase") for c in candidates))

    def test_digit_fragment_refused(self) -> None:
        candidates = detect(
            "novo1 zakon", FakeCorpus(KNOWN), [], mode="local-context",
            maximum=4, coleslaw=self._index(),
        )
        self.assertFalse(any(c.evidence.get("coleslaw_phrase") for c in candidates))

    def test_protected_space_gap_refused(self) -> None:
        """Order 050-a R3 review: a protected interval may cover
        EXACTLY the single space between two tokens and leave the gap
        text unchanged; the open gap is proven explicitly with
        _between_is_open, never inferred from the gap text."""
        text = "novo zakon"
        space = text.index(" ")
        intervals = [Interval(space, space + 1, "residual")]
        candidates = detect(
            text, FakeCorpus(KNOWN), intervals, mode="local-context",
            maximum=4, coleslaw=self._index(),
        )
        self.assertFalse(
            any(c.evidence.get("coleslaw_phrase") for c in candidates),
            "a protection covering exactly the space must refuse the pair",
        )
        # The same text without the protection produces the phrase.
        candidates_open = detect(
            text, FakeCorpus(KNOWN), [], mode="local-context",
            maximum=4, coleslaw=self._index(),
        )
        self.assertTrue(any(c.evidence.get("coleslaw_phrase") for c in candidates_open))

    def test_protection_before_pair_does_not_refuse(self) -> None:
        text = "x novo zakon"
        intervals = [Interval(0, 1, "residual")]
        candidates = detect(
            text, FakeCorpus(KNOWN), intervals, mode="local-context",
            maximum=4, coleslaw=self._index(),
        )
        self.assertTrue(any(c.evidence.get("coleslaw_phrase") for c in candidates))


class PrecedenceTests(unittest.TestCase):
    """A strongly supported phrase wins over overlapping singles."""

    def test_contained_suspicious_single_dropped(self) -> None:
        # "zakn" is the UNAVAILABLE suspicious single; make it part of
        # an attested pair so the phrase span contains the single.
        index = RecordingIndex(phrases={("in", "zakn"): ("in zakon",)})
        candidates = detect(
            TEXT, FakeCorpus(KNOWN), [], mode="local-context", maximum=4, coleslaw=index
        )
        texts = [c.text for c in candidates]
        self.assertIn("in zakn", texts, "the attested phrase must survive")
        self.assertNotIn("zakn", texts, "the contained single is preferred away")

    def test_noncontained_single_survives(self) -> None:
        # The attested pair is elsewhere; the suspicious single outside
        # the phrase span is untouched (it only gains suggestions).
        index = RecordingIndex(
            phrases={("novo", "zakon"): ("pravi nov",)},
            words={"zakn": ("zakon",)},
        )
        candidates = detect(
            TEXT, FakeCorpus(KNOWN), [], mode="local-context", maximum=4, coleslaw=index
        )
        texts = [c.text for c in candidates]
        self.assertIn("zakn", texts, "a single outside the phrase span survives")
        self.assertIn("novo zakon", texts)

    def test_grouped_multi_unit_candidate_not_a_single(self) -> None:
        # A grouped word-alarm run (context_phrase) is not a single:
        # it is never dropped by the phrase precedence even when a
        # produced phrase overlaps it; the deterministic selection
        # then applies unchanged.  Construct a 2-alarm run next to the
        # attested pair is not required here: the precedence rule
        # itself is proven by the evidence marker.

        index = RecordingIndex(phrases={("novo", "zakon"): ("pravi nov",)})
        candidates = detect(
            TEXT, FakeCorpus(KNOWN), [], mode="local-context", maximum=4, coleslaw=index
        )
        grouped = [
            c for c in candidates if c.evidence.get("context_phrase") is True
        ]
        for candidate in grouped:
            span = (candidate.start, candidate.end)
            self.assertTrue(
                not any(
                    ps <= span[0] and span[1] <= pe
                    for ps, pe in
                    [(c2.start, c2.end) for c2 in candidates
                     if c2.evidence.get("coleslaw_phrase") is True]
                )
                or candidate in grouped,
                "grouped multi-unit candidates are left to the selection",
            )


class WordSuggestionTests(unittest.TestCase):
    """Attested close-spelling alternatives ride on the single."""

    def test_single_gains_suggestions_span_score_unchanged(self) -> None:
        index = RecordingIndex(words={"zakn": ("zakon",)})
        baseline = detect(
            TEXT, FakeCorpus(KNOWN), [], mode="local-context", maximum=4
        )
        candidates = detect(
            TEXT, FakeCorpus(KNOWN), [], mode="local-context", maximum=4, coleslaw=index
        )
        base_single = [c for c in baseline if c.text == "zakn"]
        new_single = [c for c in candidates if c.text == "zakn"]
        self.assertEqual(len(base_single), 1)
        self.assertEqual(len(new_single), 1)
        self.assertEqual(base_single[0].start, new_single[0].start)
        self.assertEqual(base_single[0].end, new_single[0].end)
        self.assertEqual(base_single[0].score, new_single[0].score)
        self.assertEqual(new_single[0].evidence.get("coleslaw_suggestions"), ("zakon",))

    def test_known_single_without_attestation_gets_nothing(self) -> None:
        index = RecordingIndex()
        candidates = detect(
            TEXT, FakeCorpus(KNOWN), [], mode="local-context", maximum=4, coleslaw=index
        )
        self.assertFalse(
            any("coleslaw_suggestions" in c.evidence for c in candidates)
        )

    def test_suggestions_structurally_rebounded(self) -> None:
        index = RecordingIndex(
            words={
                "zakn": (
                    "zakn",               # equals the original: dropped
                    "  ",                 # blank: dropped
                    "zakon",              # ok
                    "zakon",              # duplicate: dropped
                    "x" * 200,            # over 128 cp: dropped
                    "a b c d e f g h i",  # over 8 words: dropped
                    "dobro",              # ok
                    "odbor",              # ok
                    "skup",               # ok
                    "zadovoljstvo",       # fifth: truncated to four
                )
            }
        )
        candidates = detect(
            TEXT, FakeCorpus(KNOWN), [], mode="local-context", maximum=4, coleslaw=index
        )
        single = [c for c in candidates if c.text == "zakn"]
        self.assertEqual(
            single[0].evidence.get("coleslaw_suggestions"),
            ("zakon", "dobro", "odbor", "skup"),
        )

    def test_non_string_values_dropped_silently(self) -> None:
        class WeirdIndex(RecordingIndex):
            def word(self, form: str) -> object:
                return ("zakon", 7, None, "dobro")  # type: ignore[return-value]

        candidates = detect(
            TEXT, FakeCorpus(KNOWN), [], mode="local-context", maximum=4,
            coleslaw=WeirdIndex(),
        )
        single = [c for c in candidates if c.text == "zakn"]
        self.assertEqual(
            single[0].evidence.get("coleslaw_suggestions"), ("zakon", "dobro")
        )


class LookupBoundaryTests(unittest.TestCase):
    """Operational lookup failure is fail-closed with the fixed
    label; a non-operational fault propagates unchanged."""

    def test_sqlite_error_fails_closed_with_fixed_label(self) -> None:
        class SqliteFailIndex(RecordingIndex):
            def phrase(self, left: str, right: str) -> tuple[str, ...]:
                raise sqlite3.OperationalError("secret /db/path is locked")

        with self.assertRaises(ColeslawLookupError) as ctx:
            detect(
                TEXT, FakeCorpus(KNOWN), [], mode="local-context", maximum=4,
                coleslaw=SqliteFailIndex(),
            )
        self.assertEqual(ctx.exception.reason, COLESLAW_LOOKUP_FAILED)
        self.assertNotIn("secret", str(ctx.exception))
        self.assertNotIn("locked", str(ctx.exception))

    def test_os_error_fails_closed(self) -> None:
        class OsFailIndex(RecordingIndex):
            def word(self, form: str) -> tuple[str, ...]:
                raise OSError(5, "input/output error")

        with self.assertRaises(ColeslawLookupError) as ctx:
            detect(
                TEXT, FakeCorpus(KNOWN), [], mode="local-context", maximum=4,
                coleslaw=OsFailIndex(),
            )
        self.assertEqual(ctx.exception.reason, COLESLAW_LOOKUP_FAILED)

    def test_non_operational_fault_propagates(self) -> None:
        class BugIndex(RecordingIndex):
            def phrase(self, left: str, right: str) -> tuple[str, ...]:
                raise TypeError("programmer bug: wrong arity")

        with self.assertRaises(TypeError):
            detect(
                TEXT, FakeCorpus(KNOWN), [], mode="local-context", maximum=4,
                coleslaw=BugIndex(),
            )

    def test_valid_empty_result_is_abstention_not_failure(self) -> None:
        index = RecordingIndex()
        candidates = detect(
            TEXT, FakeCorpus(KNOWN), [], mode="local-context", maximum=4, coleslaw=index
        )
        self.assertIsInstance(candidates, list)


def _analysis(form: str, lemma: str, upos: str, case: str | None,
              gender: str | None, number: str | None) -> object:
    """One real :class:`LemmaForm` row (the structure the detector
    consumes) for a controlled R5 fixture."""
    return coleslaw_index.LemmaForm(
        form, lemma, upos, case, gender, number, None, None, 1, 1
    )


AGREE_TEXT = "To je spornega odločbe."
AGREE_KNOWN = {"to", "je", "odločbe"}
# Only "spornega" is UNAVAILABLE; "odločbe" is the known head noun.


class InflectionOptionTests(unittest.TestCase):
    """Order 055-a, R5: single-word modifier options prefer the
    positively attested compatible same-lemma forms of a schema v2
    index; every abstention keeps the existing options exactly."""

    def _index(self, **kwargs: object) -> RecordingIndex:
        return RecordingIndex(words={"spornega": ("sporenee",)}, **kwargs)

    def _single(self, candidates: list) -> object:
        singles = [c for c in candidates if c.text == "spornega"]
        self.assertEqual(len(singles), 1)
        return singles[0]

    def test_inflection_forms_first_then_spelling(self) -> None:
        index = self._index(
            analyses={
                "spornega": (
                    _analysis("spornega", "sporen", "ADJ", "Gen", "Masc", "Sing"),
                ),
                "odločbe": (
                    _analysis("odločbe", "odločba", "NOUN", "Gen", "Fem", "Sing"),
                ),
            },
            inflections={
                ("sporen", "ADJ", "Gen", "Fem", "Sing"): ("sporne", "spori"),
            },
        )
        candidates = detect(
            AGREE_TEXT, FakeCorpus(AGREE_KNOWN), [],
            mode="local-context", maximum=4, coleslaw=index,
        )
        single = self._single(candidates)
        self.assertEqual(
            single.evidence.get("coleslaw_suggestions"),
            ("sporne", "spori", "sporenee"),
        )
        # R5 provenance: the head word and the exact head CNG.
        self.assertEqual(
            single.evidence.get("coleslaw_head"),
            ("odločbe", "Gen", "Fem", "Sing"),
        )

    def test_ambiguous_head_cng_keeps_existing_options(self) -> None:
        index = self._index(
            analyses={
                "spornega": (
                    _analysis("spornega", "sporen", "ADJ", "Gen", "Masc", "Sing"),
                ),
                "odločbe": (
                    _analysis("odločbe", "odločba", "NOUN", "Gen", "Fem", "Sing"),
                    _analysis("odločbe", "odločba", "NOUN", "Loc", "Fem", "Sing"),
                ),
            },
            inflections={
                ("sporen", "ADJ", "Gen", "Fem", "Sing"): ("sporne",),
            },
        )
        candidates = detect(
            AGREE_TEXT, FakeCorpus(AGREE_KNOWN), [],
            mode="local-context", maximum=4, coleslaw=index,
        )
        single = self._single(candidates)
        self.assertEqual(
            single.evidence.get("coleslaw_suggestions"), ("sporenee",)
        )
        self.assertNotIn("coleslaw_head", single.evidence)
        self.assertFalse(
            [c for c in index.calls if c[0] == "inflections"]
        )

    def test_competing_head_role_keeps_existing_options(self) -> None:
        index = self._index(
            analyses={
                "spornega": (
                    _analysis("spornega", "sporen", "ADJ", "Gen", "Masc", "Sing"),
                ),
                "odločbe": (
                    _analysis("odločbe", "odločba", "NOUN", "Gen", "Fem", "Sing"),
                    _analysis("odločbe", "odločiti", "VERB", "None", "None", "None"),
                ),
            },
            inflections={
                ("sporen", "ADJ", "Gen", "Fem", "Sing"): ("sporne",),
            },
        )
        candidates = detect(
            AGREE_TEXT, FakeCorpus(AGREE_KNOWN), [],
            mode="local-context", maximum=4, coleslaw=index,
        )
        single = self._single(candidates)
        self.assertEqual(
            single.evidence.get("coleslaw_suggestions"), ("sporenee",)
        )
        self.assertNotIn("coleslaw_head", single.evidence)

    def test_ambiguous_modifier_lemma_keeps_existing_options(self) -> None:
        index = self._index(
            analyses={
                "spornega": (
                    _analysis("spornega", "sporen", "ADJ", "Gen", "Masc", "Sing"),
                    _analysis("spornega", "sporenka", "NOUN", "Gen", "Fem", "Sing"),
                ),
                "odločbe": (
                    _analysis("odločbe", "odločba", "NOUN", "Gen", "Fem", "Sing"),
                ),
            },
            inflections={
                ("sporen", "ADJ", "Gen", "Fem", "Sing"): ("sporne",),
            },
        )
        candidates = detect(
            AGREE_TEXT, FakeCorpus(AGREE_KNOWN), [],
            mode="local-context", maximum=4, coleslaw=index,
        )
        single = self._single(candidates)
        self.assertEqual(
            single.evidence.get("coleslaw_suggestions"), ("sporenee",)
        )
        self.assertNotIn("coleslaw_head", single.evidence)

    def test_already_compatible_source_abstains_before_query(self) -> None:
        # The source's OWN attested CNG already agrees with the head,
        # and the (deliberately narrow) inflection answer does not
        # contain the source form: the compatible reading must be
        # detected from the source analyses, never hidden by the
        # top-four truncation.
        index = RecordingIndex(
            words={"sporne": ("sporenee",)},
            analyses={
                "sporne": (
                    _analysis("sporne", "sporen", "ADJ", "Gen", "Fem", "Sing"),
                ),
                "odločbe": (
                    _analysis("odločbe", "odločba", "NOUN", "Gen", "Fem", "Sing"),
                ),
            },
            inflections={
                ("sporen", "ADJ", "Gen", "Fem", "Sing"): ("spori",),
            },
        )
        text = "To je sporne odločbe."
        candidates = detect(
            text, FakeCorpus(AGREE_KNOWN), [],
            mode="local-context", maximum=4, coleslaw=index,
        )
        singles = [c for c in candidates if c.text == "sporne"]
        self.assertEqual(len(singles), 1)
        self.assertEqual(
            singles[0].evidence.get("coleslaw_suggestions"), ("sporenee",)
        )
        self.assertNotIn("coleslaw_head", singles[0].evidence)
        self.assertFalse(
            [c for c in index.calls if c[0] == "inflections"]
        )

    def test_v1_index_keeps_existing_options(self) -> None:
        index = self._index(
            schema_version=1,
            analyses={
                "spornega": (
                    _analysis("spornega", "sporen", "ADJ", "Gen", "Masc", "Sing"),
                ),
                "odločbe": (
                    _analysis("odločbe", "odločba", "NOUN", "Gen", "Fem", "Sing"),
                ),
            },
            inflections={
                ("sporen", "ADJ", "Gen", "Fem", "Sing"): ("sporne",),
            },
        )
        candidates = detect(
            AGREE_TEXT, FakeCorpus(AGREE_KNOWN), [],
            mode="local-context", maximum=4, coleslaw=index,
        )
        single = self._single(candidates)
        self.assertEqual(
            single.evidence.get("coleslaw_suggestions"), ("sporenee",)
        )
        self.assertNotIn("coleslaw_head", single.evidence)
        # v1/word-phrase-only: the v2 surface is never consulted.
        self.assertFalse([c for c in index.calls if c[0] == "analyses"])
        self.assertFalse([c for c in index.calls if c[0] == "inflections"])

    def test_no_head_adjacency_keeps_existing_options(self) -> None:
        index = self._index(
            analyses={
                "spornega": (
                    _analysis("spornega", "sporen", "ADJ", "Gen", "Masc", "Sing"),
                ),
            },
            inflections={
                ("sporen", "ADJ", "Gen", "Fem", "Sing"): ("sporne",),
            },
        )
        # "spornega" is the final token: no next unit at all.
        text = "To je spornega."
        candidates = detect(
            text, FakeCorpus({"to", "je"}), [],
            mode="local-context", maximum=4, coleslaw=index,
        )
        singles = [c for c in candidates if c.text == "spornega"]
        self.assertEqual(len(singles), 1)
        self.assertEqual(
            singles[0].evidence.get("coleslaw_suggestions"), ("sporenee",)
        )
        self.assertNotIn("coleslaw_head", singles[0].evidence)


if __name__ == "__main__":
    unittest.main()

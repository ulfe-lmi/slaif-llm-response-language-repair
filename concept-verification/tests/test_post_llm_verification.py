"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE.

Order 046-a acceptance coverage for the configurable post-LLM linguistic
verification option (exact-bool ``post_llm_verification``).  The owner
direction 050-a sets the default to FALSE ("po defaultu MORA biti
izklopljeno") while an explicit true retains the identical strict
behavior in both stages - the exact-bool config stage and the runtime
corpus-verification stage - and all structural defaults stay enabled.

Native real boundaries under test: the real review-policy loader and its
shipped adjacent TOML, the actual ``proxy.main()`` constructor/pre-bind
wiring on an owned ephemeral port, the real ``runtime_acceptance.accept``
and ``composed_validation.validate_composed`` callables over real
read-only SQLite evidence, the real ``RepairEngine`` with the actual
detector, and - in the round-trip classes - the real proxy HTTP entry
point, real ResponsesReviewer and qualified Pandoc.  Only the reviewer
object (direct-engine classes) and the main/review HTTP endpoints are
synthetic; the corpus, its queries, acceptance, the engine/proxy paths
and the pinned Pandoc pipeline are never faked.  No live model, corpus
acquisition, network or quality claim (order 046-a, requirements 5-7).
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import tempfile
import unittest
from collections.abc import Callable, Mapping
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
from typing import cast
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import proxy  # noqa: E402
import repair_details as rd  # noqa: E402
import review_policy as rp  # noqa: E402
from batch_review import (  # noqa: E402
    BatchResult,
    BatchTarget,
    build_request_body,
)
from composed_validation import (  # noqa: E402
    ComposedMappingError,
    ComposedRecord,
    validate_composed,
)
from detector import Candidate  # noqa: E402
from protected import Interval  # noqa: E402
from qwen_client import Proposal, ResponsesReviewer  # noqa: E402
from repair import Acceptance  # noqa: E402
from runtime_acceptance import (  # noqa: E402
    ACCEPTED_LLM_PROPOSAL,
    accept,
)
from runtime_corpus import RuntimeCorpus  # noqa: E402
from tests.test_composed_validation import (  # noqa: E402
    _composed_db,
    _index_state,
    _SpecReviewer,
)
from tests.test_responses_contract import (  # noqa: E402
    _Harness,
    _json_completed,
    _MainUpstream,
    _review_payload,
)
from tests.test_review_batch import (  # noqa: E402
    _contract_body,
    _FakeUpstream,
    _prop,
    _real_spec,
    _tc_baseline,
)
from tests.test_runtime_acceptance import (  # noqa: E402
    _answer_text,
    _QueryCountCorpus,
    _sse_completed_text,
)

from corpus import Evidence  # noqa: E402

# Detection-only evidence: the original word is rare enough for the real
# detector to select it, but the replacement word has NO unigram row and
# the replacement context has NO bigram row - so the strict corpus-based
# approval (true) must reject the proposal while the false mode (all
# structural guards passed) accepts it.
DETECT_ONLY_UNIGRAMS = {"to": 100, "je": 100, "wone": 2}
DETECT_ONLY_BIGRAMS = {"to wone": 10, "wone je": 10, "wone wone": 10}

# The paired strict-support rows (prove the explicit-true path is the
# identical strict behavior, not a loosened one).
STRICT_UNIGRAMS = {"to": 100, "je": 100, "wone": 2, "one": 50}
STRICT_BIGRAMS = {"to one": 20, "to wone": 10, "one je": 20}


class _PhaseSpyCorpus(RuntimeCorpus):
    """Call-through adapter whose every actual query appends one phase
    event to a shared list (disclosed observation; every query still
    executes)."""

    def __init__(self, path: str | Path, events: list[str]) -> None:
        super().__init__(path)
        self.events = events
        self.calls: list[tuple[object, ...]] = []

    def unigram(self, word: str) -> Evidence:
        self.calls.append(("unigram", word))
        self.events.append(f"corpus:unigram:{word}")
        return super().unigram(word)

    def ngram(self, phrase: str, length: int) -> Evidence:
        self.calls.append(("ngram", phrase, length))
        self.events.append(f"corpus:ngram:{phrase}:{length}")
        return super().ngram(phrase, length)


class _MarkingSpecReviewer(_SpecReviewer):
    """_SpecReviewer that marks the review phase into the shared event
    list so post-review corpus queries can be counted exactly."""

    def __init__(
        self,
        replacements: Mapping[str, str],
        events: list[str],
    ) -> None:
        super().__init__(replacements)
        self.events = events

    def review_batch(
        self, sentence: str, targets: tuple[BatchTarget, ...]
    ) -> BatchResult:
        self.events.append("review")
        return super().review_batch(sentence, targets)


def _false_policy() -> rp.ReviewPolicy:
    return replace(rp.DEFAULT_POLICY, post_llm_verification=False)


class PolicyFieldTests(unittest.TestCase):
    """R1: the exact-bool field, shipped file, defaults, closed keys,
    immutability and restart semantics."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _write(self, body: str, name: str = "policy.toml") -> Path:
        path = self.tmp / name
        path.write_text(body, encoding="utf-8")
        return path

    def test_shipped_file_carries_explicit_false(self) -> None:
        self.assertTrue(rp.SHIPPED_CONFIG_PATH.is_file())
        policy = rp.load_review_policy(rp.SHIPPED_CONFIG_PATH)
        # Owner direction 050-a: the switch is shipped explicitly
        # disabled (reversible operator default).
        self.assertIs(policy.post_llm_verification, False)
        # The shipped file carries exactly the ten fields and the other
        # structural defaults are all unchanged.
        self.assertEqual(policy, rp.DEFAULT_POLICY)

    def test_default_policy_false(self) -> None:
        self.assertIs(rp.DEFAULT_POLICY.post_llm_verification, False)
        self.assertIs(rp.DEFAULT_POST_LLM_VERIFICATION, False)

    def test_omitted_field_is_false(self) -> None:
        policy = rp.load_review_policy(self._write("[review]\n"))
        self.assertIs(policy.post_llm_verification, False)

    def test_explicit_false_honored(self) -> None:
        policy = rp.load_review_policy(
            self._write("[review]\npost_llm_verification = false\n")
        )
        self.assertIs(policy.post_llm_verification, False)
        # The other nine fields keep their documented defaults.
        self.assertEqual(policy, _false_policy())

    def test_explicit_true_honored(self) -> None:
        # Config stage of "explicit true retains strict behavior in
        # both stages": the exact-bool true is honored over the new
        # false default.
        policy = rp.load_review_policy(
            self._write("[review]\npost_llm_verification = true\n")
        )
        self.assertIs(policy.post_llm_verification, True)

    def test_exact_bool_validation_rejects_nonbools(self) -> None:
        for body, tag in (
            ("[review]\npost_llm_verification = 1\n", "int one"),
            ("[review]\npost_llm_verification = 0\n", "int zero"),
            ('[review]\npost_llm_verification = "true"\n', "string true"),
            ('[review]\npost_llm_verification = "false"\n', "string false"),
            ("[review]\npost_llm_verification = 1.0\n", "float"),
            ("[review]\npost_llm_verification = []\n", "array"),
            ("[review]\npost_llm_verification = 1.5e3\n", "exp float"),
        ):
            with self.assertRaises(rp.ReviewPolicyError, msg=tag) as ctx:
                rp.load_review_policy(self._write(body))
            self.assertEqual(ctx.exception.label, "wrong type")
        # A null value (not expressible in TOML) is rejected by the
        # document API with the same exact-bool rule.
        with self.assertRaises(rp.ReviewPolicyError):
            rp.parse_review_policy_document(
                {"review": {"post_llm_verification": None}}
            )

    def test_unknown_key_still_rejected(self) -> None:
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.load_review_policy(
                self._write(
                    "[review]\npost_llm_verification = false\n"
                    "unknown_key = 1\n"
                )
            )
        self.assertEqual(ctx.exception.label, "unknown key")

    def test_positional_nine_field_construction_stays_compatible(self) -> None:
        policy = rp.ReviewPolicy(
            1024, 20, 240, 16384, 1536, 32768, 32768, 15.0, "low"
        )
        self.assertIs(policy.post_llm_verification, False)

    def test_immutable_per_instance_and_restart_reloads(self) -> None:
        true_file = self._write(
            "[review]\npost_llm_verification = true\n", "true.toml"
        )
        false_file = self._write(
            "[review]\npost_llm_verification = false\n", "false.toml"
        )
        first = rp.load_review_policy(true_file)
        second = rp.load_review_policy(false_file)
        self.assertIs(first.post_llm_verification, True)
        self.assertIs(second.post_llm_verification, False)
        # A loaded policy is frozen: the value cannot drift in-process;
        # a new value requires a new load (restart).
        with self.assertRaises(FrozenInstanceError):
            first.post_llm_verification = False  # type: ignore[misc]
        # Reloading the same file after a "restart" keeps honoring it,
        # and each load is a distinct immutable instance.
        self.assertIsNot(first, second)
        self.assertIs(
            rp.load_review_policy(false_file).post_llm_verification, False
        )
        self.assertIs(first.post_llm_verification, True)


class WireIsolationTests(unittest.TestCase):
    """R1: the flag is a local acceptance-stage policy, never a
    reviewer wire field."""

    def test_flag_never_reaches_reviewer_wire(self) -> None:
        true_body = json.loads(
            build_request_body("m", "prompt", rp.DEFAULT_POLICY)
        )
        false_body = json.loads(build_request_body("m", "prompt", _false_policy()))
        self.assertNotIn("post_llm_verification", true_body)
        self.assertNotIn("post_llm_verification", false_body)
        # Identical wire content for both modes: the flag changes
        # nothing about the request the reviewer sees.
        self.assertEqual(true_body, false_body)


class PreBindStartupTests(unittest.TestCase):
    """R1/R5: actual proxy.main() pre-bind boundary - a wrong-typed
    switch refuses startup with a fixed content-free reason and no
    listener/model/corpus work; a valid false switch reaches the SAME
    engine and reviewer instances."""

    def setUp(self) -> None:
        configured = os.environ.get("CONCEPT_PANDOC", "").strip()
        if not configured:
            raise unittest.SkipTest("qualified CONCEPT_PANDOC not configured")
        self.pandoc = configured
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.index = self.tmp / "idx.sqlite"
        connection = sqlite3.connect(self.index)
        connection.executescript(
            """
            CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE unigram (word TEXT PRIMARY KEY, count INTEGER NOT NULL);
            CREATE TABLE bigram (phrase TEXT PRIMARY KEY, count INTEGER NOT NULL);
            CREATE TABLE trigram (phrase TEXT PRIMARY KEY, count INTEGER NOT NULL);
            CREATE TABLE middle (left_word TEXT, right_word TEXT, middle_word TEXT, count INTEGER,
                PRIMARY KEY(left_word,right_word,middle_word));
            """
        )
        connection.commit()
        connection.close()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _env(self, config: str | None) -> dict[str, str]:
        env = {
            "CONCEPT_INDEX": str(self.index),
            "CONCEPT_PANDOC": self.pandoc,
        }
        if config is not None:
            env[rp.REVIEW_CONFIG_ENV] = config
        return env

    @staticmethod
    def _prebind_guard(records: list[object], name: str) -> Callable[..., object]:
        def guard(*args: object, **kwargs: object) -> None:
            records.append((args, kwargs))
            raise AssertionError(
                f"{name} constructed before the pre-bind review-policy boundary"
            )

        return guard

    def test_nonbool_switch_refuses_startup_before_bind(self) -> None:
        bad = self.tmp / "bad.toml"
        bad.write_text("[review]\npost_llm_verification = 1\n", encoding="utf-8")
        reviewer_calls: list[object] = []
        engine_calls: list[object] = []
        server_calls: list[object] = []
        with (
            mock.patch.dict(os.environ, self._env(str(bad)), clear=True),
            mock.patch.object(
                proxy,
                "ResponsesReviewer",
                self._prebind_guard(reviewer_calls, "ResponsesReviewer"),
            ),
            mock.patch.object(
                proxy,
                "RepairEngine",
                self._prebind_guard(engine_calls, "RepairEngine"),
            ),
            mock.patch.object(
                proxy,
                "ConceptProxy",
                self._prebind_guard(server_calls, "ConceptProxy"),
            ),
            self.assertRaises(SystemExit) as ctx,
        ):
            proxy.main()
        message = str(ctx.exception)
        self.assertIn("review config: wrong type", message)
        self.assertIn("post_llm_verification", message)
        self.assertEqual(reviewer_calls, [])
        self.assertEqual(engine_calls, [])
        self.assertEqual(server_calls, [])

    def test_false_switch_reaches_same_engine_and_reviewer(self) -> None:
        config = self.tmp / "false.toml"
        config.write_text(
            "[review]\npost_llm_verification = false\n", encoding="utf-8"
        )
        created: list[proxy.ConceptProxy] = []

        class Port0Proxy(proxy.ConceptProxy):
            def __init__(
                self,
                address: tuple[str, int],
                upstream: str,
                engine: proxy.RepairEngine,
                timeout: float = 30.0,
                trace_dir: Path | None = None,
                usage_observer: (
                    Callable[[dict[str, object]], None] | None
                ) = None,
                *,
                header_timeout: float = proxy.MAIN_HEADER_TIMEOUT_SECONDS,  # type: ignore[attr-defined]
                client_timeout: float = proxy.CLIENT_REQUEST_TIMEOUT_SECONDS,  # type: ignore[attr-defined]
                delivery_timeout: float = proxy.CLIENT_DELIVERY_TIMEOUT_SECONDS,  # type: ignore[attr-defined]
                setup_timeout: float = proxy.MAIN_SETUP_TIMEOUT_SECONDS,  # type: ignore[attr-defined]
                passthrough_mode: bool = False,
            ) -> None:
                super().__init__(
                    ("127.0.0.1", 0),
                    upstream,
                    engine,
                    timeout=timeout,
                    trace_dir=trace_dir,
                    usage_observer=usage_observer,
                    header_timeout=header_timeout,
                    client_timeout=client_timeout,
                    delivery_timeout=delivery_timeout,
                    setup_timeout=setup_timeout,
                    passthrough_mode=passthrough_mode,
                )
                created.append(self)

            def serve_forever(self, poll_interval: float = 0.5) -> None:
                return

        with (
            mock.patch.dict(os.environ, self._env(str(config)), clear=True),
            mock.patch.object(proxy, "ConceptProxy", Port0Proxy),
        ):
            self.assertEqual(proxy.main(), 0)

        self.assertEqual(len(created), 1)
        server = created[0]
        engine = server.engine
        reviewer = engine.reviewer
        # The real constructed instances: the explicit false reached the
        # engine policy and the SAME immutable instance reached the
        # reviewer (order 040-a interface checkpoint), with the other
        # fields at their shipped defaults (targets_per_call is 1 per
        # owner steering 2026-11-30).
        self.assertIs(engine.policy.post_llm_verification, False)
        # reviewer is typed as the minimal Reviewer protocol; the
        # constructed concrete ResponsesReviewer carries the shared
        # policy object.
        self.assertIs(
            cast(ResponsesReviewer, reviewer).policy, engine.policy
        )
        self.assertEqual(engine.policy.targets_per_call, 1)
        self.assertEqual(engine.policy.timeout_seconds, 15.0)


class PairedAcceptTests(unittest.TestCase):
    """R2/R5/R6: identical input and local proposal - strict true
    rejects missing/censored corpus support; false runs ALL structural
    guards then accepts with the fixed honest label and ZERO corpus
    queries in the acceptance phase."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _db(
        self,
        unigrams: Mapping[str, int],
        bigrams: Mapping[str, int],
        name: str = "accept.sqlite",
    ) -> Path:
        return _composed_db(self.root, unigrams, bigrams, name)

    def _decide(
        self,
        db: Path,
        text: str,
        start: int,
        end: int,
        replacement: str,
        *,
        post_llm_verification: bool,
        intervals: tuple[Interval, ...] = (),
        left: str | None = None,
        right: str | None = None,
        left_bounds: tuple[int, int] | None = None,
        right_bounds: tuple[int, int] | None = None,
        keep: bool = False,
        wider: bool = False,
        candidate_text: str | None = None,
    ) -> tuple[Acceptance, _QueryCountCorpus]:
        corpus = _QueryCountCorpus(db)
        self.addCleanup(corpus.close)
        verdict = accept(
            text,
            Candidate(start, end, candidate_text or text[start:end], 0.5, {}),
            Proposal(keep, replacement, wider),
            corpus,
            list(intervals),
            left=left,
            right=right,
            left_bounds=left_bounds,
            right_bounds=right_bounds,
            post_llm_verification=post_llm_verification,
        )
        return verdict, corpus

    def test_missing_replacement_unigram_strict_rejects_false_accepts(
        self,
    ) -> None:
        db = self._db(DETECT_ONLY_UNIGRAMS, DETECT_ONLY_BIGRAMS)
        text = "to wone je"
        # Strict (explicit true): the replacement word has no EXACT
        # positive unigram row - declined before any context route.
        strict, strict_corpus = self._decide(
            db, text, 3, 7, "one",
            post_llm_verification=True,
            left="to", right="je",
            left_bounds=(0, 2), right_bounds=(8, 10),
        )
        self.assertEqual(
            strict, Acceptance(False, "replacement-unigram-uncertain", None)
        )
        self.assertIn("one", strict_corpus.unigram_calls)
        # False: every structural guard passes and the proposal is
        # accepted with the fixed honest label - and the corpus was
        # never queried at all (zero unigram, zero ngram).
        false_verdict, false_corpus = self._decide(
            db, text, 3, 7, "one",
            post_llm_verification=False,
            left="to", right="je",
            left_bounds=(0, 2), right_bounds=(8, 10),
        )
        self.assertEqual(
            false_verdict, Acceptance(True, ACCEPTED_LLM_PROPOSAL, "one")
        )
        self.assertEqual(false_corpus.unigram_calls, [])
        self.assertEqual(false_corpus.ngram_calls, [])

    def test_censored_replacement_context_strict_rejects_false_accepts(
        self,
    ) -> None:
        # The replacement unigram is known positive, but BOTH external
        # replacement context bigrams have no rows (censored/missing):
        # the strict route finds no supporting pair and rejects; false
        # accepts the same structurally safe proposal.
        db = self._db(
            {"to": 100, "je": 100, "wone": 2, "one": 50},
            {"to wone": 10, "wone je": 10},
            name="censored.sqlite",
        )
        text = "to wone je"
        strict, _ = self._decide(
            db, text, 3, 7, "one",
            post_llm_verification=True,
            left="to", right="je",
            left_bounds=(0, 2), right_bounds=(8, 10),
        )
        self.assertFalse(strict.accepted)
        self.assertEqual(strict.reason, "local-evidence-not-stronger")
        false_verdict, false_corpus = self._decide(
            db, text, 3, 7, "one",
            post_llm_verification=False,
            left="to", right="je",
            left_bounds=(0, 2), right_bounds=(8, 10),
        )
        self.assertEqual(
            false_verdict, Acceptance(True, ACCEPTED_LLM_PROPOSAL, "one")
        )
        self.assertEqual(false_corpus.unigram_calls, [])
        self.assertEqual(false_corpus.ngram_calls, [])

    def test_strict_support_still_accepts_with_evidence_label(self) -> None:
        # Explicit-true behavior is the identical strict path:
        # supported context still accepts, under the independent-evidence
        # label.
        db = self._db(STRICT_UNIGRAMS, STRICT_BIGRAMS, name="strict.sqlite")
        verdict, corpus = self._decide(
            db, "to wone je", 3, 7, "one",
            post_llm_verification=True,
            left="to", right="je",
            left_bounds=(0, 2), right_bounds=(8, 10),
        )
        self.assertEqual(
            verdict, Acceptance(True, "accepted-independent-evidence", "one")
        )
        self.assertIn("one", corpus.unigram_calls)

    def test_multiword_replacement_no_corpus_rows_false_accepts(self) -> None:
        # Two-word replacement with no replacement corpus rows at all:
        # strict rejects (no positive replacement unigram); false
        # accepts - the lexical-unit shape rules are machine-content
        # safety and still apply (all units are lexical).
        db = self._db(
            {"to": 100, "je": 100, "alpha": 50, "beta": 50},
            {"to alpha": 10, "alpha beta": 10, "beta je": 10},
            name="multiword.sqlite",
        )
        text = "to alpha beta je"
        strict, _ = self._decide(
            db, text, 3, 13, "omega gamma",
            post_llm_verification=True,
            left="to", right="je",
            left_bounds=(0, 2), right_bounds=(14, 16),
        )
        self.assertFalse(strict.accepted)
        false_verdict, false_corpus = self._decide(
            db, text, 3, 13, "omega gamma",
            post_llm_verification=False,
            left="to", right="je",
            left_bounds=(0, 2), right_bounds=(14, 16),
        )
        self.assertEqual(
            false_verdict,
            Acceptance(True, ACCEPTED_LLM_PROPOSAL, "omega gamma"),
        )
        self.assertEqual(false_corpus.unigram_calls, [])
        self.assertEqual(false_corpus.ngram_calls, [])

    def test_structural_guards_still_mandatory_with_false(self) -> None:
        db = self._db(
            DETECT_ONLY_UNIGRAMS, DETECT_ONLY_BIGRAMS, name="guards.sqlite"
        )
        text = "to wone je"
        base = dict(
            left="to",
            right="je",
            left_bounds=(0, 2),
            right_bounds=(8, 10),
        )
        cases: list[tuple[dict[str, object], str]] = [
            (dict(keep=True), "reviewer-kept"),
            (dict(wider=True), "wider-or-identity"),
            (dict(replacement="wone"), "wider-or-identity"),
            (dict(replacement="one<2>"), "markup"),
            (dict(replacement="one\ntwo"), "control-or-newline"),
            (dict(replacement="one\u0000"), "control-or-newline"),
            (dict(replacement="123"), "replacement-not-lexical"),
            (dict(replacement="a b c d e"), "replacement-size"),
            (dict(start=4, end=7), "stale-candidate-bounds"),
            (
                dict(
                    # A protected code character inside the multiword
                    # span: the span tiles whole tokens, then the
                    # protection check rejects it.
                    text="to alpha beta je",
                    start=3,
                    end=13,
                    replacement="kat",
                    intervals=(Interval(8, 9, "code"),),
                    left="to",
                    left_bounds=(0, 2),
                    right=None,
                    right_bounds=None,
                ),
                "protected",
            ),
            (
                dict(replacement="o\u0308ne"),
                "grapheme-sensitive-replacement",
            ),
        ]
        for overrides, reason in cases:
            merged: dict[str, object] = dict(
                text=text, start=3, end=7, replacement="one",
                intervals=(), **base
            )
            merged.update(overrides)
            with self.subTest(reason=reason):
                verdict, corpus = self._decide(
                    db,
                    cast(str, merged["text"]),
                    cast(int, merged["start"]),
                    cast(int, merged["end"]),
                    cast(str, merged["replacement"]),
                    post_llm_verification=False,
                    intervals=cast(tuple[Interval, ...], merged.get("intervals", ())),
                    left=cast(str | None, merged["left"]),
                    right=cast(str | None, merged["right"]),
                    left_bounds=cast(tuple[int, int] | None, merged["left_bounds"]),
                    right_bounds=cast(tuple[int, int] | None, merged["right_bounds"]),
                    keep=cast(bool, merged.get("keep", False)),
                    wider=cast(bool, merged.get("wider", False)),
                )
                self.assertFalse(verdict.accepted)
                self.assertEqual(verdict.reason, reason)
                # Structural rejections happen before any corpus query
                # in both modes.
                self.assertEqual(corpus.unigram_calls, [])
                self.assertEqual(corpus.ngram_calls, [])


class ComposedFlagTests(unittest.TestCase):
    """R3: the same immutable switch propagates to the composed stage
    and its revalidation calls; false skips only the corpus linguistic
    vetoes, retaining ALL mapping/rebasing/stale-neighbor/barrier/
    protection/whole-token proof (validate_composed is never skipped)."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_adjacent_multi_edit_false_survives_true_rejects(self) -> None:
        db = _composed_db(
            self.root, DETECT_ONLY_UNIGRAMS, DETECT_ONLY_BIGRAMS,
            name="composed.sqlite",
        )
        text = "to wone wone je"
        records = [
            ComposedRecord(
                decision_index=0,
                start=3, end=7, text="wone", replacement="one",
                left="to", right="wone",
                left_bounds=(0, 2), right_bounds=(8, 12),
            ),
            ComposedRecord(
                decision_index=1,
                start=8, end=12, text="wone", replacement="one",
                left="wone", right="je",
                left_bounds=(3, 7), right_bounds=(13, 15),
            ),
        ]
        corpus = RuntimeCorpus(db)
        self.addCleanup(corpus.close)
        # Strict: the interacting conflict group's local support needs
        # the replacement corpus rows that do not exist - the whole
        # group is rejected (existing composed conflict semantics).
        self.assertEqual(
            validate_composed(
                text, records, corpus, (), post_llm_verification=True
            ),
            frozenset(),
        )
        # False: both edits are structurally valid on the validation
        # view (exact rebased slices, whole-token proof, re-derived
        # neighbors, no protection) - both survive WITHOUT any corpus
        # linguistic veto.
        self.assertEqual(
            validate_composed(
                text, records, RuntimeCorpus(db), (),
                post_llm_verification=False,
            ),
            frozenset({0, 1}),
        )

    def test_false_mode_unprovable_mapping_still_aborts_whole_pass(self) -> None:
        # The mapping proof is retained in false mode: once the other
        # edit is composed, this record's rebased slice no longer
        # equals the exact original slice - ComposedMappingError
        # propagates (the whole optional pass must abstain), never a
        # silent accept.
        db = _composed_db(
            self.root, DETECT_ONLY_UNIGRAMS, DETECT_ONLY_BIGRAMS,
            name="mapping.sqlite",
        )
        text = "to wone wone je"
        records = [
            ComposedRecord(
                decision_index=index,
                start=3, end=7, text="wone", replacement="one",
                left="to", right="wone",
                left_bounds=(0, 2), right_bounds=(8, 12),
            )
            for index in (0, 1)
        ]
        with self.assertRaises(ComposedMappingError):
            validate_composed(
                text, records, RuntimeCorpus(db), (),
                post_llm_verification=False,
            )

    def test_false_mode_partial_word_span_still_rejected(self) -> None:
        # A record whose span is a partial word (not tiling whole
        # tokens) is still structurally rejected on the composed path
        # in false mode - validate_composed is not skipped and no
        # corpus row could (or does) rescue it.
        db = _composed_db(
            self.root, DETECT_ONLY_UNIGRAMS, DETECT_ONLY_BIGRAMS,
            name="stale.sqlite",
        )
        text = "to woney je"
        records = [
            ComposedRecord(
                decision_index=0,
                start=3, end=7, text="wone", replacement="one",
                left="to", right="je",
                left_bounds=(0, 2), right_bounds=(9, 11),
            ),
        ]
        self.assertEqual(
            validate_composed(
                text, records, RuntimeCorpus(db), (),
                post_llm_verification=False,
            ),
            frozenset(),
        )


class EnginePairedTests(unittest.TestCase):
    """R5: real detector + real engine + real read-only corpus +
    qualified Pandoc; the phase spy proves the detector still uses the
    corpus while false mode performs ZERO corpus queries after the
    review phase."""

    def setUp(self) -> None:
        configured = os.environ.get("CONCEPT_PANDOC", "").strip()
        if not configured:
            raise unittest.SkipTest("qualified CONCEPT_PANDOC not configured")
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _run(
        self,
        unigrams: Mapping[str, int],
        bigrams: Mapping[str, int],
        text: str,
        replacements: Mapping[str, str],
        *,
        post_llm_verification: bool | None,
        db_name: str,
        targets_per_call: int | None = None,
    ) -> tuple[str, list[dict[str, object]], list[str]]:
        # post_llm_verification=None runs the UNMODIFIED DEFAULT_POLICY
        # (owner direction 050-a: the default is the false mode itself).
        db = _composed_db(self.root, unigrams, bigrams, name=db_name)
        before = _index_state(self.root, db)
        events: list[str] = []
        captured: list[_PhaseSpyCorpus] = []

        def tracked(path: str | Path) -> _PhaseSpyCorpus:
            corpus = _PhaseSpyCorpus(path, events)
            captured.append(corpus)
            return corpus

        policy = (
            rp.DEFAULT_POLICY
            if post_llm_verification is None
            else replace(
                rp.DEFAULT_POLICY,
                post_llm_verification=post_llm_verification,
            )
        )
        if targets_per_call is not None:
            policy = replace(policy, targets_per_call=targets_per_call)
        engine = proxy.RepairEngine(
            db,
            _MarkingSpecReviewer(dict(replacements), events),
            pandoc=_real_spec(),
            policy=policy,
        )
        with mock.patch.object(proxy, "RuntimeCorpus", tracked):
            engine.begin_request()
            repaired = engine.repair(text)
        details = engine.take_details()
        self.assertEqual(before, _index_state(self.root, db))
        self.assertEqual(len(captured), 1)
        return repaired, details, events

    def _phase_split(self, events: list[str]) -> tuple[list[str], list[str]]:
        self.assertEqual(events.count("review"), 1)
        index = events.index("review")
        return events[:index], events[index + 1 :]

    def test_false_engine_accepts_without_post_review_corpus_queries(
        self,
    ) -> None:
        repaired, details, events = self._run(
            DETECT_ONLY_UNIGRAMS,
            DETECT_ONLY_BIGRAMS,
            "to wone je",
            {"wone": "one"},
            post_llm_verification=False,
            db_name="engine-false.sqlite",
        )
        self.assertEqual(repaired, "to one je")
        [detail] = details
        self.assertEqual(detail["replacements"], ["one"])
        acceptance = detail["acceptance"]
        if not isinstance(acceptance, list) or len(acceptance) != 1:
            self.fail("expected one acceptance record")
        item = acceptance[0]
        if not isinstance(item, dict):
            self.fail("acceptance record is not a mapping")
        self.assertEqual(
            item,
            {
                "accepted": True,
                "reason": ACCEPTED_LLM_PROPOSAL,
                "replacement": "one",
            },
        )
        pre_review, post_review = self._phase_split(events)
        # The detector still used the corpus...
        self.assertGreaterEqual(len(pre_review), 1)
        self.assertTrue(all(e.startswith("corpus:") for e in pre_review))
        # ...and there was NO corpus query after the review phase.
        self.assertEqual(post_review, [])
        # The replacement word was never a corpus query in either phase.
        for event in events:
            self.assertNotIn(":one", event)

    def test_default_policy_engine_accepts_without_post_review_corpus_queries(
        self,
    ) -> None:
        # Runtime stage of the new default: the UNMODIFIED DEFAULT_POLICY
        # (false by owner direction 050-a) accepts the structurally safe
        # proposal with ZERO post-review corpus queries - the default IS
        # the false mode, not a third behavior.
        self.assertIs(rp.DEFAULT_POLICY.post_llm_verification, False)
        repaired, details, events = self._run(
            DETECT_ONLY_UNIGRAMS,
            DETECT_ONLY_BIGRAMS,
            "to wone je",
            {"wone": "one"},
            post_llm_verification=None,
            db_name="engine-default.sqlite",
        )
        self.assertEqual(repaired, "to one je")
        [detail] = details
        self.assertEqual(detail["replacements"], ["one"])
        acceptance = detail["acceptance"]
        if not isinstance(acceptance, list) or len(acceptance) != 1:
            self.fail("expected one acceptance record")
        item = acceptance[0]
        if not isinstance(item, dict):
            self.fail("acceptance record is not a mapping")
        self.assertEqual(
            item,
            {
                "accepted": True,
                "reason": ACCEPTED_LLM_PROPOSAL,
                "replacement": "one",
            },
        )
        _pre_review, post_review = self._phase_split(events)
        self.assertEqual(post_review, [])

    def test_true_engine_still_strict_with_same_corpus(self) -> None:
        repaired, details, events = self._run(
            DETECT_ONLY_UNIGRAMS,
            DETECT_ONLY_BIGRAMS,
            "to wone je",
            {"wone": "one"},
            post_llm_verification=True,
            db_name="engine-true.sqlite",
        )
        self.assertEqual(repaired, "to wone je")
        [detail] = details
        self.assertEqual(detail["replacements"], [])
        acceptance = detail["acceptance"]
        if not isinstance(acceptance, list) or len(acceptance) != 1:
            self.fail("expected one acceptance record")
        item = acceptance[0]
        if not isinstance(item, dict):
            self.fail("acceptance record is not a mapping")
        self.assertEqual(
            item,
            {
                "accepted": False,
                "reason": "replacement-unigram-uncertain",
                "replacement": None,
            },
        )
        pre_review, post_review = self._phase_split(events)
        # The strict explicit-true mode still performs post-review
        # corpus queries (the same paired corpus).
        self.assertGreaterEqual(len(pre_review), 1)
        self.assertGreaterEqual(len(post_review), 1)
        self.assertIn("corpus:unigram:one", post_review)

    def test_false_engine_multi_edit_composed_propagation(self) -> None:
        # Keep BOTH edits in one review call: the shipped default is one
        # target per call (owner steering 2026-11-30), while this test
        # pins composed false-mode propagation over a multi-target batch.
        repaired, details, events = self._run(
            DETECT_ONLY_UNIGRAMS,
            DETECT_ONLY_BIGRAMS,
            "to wone wone je",
            {"wone": "one"},
            post_llm_verification=False,
            db_name="engine-multi.sqlite",
            targets_per_call=2,
        )
        self.assertEqual(repaired, "to one one je")
        [detail] = details
        self.assertEqual(detail["replacements"], ["one", "one"])
        acceptance = detail["acceptance"]
        if not isinstance(acceptance, list) or len(acceptance) != 2:
            self.fail("expected two acceptance records")
        for item in acceptance:
            if not isinstance(item, dict):
                self.fail("acceptance record is not a mapping")
            self.assertEqual(
                item,
                {
                    "accepted": True,
                    "reason": ACCEPTED_LLM_PROPOSAL,
                    "replacement": "one",
                },
            )
        _pre_review, post_review = self._phase_split(events)
        self.assertEqual(post_review, [])


class HttpPairedTests(unittest.TestCase):
    """R5: real proxy HTTP entry point -> real engine -> real
    ResponsesReviewer over owned loopback-0 -> real read-only corpus
    and qualified Pandoc; only the main/review HTTP endpoints are
    synthetic.  Paired strict (explicit true) vs false (the 050-a
    default) with exact original/delivered/edit coordinates and
    metadata preservation."""

    def setUp(self) -> None:
        configured = os.environ.get("CONCEPT_PANDOC", "").strip()
        if not configured:
            raise unittest.SkipTest("qualified CONCEPT_PANDOC not configured")
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _db(
        self,
        unigrams: Mapping[str, int],
        bigrams: Mapping[str, int],
        name: str = "http.sqlite",
    ) -> Path:
        return _composed_db(self.root, unigrams, bigrams, name)

    def _harness(
        self,
        db: Path,
        *,
        post_llm_verification: bool | None = True,
        targets_per_call: int | None = None,
    ) -> _Harness:
        # post_llm_verification=None runs the UNMODIFIED DEFAULT_POLICY
        # (owner direction 050-a: the default is the false mode itself).
        policy = (
            rp.DEFAULT_POLICY
            if post_llm_verification is None
            else replace(
                rp.DEFAULT_POLICY,
                post_llm_verification=post_llm_verification,
            )
        )
        if targets_per_call is not None:
            policy = replace(policy, targets_per_call=targets_per_call)
        harness = _Harness(policy=policy)
        self.addCleanup(harness.close)
        harness.engine.index = db
        return harness

    def test_json_false_accepts_edit_with_exact_metadata(self) -> None:
        db = self._db(DETECT_ONLY_UNIGRAMS, DETECT_ONLY_BIGRAMS)
        harness = self._harness(db, post_llm_verification=False)
        answer = "to wone je"
        _MainUpstream.source = _json_completed(answer)
        _FakeUpstream.payload = _review_payload([_prop("t0", False, "one")])
        status, payload = harness.post(_contract_body(False, input_text=answer))
        self.assertEqual(status, 200)
        body = json.loads(payload)
        self.assertEqual(_answer_text(payload), "to one je")
        # The automatic complete metadata carries the exact original
        # and delivered coordinates of the actually applied edit.
        self.assertEqual(
            body["llm_language_repair"],
            rd.build_complete("to wone je", ((3, 7, "one"),), "to one je", 0, 0),
        )
        # Non-answer metadata preservation: the recognized Responses
        # envelope fields survive untouched.
        self.assertEqual(body["id"], "r")
        self.assertEqual(body["object"], "response")
        self.assertEqual(body["status"], "completed")
        self.assertEqual(len(_FakeUpstream.recorded), 1)

    def test_sse_false_accepts_edit_with_exact_metadata(self) -> None:
        db = self._db(
            DETECT_ONLY_UNIGRAMS, DETECT_ONLY_BIGRAMS, name="sse.sqlite"
        )
        harness = self._harness(db, post_llm_verification=False)
        answer = "to wone je"
        _MainUpstream.content_type = "text/event-stream"
        self.addCleanup(
            setattr, _MainUpstream, "content_type", "application/json"
        )
        _MainUpstream.source = _tc_baseline(answer)
        _FakeUpstream.payload = _review_payload([_prop("t0", False, "one")])
        status, payload = harness.post(_contract_body(True, input_text=answer))
        self.assertEqual(status, 200)
        self.assertEqual(_sse_completed_text(payload), "to one je")
        events = [
            json.loads(line[6:])
            for line in payload.decode("utf-8").split("\n\n")
            for line in line.splitlines()
            if line.startswith("data: ")
        ]
        self.assertEqual(events[-1]["type"], "response.completed")
        response = events[-1]["response"]
        self.assertEqual(
            response["llm_language_repair"],
            rd.build_complete("to wone je", ((3, 7, "one"),), "to one je", 0, 0),
        )
        self.assertEqual(len(_FakeUpstream.recorded), 1)

    def test_json_default_policy_accepts_edit_with_exact_metadata(self) -> None:
        # Runtime stage of the new default: the UNMODIFIED DEFAULT_POLICY
        # (false by owner direction 050-a) accepts the structurally safe
        # proposal end to end, with the exact applied-edit metadata.
        self.assertIs(rp.DEFAULT_POLICY.post_llm_verification, False)
        db = self._db(
            DETECT_ONLY_UNIGRAMS, DETECT_ONLY_BIGRAMS, name="default-http.sqlite"
        )
        harness = self._harness(db, post_llm_verification=None)
        answer = "to wone je"
        _MainUpstream.source = _json_completed(answer)
        _FakeUpstream.payload = _review_payload([_prop("t0", False, "one")])
        status, payload = harness.post(_contract_body(False, input_text=answer))
        self.assertEqual(status, 200)
        self.assertEqual(_answer_text(payload), "to one je")
        body = json.loads(payload)
        self.assertEqual(
            body["llm_language_repair"],
            rd.build_complete("to wone je", ((3, 7, "one"),), "to one je", 0, 0),
        )
        self.assertEqual(len(_FakeUpstream.recorded), 1)

    def test_json_explicit_true_still_strict_same_corpus(self) -> None:
        # Runtime stage of "explicit true retains strict behavior in
        # both stages": over the same paired corpus the explicit-true
        # policy rejects the unsupported proposal end to end.
        db = self._db(
            DETECT_ONLY_UNIGRAMS, DETECT_ONLY_BIGRAMS, name="strict-http.sqlite"
        )
        harness = self._harness(db, post_llm_verification=True)
        answer = "to wone je"
        _MainUpstream.source = _json_completed(answer)
        _FakeUpstream.payload = _review_payload([_prop("t0", False, "one")])
        status, payload = harness.post(_contract_body(False, input_text=answer))
        self.assertEqual(status, 200)
        # The strict explicit-true policy rejects the unsupported
        # proposal: the completed original is delivered with zero edits.
        self.assertEqual(_answer_text(payload), "to wone je")
        body = json.loads(payload)
        self.assertEqual(
            body["llm_language_repair"],
            rd.build_complete(answer, (), answer, 0, 0),
        )
        self.assertEqual(len(_FakeUpstream.recorded), 1)

    def test_json_false_multi_edit_composed_propagation(self) -> None:
        db = self._db(
            DETECT_ONLY_UNIGRAMS, DETECT_ONLY_BIGRAMS, name="multi-http.sqlite"
        )
        # One review call carrying BOTH targets (the shipped default is
        # one target per call, owner steering 2026-11-30).
        harness = self._harness(
            db, post_llm_verification=False, targets_per_call=2
        )
        answer = "to wone wone je"
        _MainUpstream.source = _json_completed(answer)
        _FakeUpstream.payload = _review_payload(
            [_prop("t0", False, "one"), _prop("t1", False, "one")]
        )
        status, payload = harness.post(_contract_body(False, input_text=answer))
        self.assertEqual(status, 200)
        self.assertEqual(_answer_text(payload), "to one one je")
        body = json.loads(payload)
        self.assertEqual(
            body["llm_language_repair"],
            rd.build_complete(
                "to wone wone je",
                ((3, 7, "one"), (8, 12, "one")),
                "to one one je",
                0,
                0,
            ),
        )
        self.assertEqual(len(_FakeUpstream.recorded), 1)

    def test_false_mode_formatting_outside_span_untouched(self) -> None:
        # Protected markdown outside the accepted span survives
        # byte-exact in the delivered text under false mode.
        db = self._db(
            # "desk" is a corpus-KNOWN word (not a detection candidate);
            # only "wone" is selected by the real detector.
            {"to": 100, "je": 100, "wone": 2, "desk": 100},
            {"to wone": 10, "wone je": 10},
            name="format.sqlite",
        )
        harness = self._harness(db, post_llm_verification=False)
        answer = "to wone je **desk**"
        _MainUpstream.source = _json_completed(answer)
        _FakeUpstream.payload = _review_payload([_prop("t0", False, "je")])
        status, payload = harness.post(_contract_body(False, input_text=answer))
        self.assertEqual(status, 200)
        self.assertEqual(_answer_text(payload), "to je je **desk**")
        self.assertEqual(len(_FakeUpstream.recorded), 1)


if __name__ == "__main__":
    unittest.main()

"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE.

Order 051-a, R2/R5: focused foreign-route tests.  The demonstrated
spelling gate plus Hunspell/Apertium foreign-word route is exercised
with FAKE operator tools (executable argv-driven stand-ins in a
temporary directory: one hunspell analyze fake reading the dictionary
named by ``-d`` and one per Apertium stage, the automorf stage emitting
the single translation) over a bounded test-double index - no live
tools, no network, synthetic words only.  The startup selection
validation (enabled requires gams + coleslaw + existing resources;
disabled stays inert) is covered directly.
"""

from __future__ import annotations

import stat
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import coleslaw_index  # noqa: E402
import foreign_detection  # noqa: E402
from detector import tokenize  # noqa: E402
from foreign_detection import (  # noqa: E402
    FOREIGN_TOOL_FAILED,
    ForeignRoute,
    ForeignToolError,
    foreign_candidates,
    foreign_word_options,
    rederive_foreign,
)
from protection_policy import DEFAULT_PROTECTION_POLICY  # noqa: E402
from review_policy import (  # noqa: E402
    FOREIGN_TOOL_TIMEOUT_SECONDS,
    ColeslawPolicy,
    ForeignPolicy,
    GamsPolicy,
    ReviewPolicyError,
    validate_foreign_selection,
)

_HUNSPELL_FAKE = """#!/bin/sh
dic=""
prev=""
for a in "$@"; do
  if [ "$prev" = "-d" ]; then dic="$a"; fi
  prev="$a"
done
word=$(cat)
if [ -n "$dic" ] && [ -f "$dic" ] && grep -qxF "$word" "$dic"; then
  printf '%s/\\n' "$word"
  exit 0
fi
exit 1
"""

_STAGE_FAKE = """#!/bin/sh
for a in "$@"; do
  case "$a" in
    *automorf.bin*)
      word=$(cat)
      case "$word" in
        prijevod)
          printf 'prevod/\\n'
          exit 0
          ;;
        *)
          exit 1
          ;;
      esac
      ;;
  esac
done
cat
"""

_BREAKING_HUNSPELL = """#!/bin/sh
exit 2
"""


class _ForeignStubIndex:
    """Bounded test double: the v2 lookups the route uses plus the
    legacy close-spelling ``word`` lookup."""

    def __init__(
        self,
        analyses: dict | None = None,
        inflections: dict | None = None,
        close: dict | None = None,
    ) -> None:
        self._analyses = {
            k.casefold(): tuple(
                coleslaw_index.LemmaForm(
                    form=r.form,
                    lemma=r.lemma,
                    upos=r.upos,
                    case=r.case,
                    gender=r.gender,
                    number=r.number,
                    verbform=r.verbform,
                    degree=r.degree,
                    occurrences=r.occurrences,
                    documents=r.documents,
                )
                for r in v
            )
            for k, v in (analyses or {}).items()
        }
        self._inflections = dict(inflections or {})
        self._close = {k.casefold(): tuple(v) for k, v in (close or {}).items()}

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
        return 0

    def word(self, form: str):
        return self._close.get(form.casefold(), ())


def _write_exec(path: Path, script: str) -> None:
    path.write_text(script, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)


class _ForeignHarness:
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.bin = root / "bin"
        self.data = root / "data" / "apertium-hbs-slv"
        self.bin.mkdir()
        self.data.mkdir(parents=True)
        _write_exec(self.bin / "hunspell", _HUNSPELL_FAKE)
        for name in (
            "lt-proc",
            "cg-proc",
            "apertium-pretransfer",
            "lrx-proc",
            "apertium-transfer",
            "apertium-interchunk",
            "apertium-postchunk",
        ):
            _write_exec(self.bin / name, _STAGE_FAKE)
        self.hr_dic = root / "hr.dic"
        self.sl_dic = root / "sl.dic"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def policy(self, *, breaking_hunspell: bool = False) -> ForeignPolicy:
        hunspell = self.bin / "hunspell"
        if breaking_hunspell:
            hunspell = self.bin / "hunspell-broken"
            _write_exec(hunspell, _BREAKING_HUNSPELL)
        return ForeignPolicy(
            enabled=True,
            hunspell_path=str(hunspell),
            hr_dic_path=str(self.hr_dic),
            sl_dic_path=str(self.sl_dic),
            apertium_bin_dir=str(self.bin),
            apertium_data_dir=str(self.bin.parent / "data"),
        )

    def route(self, index) -> ForeignRoute:
        return ForeignRoute(index=index, policy=self.policy())

    def candidates(self, text: str, index, **policy_kwargs):
        route = self.route(index)
        if policy_kwargs:
            route = ForeignRoute(index=index, policy=self.policy(**policy_kwargs))
        tokens = tokenize(text, [])
        return foreign_candidates(
            text, tokens, [], route, DEFAULT_PROTECTION_POLICY
        )


def _row(form, lemma, upos, occ=10, docs=2):
    return coleslaw_index.LemmaForm(
        form=form,
        lemma=lemma,
        upos=upos,
        case=None,
        gender=None,
        number=None,
        verbform=None,
        degree=None,
        occurrences=occ,
        documents=docs,
    )


class ForeignRouteTests(_ForeignHarness, unittest.TestCase):
    def test_foreign_word_translation_option(self) -> None:
        self.hr_dic.write_text("prijevod\n", encoding="utf-8")
        self.sl_dic.write_text("", encoding="utf-8")
        index = _ForeignStubIndex()  # everything unknown, no close forms
        found = self.candidates("To je prijevod besed.", index)
        self.assertEqual(len(found), 1)
        cand = found[0]
        self.assertEqual((cand.start, cand.end, cand.text), (6, 14, "prijevod"))
        self.assertEqual(cand.evidence["foreign_route"], True)
        self.assertEqual(cand.evidence["coleslaw_suggestions"], ("prevod",))

    def test_slovenian_known_word_abstains(self) -> None:
        self.hr_dic.write_text("prevod\n", encoding="utf-8")
        self.sl_dic.write_text("prevod\n", encoding="utf-8")
        index = _ForeignStubIndex(
            analyses={"prevod": [_row("prevod", "prevod", "NOUN")]}
        )
        self.assertEqual(self.candidates("To je prevod besed.", index), [])

    def test_croatian_unknown_word_abstains(self) -> None:
        self.hr_dic.write_text("", encoding="utf-8")
        self.sl_dic.write_text("", encoding="utf-8")
        index = _ForeignStubIndex(
            analyses={"besed": [_row("besed", "beseda", "NOUN")]}
        )
        self.assertEqual(self.candidates("To je besed tu.", index), [])

    def test_spelling_gate_for_unknown_form(self) -> None:
        self.hr_dic.write_text("", encoding="utf-8")
        self.sl_dic.write_text("", encoding="utf-8")
        index = _ForeignStubIndex(close={"zpisano": ("zapisano",)})
        found = self.candidates("To je zpisano besed.", index)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].text, "zpisano")
        self.assertEqual(found[0].evidence["coleslaw_suggestions"], ("zapisano",))

    def test_titlecase_option_adaptation(self) -> None:
        self.hr_dic.write_text("prijevod\n", encoding="utf-8")
        self.sl_dic.write_text("", encoding="utf-8")
        index = _ForeignStubIndex()
        found = self.candidates("Prijevod je tu.", index)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].text, "Prijevod")
        self.assertEqual(found[0].evidence["coleslaw_suggestions"], ("Prevod",))

    def test_tool_failure_is_fail_closed(self) -> None:
        self.hr_dic.write_text("prijevod\n", encoding="utf-8")
        self.sl_dic.write_text("", encoding="utf-8")
        index = _ForeignStubIndex()
        with self.assertRaises(ForeignToolError) as ctx:
            self.candidates("To je prijevod besed.", index, breaking_hunspell=True)
        self.assertEqual(ctx.exception.reason, FOREIGN_TOOL_FAILED)


class ForeignRecheckTests(unittest.TestCase):
    def setUp(self) -> None:
        super().setUp()
        self.harness = _ForeignHarness()
        self.harness.setUp()
        self.hr_dic = self.harness.hr_dic
        self.sl_dic = self.harness.sl_dic
        self.hr_dic.write_text("", encoding="utf-8")
        self.sl_dic.write_text("", encoding="utf-8")

    def tearDown(self) -> None:
        self.harness.tearDown()

    def test_rederive_lemma_relaxation_options(self) -> None:
        # The composed view still carries the ORIGINAL word at the
        # rebased span (the record's own edit is not composed into the
        # view): the spelling-gate option plus the demonstrated lemma
        # relaxation of that option (the other twice-attested form of
        # the same unambiguous lemma/POS) are the re-derived options.
        index = _ForeignStubIndex(
            analyses={
                "zapisano": [_row("zapisano", "zapisati", "VERB", occ=30, docs=3)],
                "zapisala": [_row("zapisala", "zapisati", "VERB", occ=12, docs=2)],
            },
            inflections={
                ("zapisati", "VERB"): (
                    ("zapisano", (None, None, None, "Fin", None), 30),
                    ("zapisala", (None, None, None, "Fin", None), 12),
                ),
            },
            close={"zpisano": ("zapisano",)},
        )
        route = self.harness.route(index)
        view = "To je zpisano tu."
        start, end = view.index("zpisano"), view.index("zpisano") + len("zpisano")
        found = rederive_foreign(view, start, end, route, [])
        self.assertEqual(found, ("zapisano", "zapisala"))
        self.assertIn("zapisano", found)

    def test_rederive_abstains_without_options(self) -> None:
        index = _ForeignStubIndex(
            analyses={"besed": [_row("besed", "beseda", "NOUN")]}
        )
        route = self.harness.route(index)
        view = "To je besed tu."
        start, end = view.index("besed"), view.index("besed") + len("besed")
        self.assertEqual(rederive_foreign(view, start, end, route, []), ())

    def test_rederive_missing_span_abstains(self) -> None:
        index = _ForeignStubIndex()
        route = self.harness.route(index)
        self.assertEqual(rederive_foreign("To je tu.", 6, 8, route, []), ())


class ForeignScanBudgetTests(unittest.TestCase):
    """Order 051-a, R5: the cumulative per-pass tool budget.
    Deterministic: a scripted monotonic clock and a recording
    subprocess stand-in - no live child, no sleep.  Covers (a) the
    ONE shared deadline started before the token loop and passed to
    every DISTINCT word unchanged (a per-word reset cannot pass),
    (b) exhaustion across a word boundary raising the auxiliary tool
    failure WITHOUT spawning the next child, and (c) the per-child
    limit for a standalone caller (no deadline)."""

    class _Clock:
        def __init__(self) -> None:
            self.now = 1000.0

        def monotonic(self) -> float:
            return self.now

        def advance(self, seconds: float) -> None:
            self.now += seconds

    def setUp(self) -> None:
        self.harness = _ForeignHarness()
        self.harness.setUp()
        self.hr_dic = self.harness.hr_dic
        self.sl_dic = self.harness.sl_dic
        self.hr_dic.write_text("prijevod\n", encoding="utf-8")
        self.sl_dic.write_text("", encoding="utf-8")
        self.route = self.harness.route(_ForeignStubIndex())

    def tearDown(self) -> None:
        self.harness.tearDown()

    def _run_pass(
        self,
        text: str,
        consumptions: list[float],
        stdouts: list[bytes],
        timeouts: list[float],
    ) -> list:
        """One foreign_candidates pass over ``text`` with faked
        children: each spawned child consumes the next scripted
        seconds on the fake clock and returns the next scripted
        stdout."""
        clock = ForeignScanBudgetTests._Clock()
        consumptions = list(consumptions)
        stdouts = list(stdouts)

        def fake_run(args: object, **kwargs: Any) -> SimpleNamespace:
            timeouts.append(float(kwargs["timeout"]))
            clock.advance(consumptions.pop(0))
            return SimpleNamespace(returncode=0, stdout=stdouts.pop(0))

        with mock.patch.object(foreign_detection, "time", clock), \
                mock.patch.object(foreign_detection.subprocess, "run", fake_run):
            return foreign_candidates(
                text, tokenize(text, []), [], self.route, DEFAULT_PROTECTION_POLICY
            )

    def test_scan_deadline_shared_across_distinct_words(self) -> None:
        # Two DISTINCT words, 12 children each (2 hunspell + 10
        # apertium stages).  The first word consumes 4.0s up front
        # and 0.5s per remaining child (9.5s total); the second
        # word's children must see the SAME deadline - its first
        # child gets the 0.5s REMAINING, never a fresh 10.0s.
        timeouts: list[float] = []
        found = self._run_pass(
            "prijevod prijevoda",
            [4.0] + [0.5] * 11 + [0.0] * 12,
            [b"prijevod/\n", b""] + [b"prevod/\n"] * 10
            + [b"prijevoda/\n", b""] + [b"prevoda/\n"] * 10,
            timeouts,
        )
        self.assertEqual(
            [(c.text, c.evidence["coleslaw_suggestions"]) for c in found],
            [("prijevod", ("prevod",)), ("prijevoda", ("prevoda",))],
        )
        self.assertEqual(
            timeouts,
            [10.0, 6.0, 5.5, 5.0, 4.5, 4.0, 3.5, 3.0, 2.5, 2.0, 1.5, 1.0]
            + [0.5] * 12,
        )

    def test_scan_exhaustion_across_word_boundary(self) -> None:
        # The first word consumes 7.0s in its FIRST child; its
        # remaining 11 children and the second word's first child all
        # see the same shared deadline (3.0s left).  The second
        # word's first child then consumes the last 3.0s, so its
        # SECOND child must raise the auxiliary tool failure BEFORE
        # any spawn - a per-word deadline reset would never fail
        # here.
        timeouts: list[float] = []
        with self.assertRaises(ForeignToolError) as ctx:
            self._run_pass(
                "prijevod prijevoda",
                [7.0] + [0.0] * 11 + [3.0, 0.0],
                [b"prijevod/\n", b""] + [b"prevod/\n"] * 10
                + [b"prijevoda/\n", b""],
                timeouts,
            )
        self.assertEqual(ctx.exception.reason, FOREIGN_TOOL_FAILED)
        # 12 children for the first word, ONE for the second, then
        # the exhausted shared budget fails closed.
        self.assertEqual(timeouts, [10.0] + [3.0] * 12)

    def test_standalone_scan_keeps_per_child_limit(self) -> None:
        # A standalone caller (no shared deadline - the composed-view
        # recheck shape) keeps the full per-child limit for EVERY
        # child: 12 children consuming 9.5s in total all see the full
        # per-child timeout.
        clock = ForeignScanBudgetTests._Clock()
        clock.advance(100.0)
        consumptions = [4.0] + [0.5] * 11
        stdouts = [b"prijevod/\n", b""] + [b"prevod/\n"] * 10
        timeouts: list[float] = []

        def fake_run(args: object, **kwargs: Any) -> SimpleNamespace:
            timeouts.append(float(kwargs["timeout"]))
            clock.advance(consumptions.pop(0))
            return SimpleNamespace(returncode=0, stdout=stdouts.pop(0))

        with mock.patch.object(foreign_detection, "time", clock), \
                mock.patch.object(foreign_detection.subprocess, "run", fake_run):
            result = foreign_word_options(self.route, "prijevod")
        self.assertEqual(result, ("prevod",))
        self.assertEqual(timeouts, [FOREIGN_TOOL_TIMEOUT_SECONDS] * 12)


class ForeignSelectionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.hunspell = root / "hunspell"
        self.dic = root / "dic"
        self.aff = root / "aff"
        self.hunspell.write_text("x\n", encoding="utf-8")
        self.dic.write_text("x\n", encoding="utf-8")
        self.aff.write_text("x\n", encoding="utf-8")
        self.ap_bin = root / "apbin"
        self.ap_data = root / "apdata" / "apertium-hbs-slv"
        self.ap_bin.mkdir()
        self.ap_data.mkdir(parents=True)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _enabled_policy(self, **over) -> ForeignPolicy:
        base = dict(
            enabled=True,
            hunspell_path=str(self.hunspell),
            hr_aff_path=str(self.aff),
            hr_dic_path=str(self.dic),
            sl_aff_path=str(self.aff),
            sl_dic_path=str(self.dic),
            apertium_bin_dir=str(self.ap_bin),
            apertium_data_dir=str(self.ap_data.parent),
        )
        base.update(over)
        return ForeignPolicy(**base)

    def test_enabled_requires_gams_and_coleslaw(self) -> None:
        with self.assertRaises(ReviewPolicyError):
            validate_foreign_selection(
                self._enabled_policy(),
                GamsPolicy(enabled=False),
                ColeslawPolicy(enabled=True),
            )
        with self.assertRaises(ReviewPolicyError):
            validate_foreign_selection(
                self._enabled_policy(),
                GamsPolicy(enabled=True),
                ColeslawPolicy(enabled=False),
            )
        # Both enabled with existing resources passes.
        validate_foreign_selection(
            self._enabled_policy(),
            GamsPolicy(enabled=True),
            ColeslawPolicy(enabled=True),
        )

    def test_enabled_missing_resource_fails(self) -> None:
        with self.assertRaises(ReviewPolicyError):
            validate_foreign_selection(
                self._enabled_policy(hunspell_path=str(self.hunspell.parent / "none")),
                GamsPolicy(enabled=True),
                ColeslawPolicy(enabled=True),
            )

    def test_disabled_paths_stay_inert(self) -> None:
        validate_foreign_selection(
            ForeignPolicy(),
            GamsPolicy(enabled=False),
            ColeslawPolicy(enabled=False),
        )


if __name__ == "__main__":
    unittest.main()

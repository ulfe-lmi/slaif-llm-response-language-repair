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

import os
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

# Real Hunspell 1.7.x stand-in, argv-driven: the -d argument is the
# bare COLOCATED STEM selector (never an extension-carrying path);
# the dictionary data is <selector>.dic.  Analyze mode (-a): the
# version banner, then the acceptance marker '*' for a known word
# or the negative verdict '# <word> 0' for an unknown one; exit 0
# either way.  List mode (-l, order 054-a, R2): echoes exactly the
# input lines NOT in the dictionary (one per line, input order) and
# exits 0; a missing dictionary file is the real tool's
# exit-1-with-empty-stdout.  Each launch is logged as
# '<mode>|<stem>' to $HUNSPELL_LOG (when set) for subprocess counts.
_HUNSPELL_FAKE = """#!/bin/sh
dic=""
mode="-a"
prev=""
for a in "$@"; do
  if [ "$prev" = "-d" ]; then dic="$a"; fi
  case "$a" in
    -l) mode="-l" ;;
  esac
  prev="$a"
done
if [ -n "${HUNSPELL_LOG:-}" ]; then
  printf '%s|%s\\n' "$mode" "${dic##*/}" >> "$HUNSPELL_LOG"
fi
if [ "$mode" = "-l" ]; then
  if [ -z "$dic" ] || [ ! -f "$dic.dic" ]; then
    exit 1
  fi
  while IFS= read -r line; do
    grep -qxF "$line" "$dic.dic" || printf '%s\\n' "$line"
  done
  exit 0
fi
word=$(cat)
printf '@(#) International Ispell Version 3.2.06 (but really Hunspell 1.7.2)\\n'
if [ -n "$dic" ] && [ -f "$dic.dic" ] && grep -qxF "$word" "$dic.dic"; then
  printf '*\\n'
else
  printf '# %s 0\\n' "$word"
fi
exit 0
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
        prijevod-nik)
          printf 'prevodnik/\\n'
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

# Bulk list-mode failure fakes (order 054-a, R2/R3): each stands in
# for a corrupted, partial or over-bound tool result.
_LIST_JUNK = """#!/bin/sh
cat >/dev/null
printf 'BROKEN LINE\\n'
exit 0
"""
_LIST_CUT = """#!/bin/sh
cat >/dev/null
printf 'ab\\ncd'
exit 0
"""
_LIST_BIG = """#!/bin/sh
cat >/dev/null
i=0
while [ $i -lt 70000 ]; do printf 'x'; i=$((i + 1)); done
exit 0
"""
_LIST_MISSING_DIC = """#!/bin/sh
cat >/dev/null
exit 1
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
        self.log = root / "hunspell.log"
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
        # Colocated affix files under the SAME stems (order 051-b,
        # R1): the real Hunspell selector is the bare common stem, so
        # the fake pair must be hr.aff/hr.dic and sl.aff/sl.dic.
        self.hr_aff = root / "hr.aff"
        self.sl_aff = root / "sl.aff"
        self.hr_aff.write_text("SET UTF-8\n", encoding="utf-8")
        self.sl_aff.write_text("SET UTF-8\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def policy(
        self, *, breaking_hunspell: bool = False, hunspell: Path | None = None
    ) -> ForeignPolicy:
        if hunspell is None:
            hunspell = self.bin / "hunspell"
        if breaking_hunspell:
            hunspell = self.bin / "hunspell-broken"
            _write_exec(hunspell, _BREAKING_HUNSPELL)
        return ForeignPolicy(
            enabled=True,
            hunspell_path=str(hunspell),
            hr_aff_path=str(self.hr_aff),
            hr_dic_path=str(self.hr_dic),
            sl_aff_path=str(self.sl_aff),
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
        with mock.patch.dict(os.environ, {"HUNSPELL_LOG": str(self.log)}):
            return foreign_candidates(
                text, tokens, [], route, DEFAULT_PROTECTION_POLICY
            )

    def log_lines(self) -> list[str]:
        if not self.log.exists():
            return []
        return self.log.read_text(encoding="utf-8").splitlines()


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

    def test_mixed_case_occurrences_adapt_per_surface(self) -> None:
        # Per-occurrence case adaptation (order 054-a, R2 review):
        # the raw options are looked up ONCE per word key (the two
        # mixed-case surfaces share one key), and the title case is
        # re-applied from EACH occurrence's own surface - the later
        # titlecase occurrence must not inherit the first one's
        # lowercase options.
        self.hr_dic.write_text("prijevod\n", encoding="utf-8")
        self.sl_dic.write_text("", encoding="utf-8")
        index = _ForeignStubIndex()
        found = self.candidates("prijevod Prijevod.", index)
        self.assertEqual(
            [(c.text, c.evidence["coleslaw_suggestions"]) for c in found],
            [("prijevod", ("prevod",)), ("Prijevod", ("Prevod",))],
        )
        modes = [line.split("|")[0] for line in self.log_lines()]
        self.assertEqual(modes.count("-l"), 2)
        self.assertEqual(modes.count("-a"), 0)

    def test_unsafe_joiner_keeps_single_token_check(self) -> None:
        # A legal token unsafe for the line-based bulk protocol
        # (hyphenated) keeps the existing single-token analyze check
        # with the same shared deadline; the alphabetic units of the
        # same pass still go through the bulk list verdicts.
        self.hr_dic.write_text("prijevod-nik\n", encoding="utf-8")
        self.sl_dic.write_text("", encoding="utf-8")
        index = _ForeignStubIndex()
        found = self.candidates("To je prijevod-nik tu.", index)
        # The joined input uses the single-token fallback; the
        # translation output is the unjoined alphabetic form (the
        # pipeline only accepts alphabetic one-word forms).
        self.assertEqual(
            [(c.text, c.evidence["coleslaw_suggestions"]) for c in found],
            [("prijevod-nik", ("prevodnik",))],
        )
        modes = [line.split("|")[0] for line in self.log_lines()]
        # to/je/tu are unknown to the HR dictionary, but the SL list
        # call still runs over EVERY unique eligible alphabetic word
        # (order 055-a, R4: two list calls, one per dictionary); the
        # joiner word keeps its two analyze calls (HR known, SL
        # unknown) plus the Apertium pipeline.
        self.assertEqual(modes.count("-l"), 2)
        self.assertEqual(modes.count("-a"), 2)

    def test_batch_verdict_parity_with_legacy_per_word(self) -> None:
        # Bulk-versus-legacy parity (order 054-a, R3, fake tools):
        # the batched pass delivers EXACTLY the candidates the
        # per-word legacy behavior derives (translation, case
        # adaptation, spelling gate), with the dictionary verdicts
        # carried by TWO list calls and ZERO per-word analyze calls.
        self.hr_dic.write_text("prijevod\n", encoding="utf-8")
        self.sl_dic.write_text("", encoding="utf-8")
        index = _ForeignStubIndex(close={"zpisano": ("zapisano",)})
        found = self.candidates("Prijevod prijevod zpisano besed.", index)
        self.assertEqual(
            [(c.text, c.evidence["coleslaw_suggestions"]) for c in found],
            [
                ("Prijevod", ("Prevod",)),
                ("prijevod", ("prevod",)),
                ("zpisano", ("zapisano",)),
            ],
        )
        modes = [line.split("|")[0] for line in self.log_lines()]
        self.assertEqual(modes.count("-l"), 2)
        self.assertEqual(modes.count("-a"), 0)


class ForeignBulkProtocolTests(_ForeignHarness, unittest.TestCase):
    """Order 054-a, R2/R3: the strict bulk list-mode protocol - a
    corrupted, partial or over-bound tool result is the existing
    content-free fail-closed tool failure, and the missing-dictionary
    exit-1-with-empty-stdout of the real Hunspell is a tool failure,
    never an all-known verdict."""

    def _fail_closed(self, script: str, name: str) -> None:
        hunspell = self.bin / name
        _write_exec(hunspell, script)
        self.hr_dic.write_text("dom\n", encoding="utf-8")
        self.sl_dic.write_text("", encoding="utf-8")
        route = ForeignRoute(
            index=_ForeignStubIndex(), policy=self.policy(hunspell=hunspell)
        )
        with self.assertRaises(ForeignToolError) as ctx:
            foreign_candidates("dom", tokenize("dom", []), [], route)
        self.assertEqual(ctx.exception.reason, FOREIGN_TOOL_FAILED)

    def test_unexpected_line_is_fail_closed(self) -> None:
        self._fail_closed(_LIST_JUNK, "hunspell-junk")

    def test_missing_final_terminator_is_fail_closed(self) -> None:
        self._fail_closed(_LIST_CUT, "hunspell-cut")

    def test_over_bound_output_is_fail_closed(self) -> None:
        self._fail_closed(_LIST_BIG, "hunspell-big")

    def test_missing_dictionary_is_fail_closed(self) -> None:
        self._fail_closed(_LIST_MISSING_DIC, "hunspell-nodict")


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
    every CHILD unchanged (a per-child reset cannot pass), (b)
    exhaustion across a word boundary raising the auxiliary tool
    failure WITHOUT spawning the next child, and (c) the per-child
    limit for a standalone caller (no deadline).

    Order 054-a, R2: the dictionary verdicts are the two bulk list
    children (mocked at the bounded batch runner); the Apertium
    stages keep the recording subprocess stand-in."""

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
        list_outputs: list[bytes],
        stage_outputs: list[bytes],
        timeouts: list[float],
        spawns: list[str],
    ) -> list:
        """One foreign_candidates pass over ``text`` with faked
        children: each spawned child consumes the next scripted
        seconds on the fake clock and returns the next scripted
        stdout.  The bulk list children are recorded at the bounded
        batch runner (their timeout is the remaining shared budget
        computed by the real _child_timeout); the Apertium stages are
        recorded at subprocess.run."""
        clock = ForeignScanBudgetTests._Clock()
        consumptions = list(consumptions)
        list_outputs = list(list_outputs)
        stage_outputs = list(stage_outputs)

        def fake_list(argv: object, payload: str, deadline: float | None) -> str:
            timeouts.append(foreign_detection._child_timeout(deadline))
            clock.advance(consumptions.pop(0))
            spawns.append("list")
            return list_outputs.pop(0).decode("utf-8")

        def fake_run(args: object, **kwargs: Any) -> SimpleNamespace:
            timeouts.append(float(kwargs["timeout"]))
            clock.advance(consumptions.pop(0))
            spawns.append("stage")
            return SimpleNamespace(returncode=0, stdout=stage_outputs.pop(0))

        with mock.patch.object(foreign_detection, "time", clock), \
                mock.patch.object(
                    foreign_detection, "_run_bounded_batch", fake_list
                ), \
                mock.patch.object(foreign_detection.subprocess, "run", fake_run):
            return foreign_candidates(
                text, tokenize(text, []), [], self.route, DEFAULT_PROTECTION_POLICY
            )

    def test_scan_deadline_shared_across_distinct_words(self) -> None:
        # Two DISTINCT words: the two bulk list children plus the ten
        # Apertium stages of EACH word share ONE deadline (the first
        # list child consumes 2.0s up front, then 0.25s per child).
        # The second word's children must see the CONTINUING
        # remainder of the same deadline, never a fresh 10.0s.
        timeouts: list[float] = []
        spawns: list[str] = []
        found = self._run_pass(
            "prijevod prijevoda",
            [2.0] + [0.25] * 21,
            [b"", b"prijevod\nprijevoda\n"],
            [b"prevod/\n"] * 10 + [b"prevoda/\n"] * 10,
            timeouts,
            spawns,
        )
        self.assertEqual(
            [(c.text, c.evidence["coleslaw_suggestions"]) for c in found],
            [("prijevod", ("prevod",)), ("prijevoda", ("prevoda",))],
        )
        self.assertEqual(spawns, ["list", "list"] + ["stage"] * 20)
        self.assertEqual(
            timeouts,
            [10.0, 8.0, 7.75, 7.5, 7.25, 7.0, 6.75, 6.5, 6.25, 6.0, 5.75, 5.5,
             5.25, 5.0, 4.75, 4.5, 4.25, 4.0, 3.75, 3.5, 3.25, 3.0],
        )

    def test_scan_exhaustion_across_word_boundary(self) -> None:
        # The first list child consumes 7.0s; the second sees the
        # SAME shared deadline (3.0s left) and consumes it all, so
        # the FIRST Apertium stage of the first word must raise the
        # auxiliary tool failure BEFORE any spawn - a per-child
        # deadline reset would never fail here.
        timeouts: list[float] = []
        spawns: list[str] = []
        with self.assertRaises(ForeignToolError) as ctx:
            self._run_pass(
                "prijevod prijevoda",
                [7.0, 3.0, 0.0],
                [b"", b"prijevod\nprijevoda\n"],
                [b"prevod/\n"] * 10 + [b"prevoda/\n"] * 10,
                timeouts,
                spawns,
            )
        self.assertEqual(ctx.exception.reason, FOREIGN_TOOL_FAILED)
        # Two list children, then the exhausted shared budget fails
        # closed before the next spawn.
        self.assertEqual(timeouts, [10.0, 3.0])
        self.assertEqual(spawns, ["list", "list"])

    def test_standalone_scan_keeps_per_child_limit(self) -> None:
        # A standalone caller (no shared deadline - the composed-view
        # recheck shape) keeps the full per-child limit for EVERY
        # child: 12 children consuming 9.5s in total all see the full
        # per-child timeout.
        clock = ForeignScanBudgetTests._Clock()
        clock.advance(100.0)
        consumptions = [4.0] + [0.5] * 11
        stdouts = [b"*\n", b"# prijevod 0\n"] + [b"prevod/\n"] * 10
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


class ForeignSelectorVerdictTests(unittest.TestCase):
    """Order 051-b, R1: the real Hunspell selector and the strict
    single-input analyze-mode verdict parse.  Pure and deterministic -
    the selector is a stem derivation and the verdict is a string
    parse, both exercised without any live tool."""

    BANNER = (
        "@(#) International Ispell Version 3.2.06 (but really Hunspell 1.7.2)\n"
    )

    def _sel(self, aff: str, dic: str) -> str:
        return foreign_detection._hunspell_selector(aff, dic)

    def _parse(self, out: str, word: str = "dom") -> bool:
        return foreign_detection._parse_analyze_verdict(out, word)

    def test_selector_is_colocated_common_stem(self) -> None:
        self.assertEqual(self._sel("/d/sl.aff", "/d/sl.dic"), "/d/sl")
        self.assertEqual(
            self._sel("/a/b/sl_SI.aff", "/a/b/sl_SI.dic"), "/a/b/sl_SI"
        )

    def test_selector_rejects_incompatible_pair(self) -> None:
        for aff, dic in (
            ("/d/sl.aff", "/d/other.dic"),  # different stem
            ("/d/sl.aff", "/e/sl.dic"),  # different directory
            ("/d/sla.aff", "/d/sl.dic"),  # wrong aff extension
            ("/d/sl.aff", "/d/sl.txt"),  # wrong dic extension
            ("/d/sl", "/d/sl.dic"),  # aff missing extension
        ):
            with self.assertRaises(ForeignToolError):
                self._sel(aff, dic)

    def test_acceptance_marker(self) -> None:
        # A lone '*' verdict (with or without the version banner,
        # with or without the trailing blank line) is the known word.
        self.assertTrue(self._parse(self.BANNER + "*\n"))
        self.assertTrue(self._parse("*\n"))
        self.assertTrue(self._parse(self.BANNER + "*\n\n"))

    def test_negative_verdicts(self) -> None:
        # '# <word> 0' (no suggestions) and '& <word> ...' (suggestions
        # present) are both the unknown-word negative verdict.
        self.assertFalse(self._parse(self.BANNER + "# dom 0\n"))
        self.assertFalse(self._parse(self.BANNER + "& dom 1 0: dome\n"))
        self.assertFalse(self._parse("# dom 0\n"))
        self.assertFalse(self._parse("& dom 3 0: a, b, c\n"))

    def test_malformed_result_is_fail_closed(self) -> None:
        for out in (
            "",  # empty output
            self.BANNER,  # banner only, no verdict
            self.BANNER + "* dom\n",  # acceptance marker with extras
            self.BANNER + "dom\n",  # bare echo is not a marker
            self.BANNER + "*\n*\n",  # two verdict lines
            self.BANNER + "& dome 1 0: dom\n",  # names another word
            self.BANNER + "# 0\n",  # negative marker without the word
            self.BANNER + "garbage\n",  # unrecognized line
            self.BANNER + "Hunspell 1.7.2\n*\n",  # two banner lines
        ):
            with self.assertRaises(ForeignToolError):
                self._parse(out)


class ForeignApertiumStageTests(_ForeignHarness, unittest.TestCase):
    """Order 051-c, R1/R2: the hbs-slv stage argv and failure
    handling, asserted against recorded launches - the bin directory
    prefixes the EXECUTABLE only, option tokens and absolute data
    paths are verbatim, the generator stage carries -g, and every
    nonzero stage exit is a fail-closed tool failure."""

    def _recorded_stages(
        self,
        returncodes: list[int] | None = None,
        stdout: bytes = b"prevod/\n",
    ) -> list[list[str]]:
        argvs: list[list[str]] = []
        returncodes = list(returncodes or [])

        def fake_run(args: object, **kwargs: Any) -> SimpleNamespace:
            argvs.append(list(args))
            code = returncodes.pop(0) if returncodes else 0
            return SimpleNamespace(returncode=code, stdout=stdout)

        with mock.patch.object(
            foreign_detection.subprocess, "run", fake_run
        ):
            foreign_detection._apertium_translations(
                str(self.bin), str(self.data.parent), "prijevod"
            )
        return argvs

    def test_stage_argv_executable_only_prefix_and_generation_flag(
        self,
    ) -> None:
        bin_ = str(self.bin)
        d = str(self.data)
        argvs = self._recorded_stages()
        self.assertEqual(
            argvs,
            [
                [bin_ + "/lt-proc", "-w", d + "/hbs-slv.automorf.bin"],
                [
                    bin_ + "/cg-proc",
                    "-w",
                    "-1",
                    "-n",
                    d + "/hbs-slv.rlx.bin",
                ],
                [bin_ + "/apertium-pretransfer"],
                [bin_ + "/lt-proc", "-b", d + "/hbs-slv.autobil.bin"],
                [bin_ + "/lrx-proc", d + "/hbs-slv.autolex.bin"],
                [
                    bin_ + "/apertium-transfer",
                    "-b",
                    d + "/apertium-hbs-slv.hbs-slv.t1x",
                    d + "/hbs-slv.t1x.bin",
                ],
                [
                    bin_ + "/apertium-interchunk",
                    d + "/apertium-hbs-slv.hbs-slv.t2x",
                    d + "/hbs-slv.t2x.bin",
                ],
                [
                    bin_ + "/apertium-postchunk",
                    d + "/apertium-hbs-slv.hbs-slv.t3x",
                    d + "/hbs-slv.t3x.bin",
                ],
                [bin_ + "/lt-proc", "-g", d + "/hbs-slv.autogen.bin"],
                [bin_ + "/lt-proc", "-p", d + "/hbs-slv.autopgen.bin"],
            ],
        )
        # No option token may ever carry the bin-directory prefix
        # (the real lt-proc treats '<bin_dir>/-w' as a file).
        for argv in argvs:
            for arg in argv[1:]:
                self.assertFalse(
                    arg.startswith(bin_),
                    f"path-prefixed option token: {arg}",
                )
        # The generator stage must enable generation mode.
        self.assertIn("-g", argvs[8])

    def test_stage_nonzero_exit_is_fail_closed(self) -> None:
        # A nonzero stage exit - INCLUDING exit 1 - is an operational
        # failure, never a silent stage skip (order 051-c, R1).
        for code in (1, 2):
            with self.subTest(exit_code=code), \
                    self.assertRaises(ForeignToolError) as ctx:
                self._recorded_stages(returncodes=[0, code])
            self.assertEqual(ctx.exception.reason, FOREIGN_TOOL_FAILED)


class ForeignSelectionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.hunspell = root / "hunspell"
        # Colocated common-stem pairs (order 051-b, R1) plus the
        # incompatible-pair fixtures: a same-directory different-stem
        # dic and a different-directory same-stem dic.
        self.hr_aff = root / "hr.aff"
        self.hr_dic = root / "hr.dic"
        self.sl_aff = root / "sl.aff"
        self.sl_dic = root / "sl.dic"
        self.other_dic = root / "other.dic"
        self.alt = root / "alt"
        self.alt.mkdir()
        self.alt_hr_dic = self.alt / "hr.dic"
        self.hunspell.write_text("x\n", encoding="utf-8")
        self.hr_aff.write_text("x\n", encoding="utf-8")
        self.hr_dic.write_text("x\n", encoding="utf-8")
        self.sl_aff.write_text("x\n", encoding="utf-8")
        self.sl_dic.write_text("x\n", encoding="utf-8")
        self.other_dic.write_text("x\n", encoding="utf-8")
        self.alt_hr_dic.write_text("x\n", encoding="utf-8")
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
            hr_aff_path=str(self.hr_aff),
            hr_dic_path=str(self.hr_dic),
            sl_aff_path=str(self.sl_aff),
            sl_dic_path=str(self.sl_dic),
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

    def test_enabled_incompatible_pair_fails(self) -> None:
        # Order 051-b, R1: the Hunspell pair must be colocated under
        # ONE common stem - a different stem, a different directory
        # or a wrong extension each refuse startup with the fixed
        # content-free label.
        incompatible = (
            {"hr_dic_path": str(self.other_dic)},  # same dir, other stem
            {"hr_dic_path": str(self.alt_hr_dic)},  # other dir, same stem
            {"sl_dic_path": str(self.sl_aff)},  # existing file, wrong extension
        )
        for over in incompatible:
            with self.assertRaises(ReviewPolicyError) as ctx:
                validate_foreign_selection(
                    self._enabled_policy(**over),
                    GamsPolicy(enabled=True),
                    ColeslawPolicy(enabled=True),
                )
            self.assertEqual(ctx.exception.label, "incompatible pair")

    def test_disabled_paths_stay_inert(self) -> None:
        validate_foreign_selection(
            ForeignPolicy(),
            GamsPolicy(enabled=False),
            ColeslawPolicy(enabled=False),
        )


if __name__ == "__main__":
    unittest.main()

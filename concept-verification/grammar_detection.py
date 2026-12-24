"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE.
COLESLAW grammar route (order 051-a, R2).

The demonstrated six-construction grammar route over the index v2
distributions: numeral, adjective and determiner disagreement at a
directly adjacent modifier-noun pair, prepositional case binding,
participle agreement with the auxiliary and the nearest possible
subject, and the coordinated participle.  The route is opt-in
(``[grammar]``) and rides the opt-in GaMS ``moznosti`` array only: it
adds bounded same-lemma ranked options - the whole new phrase never
needs attestation - and every option passes the same structural
re-bounding, the same acceptance gates and the same exact-span
composition as every other edit.  No CLASSLA is run at runtime; the
route reads ONLY the offline index (schema v2: ``analyses``,
``inflections`` and ``pattern_count`` - the interface coordinated with
the secondary pane in the private workorder directory).

Bounded work per text: one token pass, one protected-gap proof per
adjacent pair, and per rule firing a fixed number of bounded index
lookups, all cached per text.  The route never invents an option:
every offered form is an attested form of the SAME lemma in the index,
filtered by local agreement, support and distance exactly as in the
demonstrated prototype.  A comma before the modifier with a compatible
noun vetoes the pair (the demonstrated comma-ambiguity veto).

Operational lookup failures raise :class:`GrammarLookupError` (fixed
content-free label) - the engine preserves the completed original with
zero edits, the same fail-closed boundary as the COLESLAW phrase pass.

Order 056-a, R1 adds the pure two-modifier fixed-noun group proof
(:func:`derive_modifier_group` / :func:`modifier_options`) over the
existing COLESLAW phrase evidence: a preceding directly contiguous
modifier joins the anchor's exact modifier-noun alarm only under the
proved contiguity, eligibility, protection and anchored-noun evidence
above; the preserved noun is never edited.
"""

from __future__ import annotations

import math
import re
import sqlite3
from dataclasses import dataclass

from coleslaw_index import ColeslawIndex, ColeslawIndexError, LemmaForm, PatternTag
from detector import (
    Candidate,
    Token,
    _between_is_open,
)
from protected import Interval
from protection_policy import DEFAULT_PROTECTION_POLICY, ProtectionPolicy
from runtime_acceptance import is_lexical_unit
from runtime_detection import (
    _clean_coleslaw_suggestions,
    _maximal_original_boundary,
)

# Fixed score of a grammar-route candidate (order 051-a, R2/R3): above
# every legacy detector score, exactly as the COLESLAW phrase score -
# index support, not legacy suspicion, decides its ranking.
GRAMMAR_SCORE = 1.1
# Bounded option surface (order 050-a/051-a): at most four distinct
# local alternatives per target.
MAX_GRAMMAR_OPTIONS = 4
# The participle auxiliary search window (demonstrated prototype): at
# most this many tokens back from the participle.
MAX_AUXILIARY_WINDOW = 17
# Fixed lexical constants of the demonstrated prototype.
NUMERAL_DETERMINERS = ("en", "dva", "trije", "štirje")
COORDINATORS = ("in", "ter", "ali", "pa")
#: The demonstrated comma-ambiguity veto: text before the target ending
#: in "<word>, " whose noun morphology intersects the target's
#: adjective morphology.
_COMMA_BEFORE = re.compile(r"([^\W\d_]+),\s+\Z")

GRAMMAR_LOOKUP_FAILED = "GRAMMAR_LOOKUP_FAILED"

#: A five-slot tag: (UPOS, Case, Gender, Number, VerbForm); absent
#: features are None (incomplete morphology is ambiguous evidence,
#: never guessed).
Tag = tuple[str, str | None, str | None, str | None, str | None]


class GrammarLookupError(RuntimeError):
    """One bounded operational grammar-route lookup failure.

    Raised by the route when the injected index raises on an explicit
    operational failure class (SQLite error, OS error or the index's
    own explicit failure type).  The fixed label is the ONLY thing
    that may reach traces or reports; the exception content, the input
    and the index are never echoed.  Any OTHER exception type is a
    programming fault and propagates unchanged."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class ModifierMember:
    """One group modifier (order 056-a, R1): its EXACT original token
    (offsets from the frozen tokenization, never re-derived by
    searching for repeated text) and its already-proved ``options``
    (bounded same-noun alternatives from the existing COLESLAW phrase
    evidence); the proxy may recompute them before dispatch."""

    token: Token
    options: tuple[str, ...]


@dataclass(frozen=True)
class ModifierGroup:
    """A proven bounded two-modifier dependency group over ONE
    preserved, never-edited anchored noun (order 056-a, R1).  The
    members are source-ordered (preceding modifier first, then the
    exact modifier), each carrying its token and proved options; the
    noun is read-only context, never edited."""

    members: tuple[ModifierMember, ModifierMember]
    noun: Token


_LOOKUP_ERRORS: tuple[type[BaseException], ...] = (
    sqlite3.Error,
    OSError,
    ColeslawIndexError,
)


def _lookup(index: ColeslawIndex, method: str, *args: object, **kwargs: object) -> object:
    try:
        return getattr(index, method)(*args, **kwargs)
    except _LOOKUP_ERRORS:
        raise GrammarLookupError(GRAMMAR_LOOKUP_FAILED) from None


def _tag_of(row: LemmaForm) -> Tag:
    """One stored distribution row into the five-slot tag tuple."""
    return (row.upos, row.case, row.gender, row.number, row.verbform)


def _match(
    t: Tag,
    u: Tag,
) -> bool:
    """Case/Gender/Number slot agreement (demonstrated semantics: an
    absent slot is a wildcard and never blocks agreement)."""
    return all(t[h] is None or t[h] == u[h] for h in (1, 2, 3))


def _levenshtein(a: str, b: str) -> int:
    """Plain edit distance between two word forms (bounded by word
    length; the demonstrated prototype's distance term)."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        current = [i]
        for j, cb in enumerate(b, 1):
            current.append(
                min(
                    current[j - 1] + 1,
                    previous[j] + 1,
                    previous[j - 1] + (cb != ca),
                )
            )
        previous = current
    return previous[-1]


class _RouteContext:
    """Per-text bounded caches over the index (one pass, no re-query).

    Every lookup is a bounded indexed method of the index; the caches
    keep the route's total work linear in the token count with a small
    constant factor.  A lookup failure is raised once, at the first
    failing site (fail-closed)."""

    def __init__(self, index: ColeslawIndex) -> None:
        self._index = index
        self._analyses: dict[str, tuple[LemmaForm, ...]] = {}
        self._inflections: dict[tuple[str, str], tuple] = {}
        self._patterns: dict[tuple[PatternTag, PatternTag], int] = {}

    def analyses(self, form: str) -> tuple[LemmaForm, ...]:
        if form not in self._analyses:
            self._analyses[form] = tuple(_lookup(self._index, "analyses", form))
        return self._analyses[form]

    def tags(self, form: str, pos: str) -> list[tuple[str, Tag]]:
        """(lemma, five-slot tag) groups of one form for one UPOS."""
        return [
            (row.lemma, _tag_of(row)) for row in self.analyses(form) if row.upos == pos
        ]

    def cng_set(self, form: str, pos: str) -> frozenset[tuple[str, str, str]]:
        """Supported (Case, Gender, Number) set of one form for one
        UPOS (the demonstrated veto's tag lookup, over the v2
        distributions)."""
        return frozenset(
            (row.case, row.gender, row.number)
            for row in self.analyses(form)
            if row.upos == pos
            and row.case is not None
            and row.gender is not None
            and row.number is not None
        )

    def frequency(self, form: str) -> int:
        """Total attested occurrences of a form (the sum of its stored
        distribution rows; the bounded top-of-distribution sum)."""
        return sum(row.occurrences for row in self.analyses(form))

    def inflections(self, lemma: str, upos: str, **kwargs: object) -> tuple:
        key = (lemma, upos, frozenset(kwargs.items()))
        if key not in self._inflections:
            self._inflections[key] = tuple(
                _lookup(self._index, "inflections", lemma, upos, **kwargs)
            )
        return self._inflections[key]

    def pattern(self, left: Tag, right: Tag) -> int:
        key = (
            PatternTag(*left),
            PatternTag(*right),
        )
        if key not in self._patterns:
            self._patterns[key] = int(
                _lookup(self._index, "pattern_count", key[0], key[1])
            )
        return self._patterns[key]


def _pairvalue(
    context: _RouteContext,
    n: int,
    v: int,
    t: Tag,
    u: Tag,
) -> float:
    """The demonstrated pair value: adjacent tag-pattern frequency plus
    the smaller support count (log-scaled)."""
    return math.log1p(context.pattern(t, u)) * 0.15 + math.log1p(min(n, v)) * 0.12


def _eligible_unit(text: str, token: Token, policy: ProtectionPolicy) -> bool:
    """A grammar-route unit: a lexical unit passing the shared
    maximal-original / grapheme gate, lowercase or titlecase (a name
    is never rewritten to lowercase; a titlecase form re-enters its
    options capitalized per word)."""
    return (
        is_lexical_unit(token.text)
        and (token.text.islower() or token.text.istitle())
        and _maximal_original_boundary(text, token.start, token.end, policy)
    )


def _comma_veto(
    context: _RouteContext, text: str, start: int, form: str
) -> bool:
    """The demonstrated comma-ambiguity veto: the text before the
    target ends in "<word>, " and that word's supported NOUN morphology
    intersects the target's supported ADJ morphology - the modifier may
    agree with the pre-comma noun, so the pair is not a safe target."""
    match = _COMMA_BEFORE.search(text[:start])
    if match is None:
        return False
    return bool(
        context.cng_set(match.group(1), "NOUN") & context.cng_set(form, "ADJ")
    )


def _options_for(
    scores: dict[str, float],
    original: str,
    units: list[Token],
) -> tuple[str, ...]:
    """Structurally re-bound, case-adapted, ranked options (the
    demonstrated prototype's add() tail): at most four distinct
    nonblank local alternatives, each different from the original,
    every word alphabetic, a titlecase unit re-capitalized per word,
    then the shared fixed replacement re-bounding."""
    candidates: dict[str, float] = {}
    for replacement, score in scores.items():
        words = replacement.split()
        if replacement.casefold() == original.casefold():
            continue
        if not all(word.isalpha() for word in words):
            continue
        if len(words) != len(units):
            continue
        adapted = " ".join(
            word.capitalize() if token.text.istitle() else word
            for word, token in zip(words, units, strict=True)
        )
        candidates[adapted] = round(score, 6)
    ranked = sorted(candidates, key=lambda v: (-candidates[v], v))[:MAX_GRAMMAR_OPTIONS]
    return _clean_coleslaw_suggestions(ranked, original)


def grammar_candidates(
    text: str,
    tokens: list[Token],
    intervals: list[Interval],
    index: ColeslawIndex,
    policy: ProtectionPolicy = DEFAULT_PROTECTION_POLICY,
) -> list[Candidate]:
    """One bounded pass of the six demonstrated constructions.

    Returns grammar-route candidates (exact original slices, fixed
    :data:`GRAMMAR_SCORE`, the bounded same-lemma options in the
    ``coleslaw_suggestions`` evidence and the route label in the
    ``grammar_route`` evidence).  The deterministic selection of the
    detector applies to them exactly as to every other candidate:
    non-overlap and the length-scaled maximum bound.  Operational
    lookup failures raise :class:`GrammarLookupError`; a valid abstention
    (no evidence, ambiguous reading, comma veto) produces nothing."""
    context = _RouteContext(index)
    ws = [token.key for token in tokens]
    jobs: list[tuple[int, int, str, dict[str, float], list[Token]]] = []

    def conn(i: int, j: int) -> bool:
        return 0 <= i <= j < len(tokens) and all(
            text[tokens[h].end : tokens[h + 1].start] == " "
            and _between_is_open(tokens[h], tokens[h + 1], intervals)
            for h in range(i, j)
        )

    def analyses(i: int, pos: str) -> list[tuple[str, Tag]]:
        return context.tags(ws[i], pos) if 0 <= i < len(tokens) else []

    def add(i: int, j: int, path: str, o: dict[str, float]) -> None:
        a, b = tokens[i].start, tokens[j].end
        units = tokens[i : j + 1]
        if not conn(i, j):
            return
        if any(not _eligible_unit(text, t, policy) for t in units):
            return
        options = _options_for(o, text[a:b], units)
        if options:
            jobs.append((a, b, path, options, list(units)))

    for i, tok in enumerate(tokens):
        if not conn(i, i + 1):
            continue
        # Rule 1: directly adjacent modifier and noun; reject
        # compatible and ambiguous readings.
        ns = analyses(i + 1, "NOUN")
        ms = analyses(i, "ADJ") + analyses(i, "DET") + analyses(i, "NUM")
        ms = [
            (_l, t)
            for _l, t in ms
            if t[1] and t[3] and (t[0] != "NUM" or _l in NUMERAL_DETERMINERS)
        ]
        if any(analyses(i, pos) for pos in ("ADV", "VERB", "PART")):
            ms = []
        noun_rows = context.analyses(ws[i + 1])
        if (
            not any(t[0] == "NUM" for _l, t in ms)
            and analyses(i + 1, "VERB")
            and sum(r.occurrences for r in noun_rows if r.upos == "VERB")
            > context.frequency(ws[i + 1]) / 2
        ):
            ms = []
        nscheck: list[tuple[str, Tag]] = list(ns)
        for row in noun_rows:
            if row.upos == "NOUN" and row.occurrences >= 2 and row.number == "Dual":
                tag = _tag_of(row)
                if any(_l == row.lemma and tag[2] == u[2] for _l, u in ns):
                    nscheck.append((row.lemma, tag))
        if (
            ns
            and ms
            and not any(_match(t, u) for _l, t in ms for _u, u in nscheck)
            and not _comma_veto(context, text, tok.start, tok.text)
        ):
            prep = {
                t[1]
                for _l, t in analyses(i - 1, "ADP")
                if conn(i - 1, i) and t[1]
            }
            prevnum = {
                t[3]
                for _l, t in analyses(i - 1, "NUM") + analyses(i - 1, "DET")
                if conn(i - 1, i) and t[3] and _l in NUMERAL_DETERMINERS
            }
            o: dict[str, float] = {}
            typ = {"NUM": "numeral", "DET": "determiner", "ADJ": "adjective"}[
                ms[0][1][0]
            ]
            for _l, t in ms:
                for h, u in ns:
                    for x, _fx, n in context.inflections(
                        _l, t[0], min_occurrences=1
                    ):
                        tag_x = (
                            t[0],
                            _fx[0],
                            _fx[1],
                            _fx[2],
                            _fx[3],
                        )
                        if t[0] == "ADJ" and not any(
                            row.lemma == _l
                            and row.upos == "ADJ"
                            and (
                                row.case,
                                row.gender,
                                row.number,
                                row.verbform,
                            )
                            == (tag_x[1], tag_x[2], tag_x[3], tag_x[4])
                            and (row.degree or "Pos") == "Pos"
                            for row in context.analyses(x)
                        ):
                            continue
                        if (
                            n < context.frequency(x) * 0.005
                            or not tag_x[2]
                            or (
                                tag_x[0] in ("DET", "NUM")
                                and n < context.frequency(x) * 0.01
                            )
                        ):
                            continue
                        if (
                            (
                                tag_x[3] != t[3]
                                and t[0] in ("NUM", "DET")
                                and _l in NUMERAL_DETERMINERS
                            )
                            or not tag_x[1]
                            or (prep and tag_x[1] not in prep)
                            or (prevnum and tag_x[3] not in prevnum)
                        ):
                            continue
                        for y, _fy, v in context.inflections(
                            h, "NOUN", min_occurrences=1
                        ):
                            tag_y = ("NOUN", _fy[0], _fy[1], _fy[2], _fy[3])
                            if v < context.frequency(y) * 0.005 and tag_y[3] != "Dual":
                                continue
                            if (
                                tag_y[3] == "Dual"
                                and tag_y[1] in ("Acc", "Nom")
                                and y.endswith(("ama", "oma", "ah", "ih", "ov"))
                            ):
                                continue
                            if _l == "oba" and t[1] not in ("Acc", "Nom") and x != ws[i]:
                                continue
                            if (
                                t[0] == "ADJ"
                                and not prevnum
                                and not (prep and x == ws[i] and tag_x[1] in prep)
                                and y != ws[i + 1]
                                and u[3] != tag_y[3]
                            ):
                                continue
                            if t[0] == "ADJ" and x != ws[i] and y != ws[i + 1]:
                                continue
                            if tag_y[2] != u[2] or not _match(tag_x, tag_y):
                                continue
                            if (
                                t[0] in ("DET", "NUM")
                                and tag_x[1] != t[1]
                                and not prep
                            ):
                                continue
                            key = f"{x} {y}"
                            val = (
                                _pairvalue(context, n, v, tag_x, tag_y)
                                + 1.6 * (y == ws[i + 1])
                                + 0.8 * (x == ws[i])
                                - _levenshtein(ws[i], x)
                                - _levenshtein(ws[i + 1], y)
                                - int(tag_x[1] != t[1]) * 0.8
                                - int(u[1] != tag_y[1]) * 0.4
                                + 0.6 * (tag_x[3] == t[3])
                                + 0.5 * (tag_x[1] == u[1])
                            )
                            o[key] = max(o.get(key, -100.0), val)
            if o:
                add(i, i + 1, typ, o)
        # Rule 2: preposition, optional modifier, noun.
        cases = {t[1] for _l, t in analyses(i, "ADP") if t[1]}
        if cases and (analyses(i, "VERB") or analyses(i, "NOUN")):
            continue
        if cases and ws[i] in ("kot", "kakor"):
            continue
        if cases:
            j = i + 1
            mods = analyses(j, "ADJ") + analyses(j, "DET") + analyses(j, "NUM")
            if any(t[0] == "NUM" and _l not in NUMERAL_DETERMINERS for _l, t in mods):
                continue
            if mods and conn(i, i + 2) and analyses(i + 2, "NOUN"):
                j += 1
            else:
                mods = []
            nouns = analyses(j, "NOUN")
            if not nouns or any(t[1] in cases for _l, t in nouns):
                continue
            if mods and not any(t[1] in cases for _l, t in mods):
                continue
            o = {}
            for _l, t in nouns:
                for x, _fx, n in context.inflections(
                    _l, "NOUN", min_occurrences=1
                ):
                    tag_x = ("NOUN", _fx[0], _fx[1], _fx[2], _fx[3])
                    if (
                        n < context.frequency(x) * 0.01
                        or tag_x[1] not in cases
                        or tag_x[2] != t[2]
                        or tag_x[3] != t[3]
                    ):
                        continue
                    if mods and not any(_match(z, tag_x) for _lz, z in mods):
                        continue
                    val = -_levenshtein(ws[j], x) + math.log1p(n) * 0.1
                    o[x] = max(o.get(x, -100.0), val)
            if o:
                add(j, j, "preposition", o)
    # Rule 3: participle (and coordinated participle) agreement.
    for i, tok in enumerate(tokens):
        verbs = [
            (_l, t)
            for _l, t in analyses(i, "VERB") + analyses(i, "AUX")
            if t[4] == "Part"
        ]
        if not verbs or analyses(i, "NOUN"):
            continue
        for j in range(i - 1, max(-1, i - MAX_AUXILIARY_WINDOW), -1):
            if not conn(j, i):
                break
            aux = [
                t
                for _l, t in analyses(j, "AUX")
                if _l == "biti" and t[4] == "Fin" and t[3]
            ]
            numbers = {t[3] for t in aux}
            if len(numbers) != 1:
                continue
            num = next(iter(numbers))
            earlier = [
                u
                for u in range(j + 1, i)
                if any(
                    t[4] == "Part"
                    for _l, t in analyses(u, "VERB") + analyses(u, "AUX")
                )
            ]
            coord = [u for u in range(j + 1, i) if ws[u] in COORDINATORS]
            if earlier and not (
                coord and earlier[0] < coord[-1] and i - coord[-1] <= 3
            ):
                break
            if not earlier and i - j > 3:
                break
            subjects = [j - 1] + list(range(j + 1, min(earlier + [i])))
            if conn(j - 2, j) and (
                analyses(j - 1, "ADV") or analyses(j - 1, "PART")
            ):
                subjects.append(j - 2)
            genders = {
                t[2]
                for h in subjects
                if conn(min(h, j), max(h, j))
                for _l, t in analyses(h, "NOUN") + analyses(h, "PRON")
                if t[1] == "Nom" and t[3] == num and t[2]
            }
            if (
                not genders
                and num == "Dual"
                and conn(i, i + 2)
                and (analyses(i + 1, "NUM") or analyses(i + 1, "DET"))
            ):
                genders = {
                    t[2]
                    for _l, t in analyses(i + 2, "NOUN")
                    if t[1] == "Nom" and t[3] == num and t[2]
                }
            if earlier and (
                len(genders) != 1
                or any(
                    analyses(u, "NOUN") or analyses(u, "PRON")
                    for u in range(coord[-1] + 1, i)
                )
            ):
                break

            def ok(t: Tag, num=num, genders=genders) -> bool:
                return t[4] == "Part" and t[3] == num and (
                    not genders or t[2] in genders
                )

            if not any(ok(t) for _l, t in verbs):
                o = {}
                for _l, t in verbs:
                    for x, _fx, n in context.inflections(
                        _l, t[0], min_occurrences=1
                    ):
                        tag_x = (
                            t[0],
                            _fx[0],
                            _fx[1],
                            _fx[2],
                            _fx[3],
                        )
                        if ok(tag_x):
                            val = (
                                -_levenshtein(tok.key, x)
                                + math.log1p(n) * 0.18
                                + math.log1p(
                                    max(context.pattern(u, tag_x) for u in aux)
                                )
                                * 0.1
                            )
                            o[x] = max(o.get(x, -100.0), val)
                if o:
                    add(i, i, "coordination" if earlier else "participle", o)
            break
    candidates: list[Candidate] = []
    for a, b, path, options, units in jobs:
        candidates.append(
            Candidate(
                a,
                b,
                text[a:b],
                GRAMMAR_SCORE,
                {
                    "grammar_route": path,
                    "grammar_units": [t.text for t in units],
                    "coleslaw_suggestions": options,
                },
            )
        )
    return candidates


def modifier_options(
    modifier: str,
    noun: str,
    index: ColeslawIndex,
) -> tuple[str, ...]:
    """Order 056-a, R1: the one-word modifier alternatives for one
    observed adjacent lowercase ``modifier noun`` pair.

    Derives the options by reusing the EXISTING COLESLAW phrase
    evidence (``index.phrase`` - the established supported-set proof
    with its material-ambiguity and compatible-agreement vetoes and
    repeated-attestation floor) and retaining only whole alternative
    pairs whose noun surface is byte-identical to the observed
    (lowercase) noun - the anchored-noun proof.  Returns the modifier
    half, deduplicated in the phrase evidence's deterministic order.
    ``()`` on valid/ambiguous evidence or a differing noun surface;
    lookup failures raise :class:`GrammarLookupError` exactly like
    the rest of the route."""
    if type(modifier) is not str or type(noun) is not str:
        raise TypeError("modifier and noun must be strings")
    noun_key = noun.casefold()
    options: list[str] = []
    for pair in _lookup(index, "phrase", modifier, noun):
        words = pair.split()
        if len(words) == 2 and words[1] == noun_key:
            options.append(words[0])
    return tuple(dict.fromkeys(options))


def derive_modifier_group(
    text: str,
    tokens: list[Token],
    intervals: list[Interval],
    index: ColeslawIndex,
    anchor: Candidate,
    policy: ProtectionPolicy = DEFAULT_PROTECTION_POLICY,
) -> ModifierGroup | None:
    """Order 056-a, R1: the pure two-modifier fixed-noun group proof.

    A preceding directly contiguous modifier joins the anchor's exact
    modifier-noun alarm ONLY when every fact is proved from the
    inputs - no route-label trust, no offsets obtained by searching
    for repeated text:

    * the anchor's span is exactly two consecutive tokens of the
      frozen tokenization, the anchor text still equals the exact
      original slice, the gap between them is ONE ASCII space with a
      proved open (unprotected) adjacency (the existing conn-style
      gap proof; a protected gap rejects with ``None``), and both are
      eligible units;
    * the existing COLESLAW phrase evidence positively supports the
      SAME anchored noun for the anchor's modifier (the established
      alarm) and for the preceding modifier (lemma/POS support,
      attested inflection for the anchored noun, and the phrase
      policy's vetoes);
    * the preceding token is a directly contiguous eligible unit
      with a proved open single-space gap to the anchor's modifier.

    Defenses against stale inputs: every member token's slice must
    still equal its exact original text, the contiguous proven region
    (lead start to noun end) is rejected outright when ANY protection
    interval overlaps it (not only the gap proofs), and the group
    abstains for ANY non-lowercase unit - the phrase evidence itself
    qualifies lowercase only, so a non-lowercase unit retains the
    established ordinary route instead of a guessed grouping.

    The preserved noun is never a group member (it stays the group's
    read-only ``noun``).  ``None`` retains the
    established ordinary route (a group that does not fit is skipped
    as a unit); lookup failures raise :class:`GrammarLookupError`
    (fail-closed, the existing boundary).  Bounded work: one token
    scan plus at most two phrase lookups and a constant number of
    shared gates - no new threshold, no grammar-engine copy."""
    if not 0 <= anchor.start < anchor.end <= len(text):
        return None
    if text[anchor.start : anchor.end] != anchor.text:
        return None
    start_index = next(
        (i for i, token in enumerate(tokens) if token.start == anchor.start),
        None,
    )
    if start_index is None or start_index + 1 >= len(tokens):
        return None
    modifier, noun = tokens[start_index], tokens[start_index + 1]
    if noun.end != anchor.end:
        return None
    previous = start_index - 1
    if previous < 0:
        return None
    lead = tokens[previous]
    for unit in (lead, modifier, noun):
        # Stale-token defense: each member slice must still equal its
        # exact original token text.
        if text[unit.start : unit.end] != unit.text:
            return None
        # Case-safe abstention: the phrase evidence qualifies
        # lowercase only.
        if not unit.text.islower():
            return None
    # Direct protected-overlap rejection over the whole proven
    # contiguous region [lead.start, noun.end) - a stale token list
    # may overlap protection that its gaps do not prove.
    if any(
        interval.start < noun.end and lead.start < interval.end
        for interval in intervals
    ):
        return None
    if (
        text[modifier.end : noun.start] != " "
        or not _between_is_open(modifier, noun, intervals)
        or text[lead.end : modifier.start] != " "
        or not _between_is_open(lead, modifier, intervals)
    ):
        return None
    for unit in (lead, modifier, noun):
        if not _eligible_unit(text, unit, policy):
            return None
    anchor_options = modifier_options(modifier.key, noun.key, index)
    if not anchor_options:
        return None
    lead_options = modifier_options(lead.key, noun.key, index)
    if not lead_options:
        return None
    return ModifierGroup(
        members=(
            ModifierMember(lead, lead_options),
            ModifierMember(modifier, anchor_options),
        ),
        noun=noun,
    )


def rederive_grammar(
    text: str,
    start: int,
    end: int,
    index: ColeslawIndex,
    intervals: list[Interval],
    policy: ProtectionPolicy = DEFAULT_PROTECTION_POLICY,
) -> tuple[str, ...]:
    """The demonstrated recheck after interacting edits (order 051-a,
    R2): re-run the route on the composed validation view and return
    the options the view still positively supports for the exact
    rebased target slice - ``()`` when the view no longer produces the
    target or any option.  The caller rejects a surviving grammar edit
    whose replacement is no longer among the re-derived options (the
    group is rebuilt from the original)."""
    from detector import tokenize

    view_tokens = tokenize(text, intervals)
    found = [
        c
        for c in grammar_candidates(text, view_tokens, intervals, index, policy)
        if c.start == start and c.end == end
    ]
    if not found:
        return ()
    options = found[0].evidence.get("coleslaw_suggestions", ())
    return tuple(options) if isinstance(options, tuple) else ()

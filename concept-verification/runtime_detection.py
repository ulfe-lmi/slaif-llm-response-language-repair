"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE.
Source-compatible runtime detection (order 029-b).

One runtime detector for the runnable proxy.  The legacy unknown/rare
word signal is preserved EXACTLY (UNAVAILABLE unigram 1.0, known count
at most threshold 0.5, the local-context exact-local penalty, round6,
deterministic non-overlap source-ordered bounded selection), and the
corrected source-compatible fixed-anchor contrast adds the
local-context-only WORD alarm (score 0.4) and the grouped 2-4 unit
PHRASE target (score 0.45) produced BEFORE review.  The frozen raw
``detector`` module and its historical callers are untouched; only the
engine import routing changes.

Policy (order 029-b, requirements 1-3; uncalibrated contained
suspicion policy only, not a quality result):

1. Safeguards: same signature/modes/defaults, existing
   Candidate/Token/tokenize, ONE ``_evidence`` pass for ALL raw tokens
   in original order (including units later ineligible for review), so
   the owned RuntimeCorpus keeps the exact SQL schedule of the frozen
   detector.  New signals derive ONLY from the already-collected
   evidence dictionaries: no extra query, no re-query after a raw
   detect, no denominator/probability/entropy, no alternative-unigram
   inference, no automatic replacement.  Unigram-only mode gains no
   context alarms.  The caller passes the length-scaled selection
   maximum (order 040-a, R2: B * targets_per_call); the deterministic
   selection keeps scores, ranking, tie-breaking and non-overlap, and a
   safe non-positive maximum returns NO targets.  No hidden fixed
   target cap remains on the runnable path; the frozen historical
   ``detector`` module and its contracts are untouched.
   RuntimeCorpus errors and caller control propagate to the existing
   engine boundary untouched.

   Before ANY target assignment - legacy candidates as well as context
   units and anchors - every unit must pass the shared lexical /
   maximal-original / grapheme gate: one frozen lexical unit that is
   not a fragment of a larger machine source unit (no adjoining
   combining mark, grapheme joiner, format or unsafe control
   character, digit or underscore; ordinary prose boundaries stay
   eligible, including ASCII space/tab and the proven LF/CR line
   terminators).  Ineligible units stay in the raw token/evidence
   sequence, so the query budget is unchanged and filtering cannot
   manufacture adjacency or consume the cap.

2. WORD alarm (local-context only, score 0.4): the original and BOTH
   immediate anchors are lowercase lexical source units (frozen
   ``is_lexical_unit``) with EXACT unigram counts above the legacy
   threshold; both actual adjacent original bigrams are EXACT
   POSITIVE; the centered original trigram is EXACT with a known
   nonnegative count C; and the already-fetched fixed-neighbor
   alternatives contain a DISTINCT casefolded middle lexical unit
   with count A >= 2 * max(C, 1).  Identical/casefold-identical or
   non-lexical alternatives never support; CENSORED/UNAVAILABLE
   originals supply no signal and a missing row never means zero.
   Both source gaps contain only ASCII spaces/tabs: no protection,
   punctuation, newline, removed token or unsafe grapheme boundary.

3. PHRASE (score 0.45): maximal source-adjacent runs of actual word
   alarms are grouped BEFORE review.  Source-adjacent means
   consecutive raw tokens joined by a space/tab gap; invalid,
   protected, rare or unknown intervening tokens cannot be removed to
   join alarms, and mere low counts without fixed-anchor contrast are
   never grouped.  A one-unit run stays a word (only within 128
   original code points); a 2-4 unit run within 128 original code
   points becomes ONE exact original slice including its horizontal
   whitespace, with both anchors outside the whole span; an over-4,
   over-128 or otherwise unprovable run leaves ALL its context-only
   alarms unchanged and produces NO targets - never a clipped
   sub-run, never a fallback to component words.  After
   deduplication the complete phrase is preferred over overlapping
   context words by the unchanged bounded deterministic selection
   (sort (-score, start, end), non-overlap, cap maximum, source-ordered
   output).  No reviewer-chosen offsets, extension or
   second review; ranked alternatives are never sent to the reviewer.

4. Optional COLESLAW aggregate evidence (order 050-a, R3): when the
   caller injects a validated read-only ``ColeslawIndex`` (the opt-in
   ``[coleslaw]`` route only; the default ``None`` keeps every call
   byte-identical), the detector consults the index BEFORE ranking,
   with one bounded indexed lookup per eligible unit and no other
   work:

   - *Agreement phrase*: for each pair of CONSECUTIVE raw tokens whose
     source gap is exactly ONE ASCII space AND whose open-gap proof
     holds explicitly (no protected interval lies between the two
     tokens - a protection covering exactly the space is refused by
     the shared ``_between_is_open`` check, not inferred from the
     gap text) and where both units are lowercase lexical units that
     pass the shared maximal-original/grapheme gate,
     ``.phrase(left, right)`` is queried.  A nonempty result is a
     PHRASE candidate (score ``COLESLAW_PHRASE_SCORE`` = 1.1 - fixed
     ABOVE every legacy score so index support wins the ranking -
     within the 128 code-point target bound) spanning the exact
     original slice of the pair, carrying
     the attested alternative pairs as ``coleslaw_suggestions``.  The
     lookup applies even to common words (the corpus signals are not
     a precondition) and the candidate counts toward the same
     length-scaled selection cap as every other candidate.
   - *Precedence*: a strongly supported COLESLAW phrase is preferred
     over overlapping singles: a single-word candidate strictly
     contained in a produced phrase span is dropped before ranking
     (the phrase keeps both words as ONE target).  Grouped
     multi-unit phrase candidates are not singles and are left to the
     unchanged deterministic non-overlap selection.
   - *Close-spelling single*: for every remaining single-word
     suspicious candidate ``.word(form)`` is queried; a nonempty
     result is attached to that candidate's evidence as
     ``coleslaw_suggestions`` (the candidate itself is unchanged:
     same span, score and ranking).

   The index is attested-evidence only: it can add suspicion and
   bounded attested alternatives, never change a score threshold,
   widen a span, invent an alternative or auto-replace anything -
   every acceptance gate stays in force.  A valid empty result is an
   abstention (no candidate, no suggestions); any OPERATIONAL lookup
   failure raises :class:`ColeslawLookupError` with a fixed
   content-free label and the engine preserves the completed original
   with zero edits and zero review calls (the same fail-closed
   boundary as a RuntimeCorpus error at detection).
"""

from __future__ import annotations

import sqlite3
import unicodedata
from collections.abc import Sequence

from coleslaw_index import ColeslawIndex, ColeslawIndexError
from detector import (
    Candidate,
    Token,
    _between_is_open,
    _evidence,
    tokenize,
)
from pandoc_protection import grapheme_boundary_sensitive
from protected import Interval
from protection_policy import DEFAULT_PROTECTION_POLICY, ProtectionPolicy
from runtime_acceptance import is_lexical_unit

from corpus import Corpus

# Fixed, uncalibrated suspicion policy (order 029-b, R2/R3).
WORD_ALARM_SCORE = 0.4
PHRASE_ALARM_SCORE = 0.45
# Order 050-a R3: a COLESLAW-supported agreement phrase outranks every
# legacy score (UNAVAILABLE unigram 1.0, context phrase 0.45, word alarm
# 0.4) so index support, not legacy suspicion, decides its ranking.
COLESLAW_PHRASE_SCORE = 1.1
PHRASE_MAX_UNITS = 4
PHRASE_MAX_CODEPOINTS = 128

# Fixed content-free label for one operational COLESLAW lookup failure
# (order 050-a, R3); the fixed label is the ONLY thing that may reach
# traces or reports, never the exception content.
COLESLAW_LOOKUP_FAILED = "COLESLAW_LOOKUP_FAILED"

# Bounded attested-alternative limits (order 050-a, R2/R3): the index
# contract returns at most four distinct nonblank local alternatives
# that never equal the original; the detector re-bounds the values
# structurally (never linguistically) before they may travel to the
# opt-in GaMS ``moznosti`` array.
COLESLAW_MAX_SUGGESTIONS = 4
COLESLAW_MAX_SUGGESTION_CODEPOINTS = 128
COLESLAW_MAX_SUGGESTION_WORDS = 8


class ColeslawLookupError(RuntimeError):
    """One bounded operational COLESLAW lookup failure.

    Raised by the detector when an injected index raises on
    ``.phrase``/``.word`` (order 050-a, R3).  The fixed content-free
    label names nothing about the input, the index or the exception;
    the engine treats it as the same fail-closed evidence boundary as
    an early RuntimeCorpus error: the completed original is preserved
    with zero edits and zero review calls.
    """

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


_HORIZONTAL_GAP = frozenset(" \t")


# Ordinary whitespace boundaries that form their own graphemes and keep
# a full word eligible: ASCII space plus the proven LF/CR/TAB
# terminators (frozen grapheme_boundary_sensitive).
_ORDINARY_WHITESPACE = frozenset(" \t\n\r")

def _horizontal_gap(gap: str) -> bool:
    """True iff the source gap holds only ASCII spaces and tabs."""
    return all(char in _HORIZONTAL_GAP for char in gap)


def _maximal_original_boundary(
    text: str,
    start: int,
    end: int,
    policy: ProtectionPolicy = DEFAULT_PROTECTION_POLICY,
) -> bool:
    """True iff the token is not a fragment of a larger machine source
    unit (order 029-b, R1; A R2): the source character adjoining the
    token on either side (when present) must not be a digit, an
    underscore, a grapheme-joining character (combining mark, ZWJ /
    ZWNJ, variation selector, regional indicator, emoji modifier,
    NEL/LS/PS, NUL, VT, FF - frozen
    ``grapheme_boundary_sensitive``), a format character (Cf) or any
    other unsafe control character.  The Unicode-specific joining
    guards (the frozen ``grapheme_boundary_sensitive`` test, format
    characters and unsafe control characters) are gated by
    ``unicode_grapheme_safety`` (order 048-a, R5); the independent
    digit and underscore boundaries always remain.  Ordinary prose
    boundaries stay eligible: ASCII space and tab plus the proven
    line/column terminators LF and CR form their own graphemes."""
    for position in (start - 1, end):
        if 0 <= position < len(text):
            char = text[position]
            category = unicodedata.category(char)
            if (
                char.isdigit()
                or char == "_"
                or (
                    policy.unicode_grapheme_safety
                    and (
                        grapheme_boundary_sensitive(char)
                        or category == "Cf"
                        or (category == "Cc" and char not in _ORDINARY_WHITESPACE)
                    )
                )
            ):
                return False
    return True


def _target_unit(
    text: str,
    token: Token,
    policy: ProtectionPolicy = DEFAULT_PROTECTION_POLICY,
) -> bool:
    """The shared lexical / maximal-original / grapheme gate applied
    before ANY target assignment (order 029-b, R1/R2): the token must
    be one frozen lexical unit and not a fragment of a larger machine
    source unit.  Ineligible units stay in the raw token/evidence
    sequence; they are simply never assigned as targets or context
    support."""
    return is_lexical_unit(token.text) and _maximal_original_boundary(
        text, token.start, token.end, policy
    )


def _coleslaw_phrase_unit(
    text: str,
    token: Token,
    policy: ProtectionPolicy,
) -> bool:
    """One side of an eligible COLESLAW agreement pair (order 050-a,
    R3): a LOWERCASE lexical unit that passes the shared
    maximal-original / grapheme gate.  Lowercase on the raw text
    (exact equality with its casefold) keeps the lookup attested to
    the actual form; common words are eligible too - the corpus
    signals are not a precondition."""
    return (
        is_lexical_unit(token.text)
        and token.text == token.text.casefold()
        and _maximal_original_boundary(text, token.start, token.end, policy)
    )


def _clean_coleslaw_suggestions(
    values: object,
    original: str,
) -> tuple[str, ...]:
    """Structurally re-bound attested alternatives (order 050-a, R3).

    The index contract already returns deterministic 0-4 distinct
    nonblank local alternatives that never equal the original; this
    keeps only the values that also survive the fixed replacement
    bounds (string, nonblank, distinct, never the original target,
    at most 128 code points and 8 words, at most four total, in the
    index's deterministic order).  It never invents, rewrites or
    ranks alternatives linguistically."""
    if not isinstance(values, (list, tuple)):
        return ()
    cleaned: list[str] = []
    for item in values:
        if type(item) is not str or not item.strip():
            continue
        if item == original or item in cleaned:
            continue
        if len(item) > COLESLAW_MAX_SUGGESTION_CODEPOINTS:
            continue
        if len(item.split()) > COLESLAW_MAX_SUGGESTION_WORDS:
            continue
        cleaned.append(item)
        if len(cleaned) >= COLESLAW_MAX_SUGGESTIONS:
            break
    return tuple(cleaned)


#: The explicit operational-failure classes of one index lookup
# (order 050-a, R3): SQLite errors, file-system errors and the
# index's own explicit failure type.  Any OTHER exception type is
# a programming fault and propagates unchanged - it is never
# disguised as a safe lookup abstention.
_COLESLAW_LOOKUP_ERRORS: tuple[type[BaseException], ...] = (
    sqlite3.Error,
    OSError,
    ColeslawIndexError,
)


def _coleslaw_lookup(
    index: ColeslawIndex, method: str, *args: str, **kwargs: object
) -> object:
    """One bounded index lookup with the fail-closed operational
    boundary (order 050-a, R3): a valid return (including an empty
    abstention) is passed through unchanged; one of the EXPLICIT
    operational failure classes (SQLite error, OS error,
    :class:`coleslaw_index.ColeslawIndexError`) raises the fixed
    content-free :class:`ColeslawLookupError` - the exception
    content, the input and the index are never echoed.  No other
    exception type is caught: a non-operational failure propagates
    instead of being disguised as an abstention.  Order 055-a, R5:
    the schema-v2 ``analyses`` and ``inflections`` methods share the
    exact same boundary."""
    try:
        if method == "phrase":
            return index.phrase(args[0], args[1])
        if method == "analyses":
            return index.analyses(args[0])
        if method == "inflections":
            return index.inflections(*args, **kwargs)
        return index.word(args[0])
    except _COLESLAW_LOOKUP_ERRORS:
        raise ColeslawLookupError(COLESLAW_LOOKUP_FAILED) from None


def _agreement_inflection_options(
    text: str,
    tokens: list[Token],
    intervals: list[Interval],
    policy: ProtectionPolicy,
    index: ColeslawIndex,
    position: int,
) -> tuple[tuple[str, ...], tuple[str, str, str, str]] | None:
    """Order 055-a, R5: the positively attested compatible same-lemma
    forms for ONE single-word modifier candidate, or ``None`` when the
    narrow gate does not fully hold (the existing close-spelling
    options are then kept unchanged - abstention, never invention).

    The gate: schema v2 (a v1/word-phrase-only index keeps the
    existing options); the candidate is a lowercase lexical unit with
    EXACTLY one open single-space adjacency to the next unit, which
    itself passes the phrase-side gate (the head side); the head's
    attested analyses are exactly ONE supported reading - one
    (lemma, NOUN) pair with one full supported (case, gender,
    number) (a competing material non-noun role or lemma abstains);
    the candidate's attested analyses are exactly one (lemma, ADJ)
    pair; its own attested CNG already matching the head abstains
    before the limited query; and that lemma has at least one
    positively attested form agreeing with the head CNG.  Every lookup rides the existing
    :data:`_COLESLAW_LOOKUP_ERRORS` boundary."""
    if position < 0 or position + 1 >= len(tokens):
        return None
    tok = tokens[position]
    head = tokens[position + 1]
    # A v1-shaped double may lack the property entirely: default to
    # the non-v2 abstention, never an attribute fault.
    if getattr(index, "schema_version", 1) != 2:
        return None
    if not is_lexical_unit(tok.text) or tok.text != tok.text.casefold():
        return None
    # Exactly ONE ASCII space, and the gap is open (the shared
    # protected-interval proof), exactly as the phrase side.
    if text[tok.end : head.start] != " " or not _between_is_open(
        tok, head, intervals
    ):
        return None
    if not _coleslaw_phrase_unit(text, head, policy):
        return None
    source_analyses = _coleslaw_lookup(index, "analyses", tok.text)
    pairs = {(item.lemma, item.upos) for item in source_analyses}
    if len(pairs) != 1:
        return None
    (lemma, upos), = pairs
    if upos != "ADJ":
        return None
    head_analyses = _coleslaw_lookup(index, "analyses", head.text)
    # ONE supported head reading: a competing material role (any
    # non-noun UPOS) or a competing lemma is a full abstention.
    head_pairs = {(item.lemma, item.upos) for item in head_analyses}
    if len(head_pairs) != 1:
        return None
    (_head_lemma, head_upos), = head_pairs
    if head_upos != "NOUN":
        return None
    # ... and exactly one complete supported (case, gender, number).
    cngs = {
        (item.case, item.gender, item.number)
        for item in head_analyses
        if item.case and item.gender and item.number
    }
    if len(cngs) != 1:
        return None
    (case, gender, number), = cngs
    # An already-compatible source is detected from the ACTUAL source
    # analyses BEFORE the limited inflection query, so the top-four
    # truncation can never conceal its valid reading.
    source_cngs = {
        (item.case, item.gender, item.number)
        for item in source_analyses
        if item.upos == "ADJ" and item.case and item.gender and item.number
    }
    if (case, gender, number) in source_cngs:
        return None
    inflections = _coleslaw_lookup(
        index,
        "inflections",
        lemma,
        "ADJ",
        case=case,
        gender=gender,
        number=number,
        min_occurrences=1,
        limit=COLESLAW_MAX_SUGGESTIONS,
    )
    forms = tuple(item[0] for item in inflections)
    if not forms:
        return None
    return forms, (head.text, case, gender, number)


def _apply_coleslaw(
    text: str,
    tokens: list[Token],
    intervals: list[Interval],
    candidates: list[Candidate],
    policy: ProtectionPolicy,
    index: ColeslawIndex,
) -> list[Candidate]:
    """The optional COLESLAW pass BEFORE ranking (order 050-a, R3).

    Bounded work: one indexed lookup per eligible adjacent pair (the
    agreement phrase) and one per remaining single-word candidate
    (the close-spelling word) - each a read-only bounded indexed
    method, never a per-token scan.  The produced phrase candidates
    use the exact original slice of the pair and the fixed
    ``COLESLAW_PHRASE_SCORE`` (1.1, above every legacy score); a
    strongly supported phrase is preferred over
    overlapping singles (a single-word candidate strictly contained
    in a produced phrase span is dropped); every remaining
    single-word candidate carries its attested close-spelling
    alternatives in its evidence.  Grouped multi-unit candidates are
    untouched and the unchanged deterministic selection below
    (sort, non-overlap, cap) decides the final targets."""
    phrase_spans: list[tuple[int, int]] = []
    phrase_candidates: list[Candidate] = []
    for i in range(len(tokens) - 1):
        left, right = tokens[i], tokens[i + 1]
        # Exactly ONE ASCII space between the two units: no
        # punctuation, newline, tab or segmentation gap of any
        # kind.  Tokens never include protected text, but a
        # protected interval may cover EXACTLY the space between
        # two tokens and leave the gap text unchanged - the open
        # gap is therefore proven explicitly with the shared
        # _between_is_open check, never inferred from the gap text.
        if text[left.end : right.start] != " ":
            continue
        if not _between_is_open(left, right, intervals):
            continue
        if not (
            _coleslaw_phrase_unit(text, left, policy)
            and _coleslaw_phrase_unit(text, right, policy)
        ):
            continue
        span_start, span_end = left.start, right.end
        if span_end - span_start > PHRASE_MAX_CODEPOINTS:
            continue  # over the fixed 128 cp target bound: no target
        original = text[span_start:span_end]
        alternatives = _clean_coleslaw_suggestions(
            _coleslaw_lookup(index, "phrase", left.text, right.text),
            original,
        )
        if not alternatives:
            continue  # valid abstention: no candidate, no suggestion
        phrase_candidates.append(
            Candidate(
                span_start,
                span_end,
                original,
                COLESLAW_PHRASE_SCORE,
                {
                    "coleslaw_phrase": True,
                    "units": [left.text, right.text],
                    "coleslaw_suggestions": alternatives,
                },
            )
        )
        phrase_spans.append((span_start, span_end))
    if phrase_spans:
        # Strongly supported phrase preferred over overlapping
        # singles: a single-word candidate strictly contained in a
        # produced phrase span is dropped (grouped multi-unit
        # candidates are not singles and stay for the unchanged
        # deterministic non-overlap selection).
        candidates = [
            item
            for item in candidates
            if item.evidence.get("context_phrase") is True
            or not any(
                span_start <= item.start and item.end <= span_end
                for span_start, span_end in phrase_spans
            )
        ]
    # Close-spelling alternatives for every remaining single-word
    # suspicious candidate (deterministic order, bounded lookups).
    # Order 055-a, R5: a single-word modifier with a stably identified
    # head noun prefers up to four positively attested compatible
    # same-lemma inflections (schema v2) BEFORE the existing
    # close-spelling list; every other case keeps the existing
    # options exactly.
    token_position = {(t.start, t.end): i for i, t in enumerate(tokens)}
    refreshed: list[Candidate] = []
    for item in candidates:
        if item.evidence.get("context_phrase") is True:
            refreshed.append(item)
            continue
        if item.evidence.get("coleslaw_phrase") is True:
            refreshed.append(item)
            continue
        spelling = _clean_coleslaw_suggestions(
            _coleslaw_lookup(index, "word", item.text), item.text
        )
        injected = _agreement_inflection_options(
            text,
            tokens,
            intervals,
            policy,
            index,
            token_position.get((item.start, item.end), -1),
        )
        if injected is not None:
            inflection_forms, head_provenance = injected
            alternatives = _clean_coleslaw_suggestions(
                inflection_forms + tuple(spelling), item.text
            )
        else:
            alternatives = spelling
        if not alternatives:
            refreshed.append(item)
            continue
        evidence = dict(item.evidence)
        evidence["coleslaw_suggestions"] = alternatives
        if injected is not None:
            # R5 provenance: the head word and the exact CNG whose
            # agreement produced the inflection-first order.
            evidence["coleslaw_head"] = head_provenance
        refreshed.append(
            Candidate(item.start, item.end, item.text, item.score, evidence)
        )
    refreshed.extend(phrase_candidates)
    return refreshed


def _positive_exact(record: object) -> int | None:
    """The count when the evidence record is EXACT with a positive
    integer count; UNAVAILABLE/CENSORED states and known zeros are not
    positive support (order 029-b, R2)."""
    if not isinstance(record, dict) or record.get("state") != "EXACT":
        return None
    count = record.get("count")
    if type(count) is not int or count <= 0:
        return None
    return count


def _known_above(record: object, threshold: int) -> bool:
    """True iff the evidence record is EXACT with an integer count
    strictly above ``threshold`` (missing/censored/nonpositive rows
    never qualify)."""
    if not isinstance(record, dict) or record.get("state") != "EXACT":
        return False
    count = record.get("count")
    return type(count) is int and count > threshold


def _word_alarm(
    text: str,
    tokens: list[Token],
    index: int,
    evidence: dict[str, object],
    all_evidence: list[dict[str, object]],
    threshold: int,
    policy: ProtectionPolicy = DEFAULT_PROTECTION_POLICY,
) -> bool:
    """The fixed-anchor local-context word alarm (order 029-b, R2).

    Derives ONLY from the already-collected evidence dictionaries of
    the token and its two immediate anchors: it never issues an extra
    query, never uses a denominator or probability, and never treats a
    missing row as a zero.
    """
    token = tokens[index]
    left = tokens[index - 1]
    right = tokens[index + 1]
    for unit in (token, left, right):
        # Lowercase lexical source unit on the raw bytes, plus the
        # shared maximal-original / grapheme gate: a fragment of a
        # larger machine unit never alarms and never anchors.
        if (
            not is_lexical_unit(unit.text)
            or unit.text != unit.text.casefold()
            or not _maximal_original_boundary(text, unit.start, unit.end, policy)
        ):
            return False
    if not _known_above(all_evidence[index - 1]["unigram"], threshold):
        return False
    if not _known_above(evidence["unigram"], threshold):
        return False
    if not _known_above(all_evidence[index + 1]["unigram"], threshold):
        return False
    if _positive_exact(evidence.get("left_bigram")) is None:
        return False
    if _positive_exact(evidence.get("right_bigram")) is None:
        return False
    trigram = evidence.get("trigram")
    if not isinstance(trigram, dict) or trigram.get("state") != "EXACT":
        return False
    centered = trigram.get("count")
    if type(centered) is not int or centered < 0:
        return False
    # Both source gaps must hold only horizontal ASCII whitespace;
    # the open-gap proof (presence of the bigram/trigram/alternatives
    # records) already excludes protected intervals between anchors.
    if not _horizontal_gap(text[left.end : token.start]):
        return False
    if not _horizontal_gap(text[token.end : right.start]):
        return False
    alternatives = evidence.get("alternatives")
    if not isinstance(alternatives, list):
        return False
    center = token.key
    for item in alternatives:
        if (
            not isinstance(item, tuple)
            or len(item) != 2
            or not isinstance(item[0], str)
            or type(item[1]) is not int
        ):
            continue
        middle, alternative_count = item
        if middle.casefold() == center:
            continue  # identical/casefold-identical never supports
        if not is_lexical_unit(middle):
            continue
        if alternative_count >= 2 * max(centered, 1):
            return True
    return False


def _source_adjacent(text: str, tokens: list[Token], first: int, second: int) -> bool:
    """True iff two alarm tokens are consecutive raw tokens joined by
    a space/tab gap: nothing between them may be removed to join the
    run (order 029-b, R3)."""
    return second == first + 1 and _horizontal_gap(
        text[tokens[first].end : tokens[second].start]
    )


def _group_candidates(
    text: str,
    tokens: list[Token],
    alarm_indices: list[int],
    all_evidence: list[dict[str, object]],
) -> list[Candidate]:
    """Group maximal source-adjacent runs of word alarms (order
    029-b, R3): a one-unit run stays a word and a 2-4 unit run within
    the code-point bound becomes ONE exact original slice; an over-4,
    over-128 or otherwise unprovable run leaves ALL its context-only
    alarms unchanged and yields NO targets - never a clipped sub-run
    and never a fallback to component words."""
    runs: list[list[int]] = []
    for index in alarm_indices:
        if runs and _source_adjacent(text, tokens, runs[-1][-1], index):
            runs[-1].append(index)
        else:
            runs.append([index])
    candidates: list[Candidate] = []
    for run in runs:
        first, last = run[0], run[-1]
        span_start = tokens[first].start
        span_end = tokens[last].end
        if span_end - span_start > PHRASE_MAX_CODEPOINTS:
            continue  # overlong run: alarms unchanged, no targets
        if len(run) == 1:
            candidates.append(
                Candidate(
                    tokens[first].start,
                    tokens[first].end,
                    tokens[first].text,
                    WORD_ALARM_SCORE,
                    all_evidence[first],
                )
            )
        elif len(run) <= PHRASE_MAX_UNITS:
            candidates.append(
                Candidate(
                    span_start,
                    span_end,
                    text[span_start:span_end],
                    PHRASE_ALARM_SCORE,
                    {
                        "context_phrase": True,
                        "units": [tokens[index].text for index in run],
                    },
                )
            )
        # A longer run is unprovable as one bounded target: all of its
        # context-only alarms stay unchanged, none becomes a target.
    return candidates


def detect(
    text: str,
    corpus: Corpus,
    intervals: list[Interval] | None = None,
    *,
    mode: str = "local-context",
    threshold: int = 3,
    maximum: int = 4,
    policy: ProtectionPolicy = DEFAULT_PROTECTION_POLICY,
    coleslaw: ColeslawIndex | None = None,
    domain_candidates: Sequence[Candidate] | None = None,
    selection_pool: list[Candidate] | None = None,
) -> list[Candidate]:
    """Source-compatible runtime detection (order 029-b).

    Same signature, modes, defaults and legacy scoring as the frozen
    detector, plus the local-context-only fixed-anchor word alarms and
    grouped phrase targets.  One ``_evidence`` pass for ALL raw tokens
    in original order; the owned corpus keeps the exact SQL schedule
    and nothing is re-queried.  The selection maximum is the caller's
    length-scaled allowance (order 040-a, R2); no hidden fixed cap is
    applied on the runnable path.

    ``coleslaw`` (order 050-a, R3) is the optional validated
    read-only COLESLAW aggregate index, injected ONLY on the opt-in
    ``[coleslaw]`` route; the default ``None`` keeps every call
    unchanged.  When given, the bounded pre-ranking pass adds the
    attested agreement-phrase candidates, prefers them over
    overlapping singles and attaches the attested close-spelling
    alternatives to the remaining single-word candidates (see module
    docstring stage 4).  Operational lookup failure raises
    :class:`ColeslawLookupError` (fail-closed: the caller preserves
    the completed original).

    ``domain_candidates`` (order 051-a, R2) are the opt-in
    demonstrated grammar-route and foreign-route candidates computed
    by the caller over the SAME immutable original and protection
    proof (grammar_detection / foreign_detection); the default ``None``
    keeps every call unchanged.  When given, they merge into the
    candidate pool AFTER the COLESLAW pass and compete under the
    unchanged deterministic selection: score sort, strict non-overlap
    and the caller's length-scaled maximum.  The domain routes carry
    their bounded same-lemma options in the
    ``coleslaw_suggestions`` evidence and their route label in the
    ``grammar_route`` / ``foreign_route`` evidence; no re-detection on
    edits happens here.

    ``selection_pool`` (order 053-a, R1) is an optional out-list: when
    given, it receives the COMPLETE actual detector candidate spans
    (original start/end order) BEFORE the deterministic non-overlap
    selection and the length-scaled maximum truncate them - kept,
    unreviewed and cap-dropped spans included.  It is a read-only
    observation: no second evidence pass, no scoring change, no
    re-detection; the default ``None`` keeps every existing call
    unchanged.
    """
    if mode not in ("unigram-only", "local-context"):
        raise ValueError("unknown detector mode")
    intervals = intervals or []
    tokens = tokenize(text, intervals)
    all_evidence: list[dict[str, object]] = [
        _evidence(corpus, tokens, index, intervals) for index in range(len(tokens))
    ]
    candidates: list[Candidate] = []
    for index, token in enumerate(tokens):
        evidence = all_evidence[index]
        unigram = evidence["unigram"]
        assert isinstance(unigram, dict)
        state = str(unigram["state"])
        count = unigram.get("count")
        score = 0.0
        if state == "UNAVAILABLE":
            score += 1.0
        elif isinstance(count, int) and count <= threshold:
            score += 0.5
        if mode == "local-context":
            exact_local = sum(
                isinstance(value, dict) and value.get("state") == "EXACT"
                for key, value in evidence.items()
                if key.endswith("bigram") or key == "trigram"
            )
            if exact_local:
                score -= min(0.35, 0.1 * exact_local)
        if score <= 0:
            continue
        # Common lexical / maximal-original / grapheme gate BEFORE any
        # target assignment: a nonlexical raw token or a fragment of a
        # larger machine source unit is never a target, and an
        # ineligible unit must not consume the cap or obscure an
        # eligible one.
        if not _target_unit(text, token, policy):
            continue
        candidates.append(
            Candidate(token.start, token.end, token.text, round(score, 6), evidence)
        )
    if mode == "local-context":
        alarm_indices = [
            index
            for index in range(len(tokens))
            if 0 < index < len(tokens) - 1
            and _word_alarm(
                text, tokens, index, all_evidence[index], all_evidence, threshold,
                policy,
            )
        ]
        candidates.extend(_group_candidates(text, tokens, alarm_indices, all_evidence))
        if coleslaw is not None:
            # Opt-in COLESLAW aggregate evidence (order 050-a, R3):
            # bounded indexed lookups BEFORE the ranking below; an
            # operational lookup failure raises ColeslawLookupError
            # and the caller fails closed on the completed original.
            candidates = _apply_coleslaw(
                text, tokens, intervals, candidates, policy, coleslaw
            )
        if domain_candidates:
            # Opt-in demonstrated domain routes (order 051-a, R2):
            # merge AFTER the COLESLAW pass, BEFORE the unchanged
            # deterministic selection (score sort, strict non-overlap,
            # length-scaled maximum).
            candidates.extend(domain_candidates)
    if selection_pool is not None:
        # Order 053-a, R1: expose the actual pre-selection detector
        # spans (observation only; the selection below is unchanged).
        selection_pool.extend(
            sorted(candidates, key=lambda item: (item.start, item.end))
        )
    cap = maximum
    if cap <= 0:
        return []
    candidates.sort(key=lambda item: (-item.score, item.start, item.end))
    selected: list[Candidate] = []
    for candidate in candidates:
        if any(
            candidate.start < prior.end and candidate.end > prior.start
            for prior in selected
        ):
            continue
        selected.append(candidate)
        if len(selected) >= cap:
            break
    return sorted(selected, key=lambda item: (item.start, item.end))

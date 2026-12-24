"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE.
Composed-result validation for individually accepted edits."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from detector import Candidate, Token, tokenize
from protected import Interval
from protection_policy import DEFAULT_PROTECTION_POLICY, ProtectionPolicy
from qwen_client import Proposal
from runtime_acceptance import accept

from corpus import Corpus

# Fixed content-free reason label for an edit that passed individual
# acceptance but whose interacting conflict group is not positively
# supported by the composed result (order 027-a, requirements 3-5).
COMPOSED_REJECTED = "composed-context-rejected"

# Fixed content-free reason label for the whole optional pass that
# must abstain to the completed original because a validation mapping
# cannot be proved (order 027-a, requirement 6).
COMPOSED_MAPPING_UNPROVABLE = "composed-mapping-unprovable"


class ComposedMappingError(ValueError):
    """A validation mapping cannot be proved for one record: its
    rebased span is out of range, no longer equals the exact original
    slice, or matches no actual token of the validation view.  Order
    027-a requirement 6 requires the WHOLE optional pass to abstain to
    the conservatively completed original - never to retain the
    independently supported groups around the unprovable mapping.
    """


@dataclass(frozen=True)
class ComposedRecord:
    """One individually accepted edit plus the exact original context
    needed to re-validate it under the prospective composition of the
    other surviving edits (order 027-a, requirements 3 and 4).

    All coordinates are Python Unicode code-point coordinates into the
    UNMODIFIED original (A-SPAN-01): ``text`` is the exact original
    slice at ``start:end`` (the whole selected span), and ``left``/
    ``right`` are the casefolded keys of the EXTERNAL neighbor tokens
    immediately outside that span, with their exact original bounds -
    the span's internal words are never its external neighbors.
    ``replacement`` is the accepted nonempty string and
    ``decision_index`` locates the engine decision record this edit
    produced.

    ``domain_route`` / ``domain_options`` (order 051-a, R2) are the
    demonstrated domain-route recheck marks: set ONLY on the opt-in
    grammar/foreign route, ``domain_route`` names the route and
    ``domain_options`` carries the route's bounded options exactly as
    derived at detection time (the default ``None`` marks a
    non-domain edit and keeps every historical construction
    unchanged).
    """

    decision_index: int
    start: int
    end: int
    text: str
    replacement: str
    left: str | None
    right: str | None
    left_bounds: tuple[int, int] | None
    right_bounds: tuple[int, int] | None
    domain_route: str | None = None
    domain_options: tuple[str, ...] | None = None


def _shift(edits: Sequence[tuple[int, int, str]], position: int) -> int:
    """Net code-point displacement at ``position`` caused by the given
    exact original-coordinate edits, of which none intersects the
    queried region (every edit ends at or before the position, or
    starts at or after it)."""
    return sum(
        len(replacement) - (end - start)
        for start, end, replacement in edits
        if end <= position
    )


def _compose_view(
    original: str,
    others: Sequence[tuple[int, int, str]],
    intervals: Sequence[Interval],
) -> tuple[str, list[Interval]]:
    """The validation view: the original with the exact ``others``
    edits composed (descending, original coordinates), plus the
    protected intervals displaced by the same exact arithmetic.  The
    edits never intersect protected content, so every interval is
    either wholly displaced or untouched and the mapping is exact."""
    ordered = sorted(others, key=lambda item: (item[0], item[1]))
    view = original
    for start, end, replacement in reversed(ordered):
        view = view[:start] + replacement + view[end:]
    return view, [
        Interval(
            interval.start + _shift(ordered, interval.start),
            interval.end + _shift(ordered, interval.start),
            interval.reason,
        )
        for interval in intervals
    ]


def _interacts(a: ComposedRecord, b: ComposedRecord) -> bool:
    """True iff one record's original external neighbor token is
    contained in (in particular equal to) the other record's selected
    span: the two edits interact because each can remove the other's
    local evidence context.  Tokens are exact tokenizer units, so
    containment of a whole neighbor token in a whole span is the exact
    original interval relation - for multiword spans both external
    neighbor tokens of the adjacent span are proper subsets, and exact
    whole-span equality would miss the edge.  It is never a substring
    relation, and protected/barrier plus overlap/stale validation stay
    in the actual accept checks."""
    a_span = (a.start, a.end)
    b_span = (b.start, b.end)
    def contained(span: tuple[int, int], bounds: tuple[int, int] | None) -> bool:
        return bounds is not None and span[0] <= bounds[0] and bounds[1] <= span[1]

    return (
        contained(a_span, b.left_bounds)
        or contained(a_span, b.right_bounds)
        or contained(b_span, a.left_bounds)
        or contained(b_span, a.right_bounds)
    )


def _components(indices: Sequence[int], records: Sequence[ComposedRecord]) -> list[list[int]]:
    """The connected components of the interaction graph restricted to
    ``indices``, in deterministic order (ascending seed)."""
    remaining = set(indices)
    components: list[list[int]] = []
    while remaining:
        seed = min(remaining)
        component = [seed]
        remaining.discard(seed)
        frontier = [seed]
        while frontier:
            index = frontier.pop()
            for other in sorted(remaining):
                if _interacts(records[index], records[other]):
                    component.append(other)
                    remaining.discard(other)
                    frontier.append(other)
        components.append(component)
    return components


def _revalidate(
    original: str,
    record: ComposedRecord,
    others: Sequence[ComposedRecord],
    corpus: Corpus,
    intervals: Sequence[Interval],
    *,
    post_llm_verification: bool = True,
    protection: ProtectionPolicy = DEFAULT_PROTECTION_POLICY,
    domain_recheck: Callable[
        [ComposedRecord, str, Sequence[Interval], int, int], tuple[str, ...]
    ]
    | None = None,
) -> bool:
    """Re-run the actual acceptance checks for one record on the
    validation view - the original with the exact ``others`` edits
    composed - with the record's span rebased arithmetically by the
    exact original edits (never substring search) and the EXTERNAL
    neighbors re-derived as the exact actual tokens of the view
    adjacent to the whole rebased span.  A changed neighbor therefore
    re-enters the local evidence under its actual full token key (a
    prefix of the original slice is not an unchanged token), and a
    protected interval between the derived neighbor and the span still
    bars the adjacency through the actual accept barrier check.
    With ``exact_span_patch_integrity`` off (order 048-a, R6) the
    rebased span is proved only by the basic in-range geometry; the
    exact-slice equality and actual-token identity proofs are skipped
    and the neighbors keep the record's original keys with the same
    exact arithmetic rebasing (raw evidence, no token re-derivation).

    ``domain_recheck`` (order 054-a, R1) receives the record's IMMUTABLE
    identity first, then the validation view, the view's protected
    intervals and the record's exact REBASED slice: the route dispatch
    keys off the record itself, never a coordinate lookup - once an
    earlier length-changing edit is composed, the rebased bounds
    differ from the record's original ones and a coordinate search
    would match the wrong record or stop iterating.
    """
    others_edits = [(item.start, item.end, item.replacement) for item in others]
    view, view_intervals = _compose_view(original, others_edits, intervals)
    shift = _shift(others_edits, record.start)
    start = record.start + shift
    end = record.end + shift
    if not 0 <= start < end <= len(view):
        # The rebased span is out of range (order 027-a, requirement 6):
        # the whole optional pass must abstain to the completed original.
        raise ComposedMappingError("validation mapping cannot be proved")
    if protection.exact_span_patch_integrity:
        if view[start:end] != record.text:
            # The prospective mapping for this record cannot be proved
            # (order 027-a, requirement 6): the whole optional pass must
            # abstain to the completed original.
            raise ComposedMappingError("validation mapping cannot be proved")
        tokens = tokenize(view, view_intervals)
        token_index = next(
            (i for i, token in enumerate(tokens) if token.start == start), None
        )
        if token_index is None:
            raise ComposedMappingError("validation mapping cannot be proved")
        left_token: Token | None = tokens[token_index - 1] if token_index else None
        right_token: Token | None = next(
            (token for token in tokens[token_index + 1 :] if token.start >= end),
            None,
        )
        left = left_token.key if left_token is not None else None
        right = right_token.key if right_token is not None else None
        left_bounds = (
            (left_token.start, left_token.end) if left_token is not None else None
        )
        right_bounds = (
            (right_token.start, right_token.end) if right_token is not None else None
        )
    else:
        # Integrity off (order 048-a, R6): the rebased span is taken at
        # face value; neighbors keep the record's original keys with the
        # same exact arithmetic rebasing (raw evidence, no token
        # re-derivation proof).
        left = record.left
        right = record.right
        left_bounds = (
            (
                record.left_bounds[0]
                + _shift(others_edits, record.left_bounds[0]),
                record.left_bounds[1]
                + _shift(others_edits, record.left_bounds[1]),
            )
            if record.left_bounds is not None
            else None
        )
        right_bounds = (
            (
                record.right_bounds[0]
                + _shift(others_edits, record.right_bounds[0]),
                record.right_bounds[1]
                + _shift(others_edits, record.right_bounds[1]),
            )
            if record.right_bounds is not None
            else None
        )
    decision = accept(
        view,
        Candidate(start, end, record.text, 0.0, {}),
        Proposal(False, record.replacement, False),
        corpus,
        view_intervals,
        left=left,
        right=right,
        left_bounds=left_bounds,
        right_bounds=right_bounds,
        post_llm_verification=post_llm_verification,
        protection=protection,
    )
    if not decision.accepted:
        return False
    # The demonstrated recheck after interacting edits (order 051-a,
    # R2): a domain-route edit whose bounded options were positively
    # derived at detection time must still be positively supported by
    # the composed view - the route re-derives the options for the
    # exact rebased slice (a bounded lookup, never a generative pass)
    # and the accepted replacement must remain among them; otherwise
    # the record is rejected with its interacting group and the group
    # is rebuilt from the immutable original.  A non-domain edit (or a
    # domain edit without the recheck hook) keeps the historical
    # behavior exactly.
    if record.domain_options is not None and domain_recheck is not None:
        # Order 054-a, R1: the hook receives the record's immutable
        # identity plus the exact rebased slice of the composed view.
        return record.replacement in domain_recheck(
            record, view, view_intervals, start, end
        )
    return True


def validate_composed(
    original: str,
    records: Sequence[ComposedRecord],
    corpus: Corpus,
    intervals: Sequence[Interval],
    *,
    post_llm_verification: bool = True,
    protection: ProtectionPolicy = DEFAULT_PROTECTION_POLICY,
    domain_recheck: Callable[
        [ComposedRecord, str, Sequence[Interval], int, int], tuple[str, ...]
    ]
    | None = None,
) -> frozenset[int]:
    """Return the indices of the records that survive composed-result
    validation (order 027-a, requirements 3-5).

    Every interacting conflict group - the connected component of
    edits whose spans are each other's original external neighbor
    tokens - is validated as a group against the prospective
    composition: each member is re-validated with the actual accept
    checks on the original with all other surviving edits composed,
    its coordinates rebased arithmetically by the exact original edits
    (requirement 4) and its external neighbors re-derived as the exact
    actual tokens of the validation view.  A member whose positive
    local support depended on a neighbor token that another surviving
    edit replaces is rejected with the group, and a group is rejected
    as a whole when any member is not positively supported by the
    composed result - no winner is chosen and the group is rebuilt
    from the original.  Independently supported records - including
    compatible edits in one answer - survive.  The set is recomputed
    to a finite fixed point: each pass either accepts the current set
    or removes a whole conflicting group, so the iteration is
    deterministic and bounded.  The corpus is only queried through the
    real read-only interface, so a known technical/budget failure
    propagates for the caller's late abort path (requirement 8).
    If any record's validation mapping cannot be proved - rebased span
    out of range, exact original slice mismatch, or no actual token at
    the rebased span - ComposedMappingError propagates instead: the
    caller must abstain the WHOLE optional pass to the conservatively
    completed original with the accurate actual review calls/usage and
    final false dispositions (requirement 6), which is distinct from
    the ordinary rejection of one unsupported conflict group.

    ``post_llm_verification`` (order 046-a; default false since the
    binding owner direction under order 050-a) propagates to
    every revalidation: with true the current strict composed conflict
    rejection and late evidence-failure semantics are unchanged; with
    explicit false the composed stage skips ONLY the corpus linguistic
    vetoes while retaining ALL mapping/rebasing/stale-neighbor/barrier/
    protection/whole-token proof and the combined exact patch
    validation (this function is never skipped).

    ``protection`` (order 048-a, R5/R6) propagates to every
    revalidation: ``unicode_grapheme_safety`` gates the replacement
    grapheme guard inside accept, and
    ``exact_span_patch_integrity`` gates the rebased exact-slice /
    actual-token mapping proof (the in-range geometry, the conflict
    grouping, the barriers and the corpus stage governed by
    ``post_llm_verification`` always remain).
    """
    current = list(range(len(records)))
    while True:
        surviving: list[int] = []
        for component in _components(current, records):
            intact = True
            for index in component:
                others = [records[i] for i in current if i != index]
                if not _revalidate(
                    original,
                    records[index],
                    others,
                    corpus,
                    intervals,
                    post_llm_verification=post_llm_verification,
                    protection=protection,
                    domain_recheck=domain_recheck,
                ):
                    intact = False
                    break
            if intact:
                surviving.extend(component)
        if len(surviving) == len(current):
            return frozenset(current)
        current = surviving

"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE. Optional
delivered-answer Markdown marking (order 053-a).

Pure, stdlib-only support for the owner-approved opt-in display mode:
when the optional [display] switch is on, the DELIVERED assistant
answer may carry standard Markdown emphasis around the exact repair
spans - italic for detection-only spans, bold for accepted edit
spans, bold italic where the two overlap - so a stock Markdown
renderer (e.g. the stock Codex client) shows the repair activity
without any special terminal client.

Hard boundaries (order 053-a, R1/R2):

* the unformatted repaired answer and its original-offset proof stay
  distinct from the display: this module NEVER re-renders, re-parses
  or reflows the source Markdown; it only inserts emphasis delimiter
  runs around proven delivered-coordinate intervals;
* input coordinates are the ACTUAL detector spans in ORIGINAL
  code-point coordinates (pre-selection-truncation pool) plus the
  accepted edit map from the built repair-details object; mapping to
  delivered coordinates uses only the accepted edits' exact length
  changes;
* a span whose delimiter insertion is ambiguous at Markdown
  boundaries (adjacent existing delimiters, delimiters or line breaks
  inside the span, whitespace at an edge) or whose region cannot be
  mapped cleanly over an accepted edit is SKIPPED (left unmarked);
  when nothing qualifies the text is returned unchanged;
* plain text, protected structures, existing Markdown meaning,
  graphemes and whitespace are preserved: marked text is the exact
  pre-format delivered text plus delimiter insertions at proven
  boundaries only; a style-only change never counts as a linguistic
  edit (the caller keeps the actual-edit flag on the pre-format
  comparison).

No transport, no corpus access, no model call and no mutation of
request state.
"""

from __future__ import annotations

from collections.abc import Sequence

from repair_details import MAX_DETAILS_BYTES

#: Explicit coordinate-basis field added to the llm_language_repair
#: object ONLY for marked responses: the repaired_* coordinates refer
#: to the exact pre-format delivered text (the unformatted repaired
#: answer, reconstructable as original_text plus the edits), while the
#: delivered answer additionally carries the documented delimiter
#: insertions.
COORDINATE_BASIS_FIELD = "coordinate_basis"
COORDINATE_BASIS_PRE_FORMAT = "pre_format_delivered"

#: Emphasis delimiter characters; adjacency to any of these in the
#: surrounding delivered text makes an insertion ambiguous.
_BOUNDARY_DELIMITERS = frozenset("*_`\\")

#: First/last characters of a span's own text that make a delimiter
#: insertion at that edge ambiguous (whitespace, delimiters, escape,
#: link/autolink markers, image marker) or that cannot be marked.
_EDGE_CHARS = frozenset("*_`\\[]<>! \t\n\r\x0b\x0c")

#: Any occurrence of these inside the span text means the region
#: already participates in emphasis/code/link/autolink/escape
#: parsing; marking it could change parsing beyond the intended
#: style, so the span is skipped.
_INSIDE_CHARS = frozenset("*_`\\[]<>")

_STYLE_BOTH = "***"
_STYLE_BOLD = "**"
_STYLE_ITALIC = "*"

#: One accepted edit as rendered by the built details object:
#: (original_start, original_end, delivered_start, delivered_end,
#: replacement length).
_Edit = tuple[int, int, int, int, int]


def _rendered_edits(edits: object) -> list[_Edit] | None:
    """The accepted edit map from a COMPLETE built details object, or
    None when the object is not the complete ledger (including any
    unavailable object): the marking never runs without the bounded
    proof."""
    if not isinstance(edits, list):
        return None
    rendered: list[_Edit] = []
    for item in edits:
        if not isinstance(item, dict):
            return None
        start = item.get("original_start")
        end = item.get("original_end")
        rstart = item.get("repaired_start")
        rend = item.get("repaired_end")
        replacement = item.get("replacement")
        if (
            type(start) is not int
            or type(end) is not int
            or type(rstart) is not int
            or type(rend) is not int
            or type(replacement) is not str
            or isinstance(start, bool)
            or isinstance(end, bool)
            or isinstance(rstart, bool)
            or isinstance(rend, bool)
        ):
            return None
        rendered.append((start, end, rstart, rend, len(replacement)))
    rendered.sort(key=lambda item: (item[0], item[1]))
    return rendered


def _delivered_span(
    start: int,
    end: int,
    edits: list[_Edit],
) -> tuple[int, int] | None:
    """Map one ORIGINAL coordinate span into delivered coordinates
    using ONLY the accepted edits' exact length changes.

    Clean when the span is disjoint from every accepted edit or fully
    contains an edit; None when the span partially overlaps an edit
    (or sits inside a replaced region): its delivered image is not
    provable and the span is skipped."""
    if not 0 <= start < end:
        return None
    shift_start = 0
    shift_end = 0
    for ost, oen, _rst, _ren, rlen in edits:
        delta = rlen - (oen - ost)
        if oen <= start:
            shift_start += delta
            shift_end += delta
            continue
        if ost >= end:
            # Sorted, disjoint edits: everything after is after too.
            break
        if ost >= start and oen <= end:
            # Fully contained edit: only the delivered end moves.
            shift_end += delta
            continue
        return None
    return start + shift_start, end + shift_end


def _edge_safe(
    text: str,
    start: int,
    end: int,
    length: int,
) -> bool:
    """Conservative boundary guards for one delivered-coordinate
    interval: the span's own edge characters, its interior markers and
    the immediately surrounding characters must keep the delimiter
    insertion unambiguous."""
    span = text[start:end]
    if not span:
        return False
    if span[0] in _EDGE_CHARS or span[-1] in _EDGE_CHARS:
        return False
    if "\n" in span or "\r" in span:
        return False
    for ch in span:
        if ch in _INSIDE_CHARS:
            return False
    if start > 0 and text[start - 1] in _BOUNDARY_DELIMITERS:
        return False
    return not (end < length and text[end] in _BOUNDARY_DELIMITERS)


def mark(
    delivered: str,
    detection_spans: Sequence[tuple[int, int]],
    rendered_edits: object,
) -> str | None:
    """Mark qualifying exact prose spans in the pre-format delivered
    answer, or None when nothing may be marked.

    ``delivered`` is the exact pre-format repaired answer (the text
    the built details ledger proves); ``detection_spans`` are the
    ACTUAL detector spans in ORIGINAL coordinates (pre-selection-
    truncation pool); ``rendered_edits`` is the complete built
    details object's edit list.  Returns the delivered text with
    ``*``/``**``/``***`` delimiter runs inserted around the maximal
    styled intervals - italic for detection-only coverage, bold for
    accepted-edit coverage, bold italic for overlap - or None when the
    edit map is not the complete ledger or no span survives the
    conservative guards (the caller then delivers the unmarked
    answer)."""
    if not isinstance(delivered, str) or not delivered:
        return None
    edits = _rendered_edits(rendered_edits)
    if edits is None:
        return None
    if not detection_spans and not edits:
        return None
    length = len(delivered)
    # Delivered-coordinate coverage: detection spans mapped cleanly,
    # plus the accepted edits' exact delivered intervals.
    detection: list[tuple[int, int]] = []
    for span in detection_spans:
        if (
            len(span) != 2
            or type(span[0]) is not int
            or type(span[1]) is not int
            or isinstance(span[0], bool)
            or isinstance(span[1], bool)
        ):
            return None
        mapped = _delivered_span(span[0], span[1], edits)
        if mapped is not None and 0 <= mapped[0] < mapped[1] <= length:
            detection.append(mapped)
    edit_spans: list[tuple[int, int]] = [
        (rstart, rend) for _ost, _oen, rstart, rend, _rl in edits
        if 0 <= rstart < rend <= length
    ]
    if not detection and not edit_spans:
        return None
    # Maximal intervals by exact (in_detection, in_edit) membership.
    points = {0, length}
    for start, end in [*detection, *edit_spans]:
        points.add(start)
        points.add(end)
    ordered = sorted(points)
    intervals: list[tuple[int, int, bool, bool]] = []
    for i in range(len(ordered) - 1):
        a, b = ordered[i], ordered[i + 1]
        if a >= b:
            continue
        in_d = any(d0 <= a and b <= d1 for d0, d1 in detection)
        in_e = any(e0 <= a and b <= e1 for e0, e1 in edit_spans)
        if not (in_d or in_e):
            continue
        if (
            intervals
            and intervals[-1][1] == a
            and intervals[-1][2] == in_d
            and intervals[-1][3] == in_e
        ):
            # Same membership AND directly adjacent: extend.  A gap
            # between styled regions is preserved exactly (never
            # marked), so a re-occurring membership after a gap starts
            # a new interval.
            intervals[-1] = (intervals[-1][0], b, in_d, in_e)
        else:
            intervals.append((a, b, in_d, in_e))
    # Conservative per-interval guards; a failing interval is skipped
    # (left unmarked), never a whole-answer failure.
    kept: list[tuple[int, int, str]] = []
    for start, end, in_d, in_e in intervals:
        if not _edge_safe(delivered, start, end, length):
            continue
        if in_d and in_e:
            style = _STYLE_BOTH
        elif in_e:
            style = _STYLE_BOLD
        else:
            style = _STYLE_ITALIC
        kept.append((start, end, style))
    # Abutting DIFFERENTLY styled intervals would concatenate closing
    # and opening delimiter runs (4-5 asterisks) at the shared
    # boundary: that parse is not proved for every stock renderer, so
    # both intervals are skipped conservatively (left unmarked); the
    # exact boundary text is preserved.
    kept = [
        item
        for i, item in enumerate(kept)
        if not (
            (i > 0 and kept[i - 1][1] == item[0])
            or (i + 1 < len(kept) and kept[i + 1][0] == item[1])
        )
    ]
    if not kept:
        return None
    # Insert right-to-left so earlier coordinates stay valid; the
    # source text outside the inserted runs is byte-for-byte
    # preserved.
    out = delivered
    for start, end, style in sorted(kept, key=lambda item: item[0], reverse=True):
        out = out[:start] + style + out[start:end] + style + out[end:]
    return out


def with_coordinate_basis(
    details: dict[str, object],
    marked: bool,
) -> dict[str, object]:
    """The explicit coordinate-basis metadata for a marked response
    (order 053-a, R3): a copy of the complete built details object
    plus the basis field stating that the repaired_* coordinates refer
    to the exact pre-format delivered text.  Unmarked responses keep
    the object byte-identical (no field added).  The caller re-checks
    the bounded worst-case serialized size of the returned object
    before delivering; over the cap it fails closed to the unmarked
    answer with the unmodified object."""
    if not marked:
        return details
    extended = dict(details)
    extended[COORDINATE_BASIS_FIELD] = COORDINATE_BASIS_PRE_FORMAT
    return extended


__all__ = [
    "COORDINATE_BASIS_FIELD",
    "COORDINATE_BASIS_PRE_FORMAT",
    "MAX_DETAILS_BYTES",
    "mark",
    "with_coordinate_basis",
]

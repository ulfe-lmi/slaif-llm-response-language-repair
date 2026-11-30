r"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE. Residual protection.

The runnable proxy's residual semantic policy reuses the established frozen
research residual recognizers (008-c structural policy v2 classes: url,
path, relative-path, shell, env-var, identifier, upper-identifier, number,
tex-paren, tex-bracket, tex-env, bare-json, config, xml-fragment) from
``research.curated.prose_boundary``.  The frozen module is never modified:
its pure recognizers and compiled constants are re-run here so each class
can be gated by its own ``[protection]`` switch (order 048-a, R2) BEFORE
the protected-interval union.  With every switch true the produced span
list - class, coordinates and order - is identical to the frozen
``residual_spans`` output.

These recognizers refine the prose spans Pandoc has already granted as
structurally safe (order 013-a, requirement 7).  They are not an alternate
structural parser and never replace the mandatory Pandoc parse.

Bounded proxy-side addition: the frozen research policy protects an
unterminated ``\(``/``\[`` opener only when the remainder looks math-like.
An opener with no closing sequence anywhere later is still unproved math,
so ``_unterminated_tex_spans`` conservatively protects from the opener to
the end of its line.  The two malformed-opener rules are separately
switchable (``unterminated_tex_parentheses`` /
``unterminated_tex_brackets``) and independent of the closed-delimiter
rules, so disabling one never retains the other through the inherited
helper.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from protected import Interval
from protection_policy import DEFAULT_PROTECTION_POLICY, ProtectionPolicy

try:  # pragma: no cover - path bootstrap is environment dependent
    from research.curated.prose_boundary import (
        RE_ENV_BARE,
        RE_ENV_BRACED,
        RE_FLAG,
        RE_IDENT,
        RE_NUMBER,
        RE_PATH,
        RE_REL_PATH,
        RE_SHELL_LINE,
        RE_UPPER,
        RE_URL,
        _config_spans,
        _env_name_ok,
        _json_spans,
        _tex_spans,
        _xml_fragment_spans,
        TEX_SPAN_LIMITS,
    )
except ModuleNotFoundError:  # pragma: no cover
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from research.curated.prose_boundary import (
        RE_ENV_BARE,
        RE_ENV_BRACED,
        RE_FLAG,
        RE_IDENT,
        RE_NUMBER,
        RE_PATH,
        RE_REL_PATH,
        RE_SHELL_LINE,
        RE_UPPER,
        RE_URL,
        _config_spans,
        _env_name_ok,
        _json_spans,
        _tex_spans,
        _xml_fragment_spans,
        TEX_SPAN_LIMITS,
    )


def _merge(intervals: list[Interval]) -> list[Interval]:
    if not intervals:
        return []
    ordered = sorted(intervals)
    merged: list[Interval] = [ordered[0]]
    for current in ordered[1:]:
        previous = merged[-1]
        if current.start <= previous.end:
            merged[-1] = Interval(
                previous.start,
                max(previous.end, current.end),
                previous.reason + "+" + current.reason,
            )
        else:
            merged.append(current)
    return merged


def _tex_span_is_closed(
    text: str, cls: str, start: int, end: int
) -> bool:
    """Classify an emitted tex span as closed vs. the frozen malformed-opener
    fallback, re-deriving the frozen branch conditions exactly.

    The frozen ``_tex_spans`` emits a malformed-opener fallback under the same
    ``tex-paren`` / ``tex-bracket`` class when the closer is missing, the
    closed span crosses a newline (paren only), or the closed span exceeds
    its limit (the remaining closed-limit fallback); the fallback reaches the
    end of the text when the tail still looks math-like.  The first closer
    found after the opener re-selects the frozen branch unambiguously: a
    closed span ends exactly at that closer and satisfies the frozen
    line/length limits (bracket has no newline limit), everything else is the
    unterminated fallback.  ``tex-env`` spans carry only their class gate;
    the env recognizer has no separate malformed-opener rule.
    """
    BS = chr(92)  # backslash; explicit to keep this source escape-free
    if cls == "tex-paren":
        close = text.find(BS + ")", start + 2)
        return (
            close != -1
            and (close + 2) == end
            and "\n" not in text[start:close + 2]
            and len(text[start:close + 2]) <= TEX_SPAN_LIMITS["paren"]
        )
    close = text.find(BS + "]", start + 2)
    return (
        close != -1
        and (close + 2) == end
        and len(text[start:close + 2]) <= TEX_SPAN_LIMITS["bracket"]
    )


def _gated_residual_spans(
    text: str, policy: ProtectionPolicy
) -> list[tuple[str, int, int]]:
    """The frozen ``residual_spans`` span list with each class gated by
    its own switch (order 048-a, R2), in the exact frozen emission order.

    Turning one key off drops ONLY that recognizer's spans before the
    union: a span another enabled rule still protects is untouched, and
    the legacy shared ``shell`` reason label is split into independently
    controllable command lines (``shell_commands``) and standalone flag
    tokens (``shell_flags``, a ``--long`` flag keeps its value token,
    mirroring the frozen extension logic).  With all keys true the
    returned list is byte-identical to the frozen recognizer output.
    """
    spans: list[tuple[str, int, int]] = []
    if policy.urls:
        for m in RE_URL.finditer(text):
            spans.append(("url", m.start(), m.end()))
    if policy.paths:
        for m in RE_PATH.finditer(text):
            spans.append(("path", m.start(), m.end()))
    if policy.relative_paths:
        for m in RE_REL_PATH.finditer(text):
            spans.append(("relative-path", m.start(), m.end()))
    if policy.shell_commands:
        for m in RE_SHELL_LINE.finditer(text):
            spans.append(("shell", m.start(), m.end()))
    if policy.shell_flags:
        for m in RE_FLAG.finditer(text):
            s, e = m.start(), m.end()
            if text.startswith("--", s) and e < len(text) and text[e] == " ":
                m2 = re.match(r"\s+(\S+)", text[e:])
                if m2 and not m2.group(1).startswith("-"):
                    e = e + m2.end()
            spans.append(("shell", s, e))
    if policy.environment_variables:
        for m in RE_ENV_BRACED.finditer(text):
            spans.append(("env-var", m.start(), m.end()))
        for m in RE_ENV_BARE.finditer(text):
            name = m.group(0)[1:]
            if _env_name_ok(name):
                spans.append(("env-var", m.start(), m.end()))
    if policy.identifiers:
        for m in RE_IDENT.finditer(text):
            spans.append(("identifier", m.start(), m.end()))
    if policy.uppercase_identifiers:
        for m in RE_UPPER.finditer(text):
            spans.append(("upper-identifier", m.start(), m.end()))
    if policy.numbers_and_units:
        for m in RE_NUMBER.finditer(text):
            spans.append(("number", m.start(), m.end()))
    if (
        policy.tex_parentheses
        or policy.unterminated_tex_parentheses
        or policy.tex_brackets
        or policy.unterminated_tex_brackets
        or policy.tex_environments
    ):
        for cls, start, end in _tex_spans(text):
            if cls == "tex-env":
                if policy.tex_environments:
                    spans.append((cls, start, end))
                continue
            closed = _tex_span_is_closed(text, cls, start, end)
            if cls == "tex-paren":
                keep = (closed and policy.tex_parentheses) or (
                    (not closed) and policy.unterminated_tex_parentheses
                )
            else:
                keep = (closed and policy.tex_brackets) or (
                    (not closed) and policy.unterminated_tex_brackets
                )
            if keep:
                spans.append((cls, start, end))
    if policy.json_fragments:
        for s, e in _json_spans(text):
            spans.append(("bare-json", s, e))
    if policy.config_fragments:
        for s, e in _config_spans(text):
            spans.append(("config", s, e))
    if policy.xml_fragments:
        for s, e in _xml_fragment_spans(text):
            spans.append(("xml-fragment", s, e))
    return spans


def residual_intervals(
    text: str,
    tool_arguments: tuple[str, ...] = (),
    policy: ProtectionPolicy = DEFAULT_PROTECTION_POLICY,
) -> list[Interval]:
    """Whole-text residual matches: switch-gated research classes, the
    switch-gated bounded proxy unterminated-Tex addition, and tool
    arguments (always protected; there is no dormant tool_argument
    switch - the runnable proxy does not use it as a policy input)."""
    spans = _gated_residual_spans(text, policy)
    spans.extend(_unterminated_tex_spans(text, policy))
    intervals = [Interval(start, end, cls) for cls, start, end in spans]
    for argument in tool_arguments:
        if not argument:
            continue
        start = 0
        while True:
            start = text.find(argument, start)
            if start < 0:
                break
            intervals.append(Interval(start, start + len(argument), "tool-argument"))
            start += 1
    return _merge(intervals)


def _unterminated_tex_spans(
    text: str, policy: ProtectionPolicy = DEFAULT_PROTECTION_POLICY
) -> list[tuple[str, int, int]]:
    """Conservative proxy addition: unterminated ``\\(``/``\\[`` openers.

    For each opener with no closing sequence anywhere later in the text,
    the remainder of the opener's line is unproved (the closing delimiter
    may simply be missing), so protect from the opener to the end of the
    line.  Each delimiter is gated by its OWN switch
    (``unterminated_tex_parentheses`` / ``unterminated_tex_brackets``),
    independently of the closed-delimiter rules; a disabled malformed-
    opener rule is never retained through the inherited helper.  The
    frozen research module is not modified.
    """
    BS = chr(92)  # backslash; explicit to keep this source escape-free
    entries = []
    if policy.unterminated_tex_parentheses:
        entries.append(("tex-unterm-paren", "(", ")"))
    if policy.unterminated_tex_brackets:
        entries.append(("tex-unterm-bracket", "[", "]"))
    spans: list[tuple[str, int, int]] = []
    for cls, open_char, close_char in entries:
        open_seq = BS + open_char
        close_seq = BS + close_char
        start = 0
        while True:
            pos = text.find(open_seq, start)
            if pos < 0:
                break
            start = pos + 2
            if text.find(close_seq, pos + 2) != -1:
                continue
            line_end = text.find("\n", pos)
            spans.append((cls, pos, len(text) if line_end < 0 else line_end))
    return spans

"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE. Protection.

The runnable proxy's structural protection is mandatory Pandoc parsing
(pinned binary, explicit reader profile, validated original coordinates)
plus the established pure residual semantic policy
(``protection_residuals`` / research 008-c residual classes).

Fail closed: there is no regex-only structural fallback.  A missing
binary, a wrong version, a parse failure, a timeout, a malformed AST or an
unprovable global mapping raises ``PandocStartupError``; the caller
(``RepairEngine.repair``) must then return the exact completed original
with zero review calls (order 013-a, requirements 6 and 12).
"""

from __future__ import annotations

from dataclasses import dataclass

from protection_policy import DEFAULT_PROTECTION_POLICY, ProtectionPolicy


@dataclass(frozen=True, order=True)
class Interval:
    start: int
    end: int
    reason: str


def protected_intervals(
    text: str,
    tool_arguments: tuple[str, ...] = (),
    policy: ProtectionPolicy = DEFAULT_PROTECTION_POLICY,
) -> list[Interval]:
    """Protected intervals for one completed answer (code-point offsets).

    Mandatory Pandoc structural parse; conservative residual refinement of
    the granted prose.  Raises ``PandocStartupError`` (never returns a
    regex-only result) when the structural parse or mapping cannot be
    proved.

    The optional ``policy`` (order 048-a) gates its own rules exactly as
    in the engine: with ``pandoc_parsing`` false the spec is never
    resolved or run and the whole original is the candidate text, with
    the still-enabled residual recognizers subtracted downstream.
    """
    from pandoc_protection import (
        PandocStartupError,
        compose_protection,
        protect_with_pandoc,
        resolve_pandoc_spec,
    )

    if policy.pandoc_parsing:
        spec = resolve_pandoc_spec()
        outcome = protect_with_pandoc(spec, text, policy)
    else:
        outcome = protect_with_pandoc(None, text, policy)
    if not outcome.ok:
        raise PandocStartupError(outcome.reason or "PANDOC_PROTECTION", outcome.detail)
    return compose_protection(text, outcome, tool_arguments, policy)


def is_protected(start: int, end: int, intervals: list[Interval]) -> bool:
    return any(start < item.end and end > item.start for item in intervals)

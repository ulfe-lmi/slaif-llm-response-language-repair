r"""Immutable protection and repair switches (order 048-a).

One small frozen options dataclass carrying the 25 owner-selected strict
startup booleans - ``[repair] enabled`` plus the 24 ``[protection]``
content/validation rules.  Every key ships and defaults ``true``: an
absent section or key in older external configurations, or in direct
caller construction, keeps the accepted all-guarantees behavior.

The selected file is the SAME selected ``repair-proxy.toml`` used by
:mod:`review_policy` (explicit selection, then ``CONCEPT_CONFIG``, then
ONLY the shipped adjacent file), loaded ONCE before any listener, model
or corpus work into this immutable per-instance snapshot.  The SAME
effective snapshot governs all relevant runtime phases (parsing,
mapping, grants, detection, batch preparation, individual and composed
acceptance, final application).  There is no hot reload, no
environment counterpart, no templating and no permissive unknown-key
fallback: unknown sections/keys and every non-boolean value refuse
startup with a fixed content-free label, never echoing the value.

``[repair]`` and ``[protection]`` are sibling sections of the same
document as ``[review]``; the review parser accepts (but does not read)
these two sections and vice versa.  The optional ``[gams]`` section
(order 049-a), the optional ``[display]`` section (order 053-a) and
the optional ``[coleslaw]`` section (order 050-a) are accepted but
never read here (their loaders own them).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

from review_policy import (
    COLESLAW_SECTION,
    DISPLAY_SECTION,
    FOREIGN_SECTION,
    GAMS_SECTION,
    GRAMMAR_SECTION,
    load_config_document,
)

REPAIR_SECTION = "repair"
PROTECTION_SECTION = "protection"
REPAIR_ENABLED_KEY = "enabled"

#: The only sections this document may contain (order 048-a, plus the
#: optional [gams] sibling accepted but never read, order 049-a, and
#: the optional [display] sibling accepted but never read, order
#: 053-a, and the optional [coleslaw] sibling accepted but never
#: read, order 050-a): the review policy's own section, the gams,
#: display and coleslaw policy sections plus the two sections owned
#: here.
ALLOWED_SECTIONS: frozenset[str] = frozenset(
    {
        "review",
        GAMS_SECTION,
        DISPLAY_SECTION,
        COLESLAW_SECTION,
        GRAMMAR_SECTION,
        FOREIGN_SECTION,
        REPAIR_SECTION,
        PROTECTION_SECTION,
    }
)

#: The complete closed vocabulary of the 24 ``[protection]`` keys
#: (order 048-a, exact configuration contract), in shipped-file order.
PROTECTION_KEYS: tuple[str, ...] = (
    "urls",
    "paths",
    "relative_paths",
    "shell_commands",
    "shell_flags",
    "environment_variables",
    "identifiers",
    "uppercase_identifiers",
    "numbers_and_units",
    "tex_parentheses",
    "tex_brackets",
    "tex_environments",
    "unterminated_tex_parentheses",
    "unterminated_tex_brackets",
    "json_fragments",
    "config_fragments",
    "xml_fragments",
    "quoted_text",
    "html_element_contents",
    "blockquotes",
    "pandoc_parsing",
    "exact_source_mapping",
    "unicode_grapheme_safety",
    "exact_span_patch_integrity",
)
_PROTECTION_KEY_SET: frozenset[str] = frozenset(PROTECTION_KEYS)


class ProtectionPolicyError(ValueError):
    """Fixed content-free startup refusal for the protection/repair
    sections: a fixed reason label plus a detail that names only
    allowed (documented) section/key names and the expected
    constraint - never an unknown attacker-supplied name, the
    offending value, or any credential."""

    def __init__(self, reason: str, detail: str = "") -> None:
        super().__init__(reason if not detail else f"{reason}: {detail}")
        self.reason = reason
        self.detail = detail


def _fail(reason: str, detail: str = "") -> ProtectionPolicyError:
    return ProtectionPolicyError(reason, detail)


def _validate_protection_bool(section: str, key: str, value: Any) -> bool:
    # Exact TOML boolean (order 048-a): integers 0/1, strings, arrays,
    # tables and null-equivalents are refused - a truthy value is not
    # a boolean.
    if type(value) is not bool:
        raise _fail("wrong type", f"[{section}]{key} must be a boolean")
    return value


@dataclass(frozen=True)
class ProtectionPolicy:
    """The 25 immutable all-default-true protection/repair switches.

    ``repair_enabled`` (``[repair] enabled``) is the global optional
    repair bypass; the 24 ``[protection]`` keys gate their individual
    recognizers/proofs.  Every field defaults to ``True`` so older
    configs, the shipped file and direct constructor use retain the
    accepted all-guarantees behavior; an explicit ``false`` in the
    selected file is honored for that instance until a restart.
    """

    repair_enabled: bool = True
    urls: bool = True
    paths: bool = True
    relative_paths: bool = True
    shell_commands: bool = True
    shell_flags: bool = True
    environment_variables: bool = True
    identifiers: bool = True
    uppercase_identifiers: bool = True
    numbers_and_units: bool = True
    tex_parentheses: bool = True
    tex_brackets: bool = True
    tex_environments: bool = True
    unterminated_tex_parentheses: bool = True
    unterminated_tex_brackets: bool = True
    json_fragments: bool = True
    config_fragments: bool = True
    xml_fragments: bool = True
    quoted_text: bool = True
    html_element_contents: bool = True
    blockquotes: bool = True
    pandoc_parsing: bool = True
    exact_source_mapping: bool = True
    unicode_grapheme_safety: bool = True
    exact_span_patch_integrity: bool = True


DEFAULT_PROTECTION_POLICY = ProtectionPolicy()


def parse_protection_policy_document(document: Any) -> ProtectionPolicy:
    """Strictly parse one decoded TOML document into a ProtectionPolicy.

    Unknown top-level sections (anything but ``review``, ``gams``,
    ``coleslaw``, ``repair`` and ``protection``), unknown
    ``[repair]``/``[protection]`` keys and any
    non-boolean value fail with a fixed content-free label; absent
    sections/keys take the documented all-true defaults.  The ``[review]``
    table is accepted but never read here (the review loader owns it);
    never echoes an offending value.
    """
    if not isinstance(document, dict):
        raise _fail("malformed document", "top level must be a table")
    for key in document:
        if key not in ALLOWED_SECTIONS:
            # Fixed content-free detail: the unknown (attacker-supplied)
            # name is never echoed; only the allowed section names are.
            raise _fail(
                "unknown section",
                "only the review, display, gams, coleslaw, grammar,"
                " foreign, repair and protection tables are allowed",
            )
    values: dict[str, Any] = {}
    repair = document.get(REPAIR_SECTION)
    if repair is not None:
        if not isinstance(repair, dict):
            raise _fail("wrong type", f"[{REPAIR_SECTION}] must be a table")
        for key in repair:
            if key != REPAIR_ENABLED_KEY:
                raise _fail(
                    "unknown key",
                    f"[{REPAIR_SECTION}] accepts only the {REPAIR_ENABLED_KEY} key",
                )
        if REPAIR_ENABLED_KEY in repair:
            values["repair_enabled"] = _validate_protection_bool(
                REPAIR_SECTION, REPAIR_ENABLED_KEY, repair[REPAIR_ENABLED_KEY]
            )
    protection = document.get(PROTECTION_SECTION)
    if protection is not None:
        if not isinstance(protection, dict):
            raise _fail("wrong type", f"[{PROTECTION_SECTION}] must be a table")
        for key in protection:
            if key not in _PROTECTION_KEY_SET:
                raise _fail(
                    "unknown key",
                    f"[{PROTECTION_SECTION}] accepts only the documented "
                    "protection keys",
                )
        for key in PROTECTION_KEYS:
            if key in protection:
                values[key] = _validate_protection_bool(
                    PROTECTION_SECTION, key, protection[key]
                )
    return ProtectionPolicy(**values)


def load_protection_policy(
    explicit_path: str | os.PathLike | None = None,
    document: Any | None = None,
) -> ProtectionPolicy:
    """Load and strictly validate the selected protection/repair sections.

    ``document`` may carry the SAME already-decoded TOML table the
    review parser consumed at startup (order 048-a, R1: one decoded
    selected-file snapshot feeds both strict parsers); when omitted the
    selected file is decoded here with the identical discovery
    (``explicit_path`` wins, then ``CONCEPT_CONFIG``, then ONLY the
    shipped adjacent file).  A missing or unreadable file, malformed
    TOML, an unknown section/key or a non-boolean value fails with a
    fixed content-free label before any listener/model/corpus work when
    called at the normal entry point.  A selected file without the new
    sections yields the all default-true policy (older configs keep
    working unchanged).
    """
    if document is None:
        document = load_config_document(explicit_path)
    return parse_protection_policy_document(document)

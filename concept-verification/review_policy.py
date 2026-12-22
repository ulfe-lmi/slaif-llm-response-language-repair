"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE. Review policy.

Order 040-a: one focused, typed, immutable per-instance review policy for
the runnable proxy, loaded from the canonical operator-selected TOML file
before any listener, model or corpus work.

Discovery is deterministic and closed: an explicitly supplied path wins;
otherwise the environment variable ``CONCEPT_CONFIG`` (when set) is the
selected path; otherwise ONLY the shipped adjacent
``concept-verification/repair-proxy.toml`` is used.  There is no historical
or directory search and no hot reload.

The policy affects reviewer requests ONLY (selection allowance, batch
size, bounded context, prompt/output/request/response bounds, whole-exchange
timeout, the wire ``reasoning.effort`` and the post-LLM linguistic
verification switch).  It never touches main-request reasoning settings,
the main capture/intake/admission/delivery budgets, the fixed
exact-span/proposal/CPU-acceptance safety constraints or the analysis
eligibility gate.

The ``post_llm_verification`` switch (order 046-a) is an exact bool,
default false since the binding owner direction under order 050-a
(reversible explicit operator default - the owner directly ordered the
post-review verification off by default): with explicit true the strict
corpus-based linguistic approval runs unchanged; with the default false
ONLY the post-review corpus linguistic approval is skipped, at both the
individual and the composed stage, so a structurally safe local proposal
is accepted without corpus evidence under the fixed honest
``accepted-llm-proposal`` label.  Every
structural guard (exact original span, whole-token mapping, stale
neighbors, protected content, barriers, keep/wider/identity,
control/newline/grapheme/markup, lexical-unit shape and size) stays
mandatory, the detector keeps its corpus eligibility, and the flag is
never sent to the reviewer wire.

The active reviewer instruction (order 047-a) lives in a file, never
in active code: by default the shipped adjacent
``concept-verification/reviewer-prompt.txt``; a nonempty string
``[review] prompt_file`` selects an operator file (absolute, or
relative to the selected TOML file's directory).  The selected UTF-8
text is read once, strictly bounded by ``max_prompt_codepoints``, into
the immutable per-instance ``prompt_text`` snapshot before any
listener, model or corpus work.  A missing/unreadable/non-regular
file, invalid UTF-8, blank/whitespace-only or oversized content
refuses startup with a fixed content-free reason; there is no baked-in
instruction or fallback, and a later file change affects only a
restart or new instance.  The required batch-v1 JSON framing and every
strict response/structural check stay mandatory whatever the
instruction says.

The optional ``[gams]`` table (order 049-a) selects the isolated
single-target GaMS Chat Completions reviewer: ``enabled`` (exact bool,
default false), ``base_url`` (default empty) and ``model`` (default
empty).  Older files without the section stay disabled.  When enabled,
the base must be an explicit HTTP(S) URL ending ``/v1`` with no
userinfo, query or fragment, the model alias must be nonblank, and the
review policy's ``targets_per_call`` must be exactly 1; the credential
is the optional ``GAMS_API_KEY`` environment value only - never the
Qwen/profile/client key - and no reviewer instruction text is used.
Every refusal stays a fixed content-free label.

The optional ``[coleslaw]`` table (order 050-a) selects the optional
offline COLESLAW aggregate-evidence index: ``enabled`` (exact bool,
default false) and ``index_path`` (default empty).  Older files without
the section stay disabled and never consult an aggregate index.  When
enabled, the GaMS reviewer must be enabled as well (the index only
feeds the opt-in GaMS route: detection suspicion plus attested
alternatives for the ``moznosti`` array) and ``index_path`` must name
an explicit index file; the index is opened and schema-validated before
any bind with a clear startup failure on an incompatible or missing
file.  The statistics never change an answer by themselves: every
detection, acceptance and protection gate stays in force.  Every
refusal stays a fixed content-free label.

The optional ``[grammar]`` table (order 051-a, R2) selects the
demonstrated six-construction COLESLAW grammar route: ``enabled``
(exact bool, default false).  Older files without the section stay
disabled.  When enabled, the GaMS reviewer and the ``[coleslaw]`` index
must be enabled as well (the route reads only the index v2
lemma/POS/form/feature distributions and adjacent pattern frequencies,
and every option rides the opt-in GaMS ``moznosti`` array); the index
must be schema version 2, opened and validated before any bind.

The optional ``[foreign]`` table (order 051-a, R2) selects the
demonstrated spelling gate plus Hunspell/Apertium foreign-word route:
``enabled`` (exact bool, default false) and the explicit tool/data
paths (``hunspell_path``, ``hr_aff_path``, ``hr_dic_path``,
``sl_aff_path``, ``sl_dic_path``, ``apertium_bin_dir``,
``apertium_data_dir`` - all exact strings, blank allowed while
disabled).  When enabled, the GaMS reviewer and the ``[coleslaw]``
index must be enabled as well and every path must name an existing
regular file (or directory for the two ``*_dir`` keys) - a missing
resource is a clear startup failure, never a silent fallback, and an
operational tool failure at runtime preserves the original.  The tools
are never invoked through a shell: one bounded local subprocess per
isolated word with an argv array, a bounded stdout read and a hard
timeout.

``[review] review_max_concurrency`` (order 051-a, R4) is an exact
positive integer (default 1) bounding the process-wide number of
simultaneous external reviewer requests across ALL client requests and
ALL review routes; the default 1 keeps the historical strict
sequential behavior.  Slots are released on error and cancellation and
the deterministic application order of the decisions is preserved.

Failures are :class:`ReviewPolicyError` with fixed content-free diagnostic
labels: they name the offending section/key and the expected constraint,
never the offending value or any credential.
"""

from __future__ import annotations

import math
import os
import stat
import tomllib
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

# Canonical operator selection: explicit path > environment > shipped file.
REVIEW_CONFIG_ENV = "CONCEPT_CONFIG"
SHIPPED_CONFIG_NAME = "repair-proxy.toml"
SHIPPED_CONFIG_PATH = Path(__file__).resolve().parent / SHIPPED_CONFIG_NAME

#: Shipped default reviewer instruction file (order 047-a).  The active
#: reviewer instruction lives in this file (or an operator-selected
#: external file selected by ``[review] prompt_file``), never in active
#: code: a missing or invalid default file is a fixed startup error,
#: never a baked-in fallback.
SHIPPED_PROMPT_NAME = "reviewer-prompt.txt"
SHIPPED_PROMPT_PATH = Path(__file__).resolve().parent / SHIPPED_PROMPT_NAME

REVIEW_SECTION = "review"
DISPLAY_SECTION = "display"
GAMS_SECTION = "gams"

#: Sibling sections parsed by their own strict parsers (order 051-a):
#: ``[grammar]`` (the demonstrated grammar route) and ``[foreign]``
#: (the spelling gate plus Hunspell/Apertium foreign-word route).
GRAMMAR_SECTION = "grammar"
FOREIGN_SECTION = "foreign"

#: Sibling config sections owned by protection_policy (order 048-a):
#: ``[repair] enabled`` and the 24 ``[protection]`` switches.  The
#: review parser accepts (but never reads) them so the SAME selected
#: file carries both policies; the optional ``[gams]`` (order 049-a),
#: ``[coleslaw]`` (order 050-a), ``[grammar]`` and ``[foreign]``
#: (order 051-a) sections are parsed by their own strict parsers; any
#: other section still refuses startup.
FOREIGN_SECTIONS: frozenset[str] = frozenset(
    {
        "repair",
        "protection",
        DISPLAY_SECTION,
        GAMS_SECTION,
        "coleslaw",
        GRAMMAR_SECTION,
        FOREIGN_SECTION,
    }
)

GAMS_API_KEY_ENV = "GAMS_API_KEY"
GAMS_ENABLED_FIELD = "enabled"
GAMS_BASE_URL_FIELD = "base_url"
GAMS_MODEL_FIELD = "model"
GAMS_KNOWN_FIELDS: frozenset[str] = frozenset(
    {GAMS_ENABLED_FIELD, GAMS_BASE_URL_FIELD, GAMS_MODEL_FIELD}
)
DEFAULT_GAMS_ENABLED = False
DEFAULT_GAMS_BASE_URL = ""
DEFAULT_GAMS_MODEL = ""

COLESLAW_SECTION = "coleslaw"
COLESLAW_ENABLED_FIELD = "enabled"
COLESLAW_INDEX_PATH_FIELD = "index_path"
COLESLAW_KNOWN_FIELDS: frozenset[str] = frozenset(
    {COLESLAW_ENABLED_FIELD, COLESLAW_INDEX_PATH_FIELD}
)
DEFAULT_COLESLAW_ENABLED = False
DEFAULT_COLESLAW_INDEX_PATH = ""

GRAMMAR_ENABLED_FIELD = "enabled"
GRAMMAR_KNOWN_FIELDS: frozenset[str] = frozenset({GRAMMAR_ENABLED_FIELD})
DEFAULT_GRAMMAR_ENABLED = False

FOREIGN_ENABLED_FIELD = "enabled"
FOREIGN_HUNSPELL_FIELD = "hunspell_path"
FOREIGN_HR_AFF_FIELD = "hr_aff_path"
FOREIGN_HR_DIC_FIELD = "hr_dic_path"
FOREIGN_SL_AFF_FIELD = "sl_aff_path"
FOREIGN_SL_DIC_FIELD = "sl_dic_path"
FOREIGN_AP_BIN_FIELD = "apertium_bin_dir"
FOREIGN_AP_DATA_FIELD = "apertium_data_dir"
FOREIGN_KNOWN_FIELDS: frozenset[str] = frozenset(
    {
        FOREIGN_ENABLED_FIELD,
        FOREIGN_HUNSPELL_FIELD,
        FOREIGN_HR_AFF_FIELD,
        FOREIGN_HR_DIC_FIELD,
        FOREIGN_SL_AFF_FIELD,
        FOREIGN_SL_DIC_FIELD,
        FOREIGN_AP_BIN_FIELD,
        FOREIGN_AP_DATA_FIELD,
    }
)
DEFAULT_FOREIGN_ENABLED = False

#: Closed vocabulary of the exact ``[review]`` fields (order 040-a, R4).
INT_FIELDS: tuple[str, ...] = (
    "characters_per_call",
    "targets_per_call",
    "context_codepoints",
    "max_prompt_codepoints",
    "max_output_tokens",
    "max_request_bytes",
    "max_response_bytes",
    "review_max_concurrency",
)
TIMEOUT_FIELD = "timeout_seconds"
EFFORT_FIELD = "reasoning_effort"
POST_LLM_VERIFICATION_FIELD = "post_llm_verification"
PROMPT_FILE_FIELD = "prompt_file"
KNOWN_FIELDS: frozenset[str] = frozenset(INT_FIELDS) | {
    TIMEOUT_FIELD,
    EFFORT_FIELD,
    POST_LLM_VERIFICATION_FIELD,
    PROMPT_FILE_FIELD,
}

#: Complete standard reasoning-effort names (backend interpretation is
#: provider-dependent; the wire field is sent exactly as configured and is
#: never silently downgraded or omitted after rejection).
REASONING_EFFORTS: tuple[str, ...] = (
    "none",
    "minimal",
    "low",
    "medium",
    "high",
    "xhigh",
    "max",
)

#: Finite 32-bit unsigned bound for the byte caps carried in the owned
#: transport frame (order 040-a, R3/R4 clarification: the configured caps
#: reach the owned child/IPC framing and read limits).
MAX_TRANSPORT_CAP = 0xFFFF_FFFF

#: Documented defaults - the shipped adjacent file carries exactly these
#: values; absent keys in the selected file take them.  Order 045-a set
#: targets_per_call to 20 (was 4) and max_prompt_codepoints to 16384
#: (was 8192); owner steering 2026-11-30 (attributed, recorded under
#: order 046-a) then set the targets_per_call DEFAULT to 1 - one span
#: per review call so the model is not overloaded - while the field
#: stays operator-configurable.  Every other default and all fixed
#: safety bounds are unchanged.
DEFAULT_CHARACTERS_PER_CALL = 1024
DEFAULT_TARGETS_PER_CALL = 1
DEFAULT_CONTEXT_CODEPOINTS = 240
DEFAULT_MAX_PROMPT_CODEPOINTS = 16384
DEFAULT_MAX_OUTPUT_TOKENS = 1536
DEFAULT_MAX_REQUEST_BYTES = 32_768
DEFAULT_MAX_RESPONSE_BYTES = 32_768
DEFAULT_TIMEOUT_SECONDS = 15.0
DEFAULT_REASONING_EFFORT = "low"
# Owner direction under order 050-a (binding, D0): the shipped default
# is explicit false; operators opt back into strict corpus verification
# with explicit true.  No guard or acceptance logic changed.
DEFAULT_POST_LLM_VERIFICATION = False
#: Process-wide external reviewer concurrency (order 051-a, R4): the
#: shipped default 1 keeps the historical strictly-sequential
#: behavior; an operator setting 2 (for example for the Titan pool)
#: permits at most two simultaneous external reviewer requests across
#: all client requests and both review routes.
DEFAULT_REVIEW_MAX_CONCURRENCY = 1
#: Bounded subprocess limits for the opt-in foreign-word tools
#: (order 051-a, R2/R3): one isolated word per call, bounded stdout,
#: hard timeout - no shell, no argument list beyond the single word.
FOREIGN_TOOL_TIMEOUT_SECONDS = 10.0
FOREIGN_TOOL_MAX_OUTPUT_BYTES = 65_536


#: Bounded strict instruction-file load (order 047-a); the fixed
#: content-free labels are shared with the config refusals.  Defined
#: before the dataclass so the snapshot default factory can reference
#: them at class-creation time, and before DEFAULT_POLICY so a
#: genuinely missing shipped file fails with a clean
#: ReviewPolicyError during a fresh module import.
def _fail(label: str, detail: str) -> ReviewPolicyError:
    return ReviewPolicyError(label, detail)


def _read_instruction(path: Path, max_codepoints: int) -> str:
    """Strictly load one instruction file into text (order 047-a).

    The read is bounded by the configured prompt code-point limit
    (UTF-8 needs at most 4 bytes per code point, so at most
    ``max_codepoints * 4 + 2`` bytes are ever read: 4 bytes per code
    point, one permitted terminal LF, one overflow sentinel) and
    fails with a
    fixed content-free label - never echoing the file content or any
    credential: missing/unreadable, non-regular (including symlinks),
    invalid UTF-8, blank/whitespace-only or oversized content.  At
    most one terminal newline is stripped (the documented file
    convention: the trailing LF is file format, not instruction).
    """
    # 4 bytes per code point + one permitted terminal LF + one
    # overflow sentinel: exactly-max 4-byte content with its terminal
    # LF is valid, anything beyond it truncates to the cap and
    # refuses.
    limit = max_codepoints * 4 + 2
    try:
        st = os.lstat(path)
    except OSError:
        raise _fail(
            "prompt file missing or unreadable",
            "[review]prompt_file must be an existing readable file",
        ) from None
    if not stat.S_ISREG(st.st_mode):
        raise _fail(
            "prompt file not a regular file",
            "[review]prompt_file must name a regular file",
        ) from None
    try:
        with open(path, "rb") as handle:
            data = handle.read(limit)
    except OSError:
        raise _fail(
            "prompt file missing or unreadable",
            "[review]prompt_file must be an existing readable file",
        ) from None
    if len(data) == limit:
        raise _fail(
            "prompt file oversized",
            "[review]prompt_file must fit the configured prompt bound",
        ) from None
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise _fail(
            "prompt file invalid utf-8",
            "[review]prompt_file must be valid UTF-8 text",
        ) from None
    if text.endswith("\n"):
        # Documented terminal-newline convention: exactly one is part
        # of the file format, not of the instruction.
        text = text[:-1]
    if not text.strip():
        raise _fail(
            "prompt file blank",
            "[review]prompt_file must contain nonblank text",
        ) from None
    if len(text) > max_codepoints:
        raise _fail(
            "prompt file oversized",
            "[review]prompt_file must fit the configured prompt bound",
        ) from None
    return text


def _default_prompt_text() -> str:
    """The immutable default instruction snapshot (order 047-a): the
    shipped adjacent file, strictly loaded.  A missing or invalid
    shipped file is an error at policy construction - never a
    baked-in fallback."""
    return _read_instruction(
        SHIPPED_PROMPT_PATH, DEFAULT_MAX_PROMPT_CODEPOINTS
    )


class ReviewPolicyError(ValueError):
    """Clear startup failure of the selected review policy file.

    ``label`` is a fixed content-free diagnostic; ``detail`` names the
    offending section/key and the expected constraint - never the
    offending value and never any credential.
    """

    def __init__(self, label: str, detail: str) -> None:
        super().__init__(f"review config: {label} ({detail})")
        self.label = label
        self.detail = detail


@dataclass(frozen=True)
class ReviewPolicy:
    """One immutable per-instance review policy (order 040-a, R4).

    All numeric fields are finite strictly positive; the integer fields are
    exact ints (bool rejected); ``timeout_seconds`` is a finite positive
    int/float stored as float.  ``reasoning_effort`` is one of the explicit
    standard names and is the reviewer-only wire default.
    ``post_llm_verification`` (order 046-a; default false since the
    binding owner direction under order 050-a) is an exact bool;
    explicit true runs the strict corpus linguistic approval at both
    acceptance stages, and the default false skips ONLY that approval,
    keeping every structural guard, the pinned Pandoc mapping and the
    exact original-span proof mandatory; the flag is never sent
    upstream.  ``prompt_file`` (order 047-a) is the
    operator's nonempty instruction-file path, or None for the shipped
    adjacent default; ``prompt_text`` is the immutable per-instance
    snapshot of the selected instruction, loaded once at startup with
    fixed content-free refusals and no baked-in fallback.
    """

    characters_per_call: int
    targets_per_call: int
    context_codepoints: int
    max_prompt_codepoints: int
    max_output_tokens: int
    max_request_bytes: int
    max_response_bytes: int
    timeout_seconds: float
    reasoning_effort: str
    # Final defaulted field: positional construction of the nine original
    # fields stays compatible (order 046-a, requirement 1).
    post_llm_verification: bool = DEFAULT_POST_LLM_VERIFICATION
    # Final appended fields (order 047-a): the operator-selected
    # instruction file (None = the shipped adjacent default) and the
    # immutable per-instance instruction snapshot loaded once at
    # startup; positional construction of the ten original fields
    # stays compatible.
    prompt_file: str | None = None
    prompt_text: str = field(default_factory=_default_prompt_text)
    # Final appended field (order 051-a, R4): the process-wide bound
    # on simultaneous external reviewer requests (positive int,
    # default 1 = the historical strictly-sequential behavior).
    review_max_concurrency: int = DEFAULT_REVIEW_MAX_CONCURRENCY

    def review_call_allowance(self, codepoints: int) -> int:
        """B = ceil(N / characters_per_call) for the ORIGINAL completed
        eligible answer length N in Unicode code points (not UTF-8 bytes,
        tokens, envelope/metadata/reasoning or edited length).  N=0 permits
        0; 1..1024 permits 1; 1025..2048 permits 2 (default file)."""
        if codepoints <= 0:
            return 0
        return -(-codepoints // self.characters_per_call)

    def selection_maximum(self, codepoints: int) -> int:
        """The detector selection maximum: B * targets_per_call (order
        040-a, R2).  These are maxima: no eligible suspicion means zero
        selected occurrences and zero review calls."""
        return self.review_call_allowance(codepoints) * self.targets_per_call


DEFAULT_POLICY = ReviewPolicy(
    characters_per_call=DEFAULT_CHARACTERS_PER_CALL,
    targets_per_call=DEFAULT_TARGETS_PER_CALL,
    context_codepoints=DEFAULT_CONTEXT_CODEPOINTS,
    max_prompt_codepoints=DEFAULT_MAX_PROMPT_CODEPOINTS,
    max_output_tokens=DEFAULT_MAX_OUTPUT_TOKENS,
    max_request_bytes=DEFAULT_MAX_REQUEST_BYTES,
    max_response_bytes=DEFAULT_MAX_RESPONSE_BYTES,
    timeout_seconds=DEFAULT_TIMEOUT_SECONDS,
    reasoning_effort=DEFAULT_REASONING_EFFORT,
    post_llm_verification=DEFAULT_POST_LLM_VERIFICATION,
)

_DEFAULTS: dict[str, Any] = {
    "characters_per_call": DEFAULT_CHARACTERS_PER_CALL,
    "targets_per_call": DEFAULT_TARGETS_PER_CALL,
    "context_codepoints": DEFAULT_CONTEXT_CODEPOINTS,
    "max_prompt_codepoints": DEFAULT_MAX_PROMPT_CODEPOINTS,
    "max_output_tokens": DEFAULT_MAX_OUTPUT_TOKENS,
    "max_request_bytes": DEFAULT_MAX_REQUEST_BYTES,
    "max_response_bytes": DEFAULT_MAX_RESPONSE_BYTES,
    "timeout_seconds": DEFAULT_TIMEOUT_SECONDS,
    "reasoning_effort": DEFAULT_REASONING_EFFORT,
    "post_llm_verification": DEFAULT_POST_LLM_VERIFICATION,
    "review_max_concurrency": DEFAULT_REVIEW_MAX_CONCURRENCY,
}


def _validate_int(section: str, key: str, value: Any) -> int:
    # Exact int: bool is an int subclass and is explicitly rejected, as
    # are floats (even integral ones), zero, negatives and non-finite
    # values cannot occur for ints but are guarded by the type check.
    if type(value) is not int:
        raise _fail("wrong type", f"[{section}]{key} must be an integer")
    if value <= 0:
        raise _fail("invalid bound", f"[{section}]{key} must be positive")
    if value > MAX_TRANSPORT_CAP and key in ("max_request_bytes", "max_response_bytes"):
        raise _fail(
            "invalid bound",
            f"[{section}]{key} must not exceed 4294967295",
        )
    return value


def _validate_timeout(section: str, key: str, value: Any) -> float:
    # Finite positive int/float, bool excluded.  Huge ints overflow the
    # float conversion and are rejected as nonfinite, never as a crash:
    # an invalid config must fail clearly before bind.
    if type(value) is bool or type(value) not in (int, float):
        raise _fail("wrong type", f"[{section}]{key} must be a number")
    if type(value) is int:
        try:
            number = float(value)
        except OverflowError:
            raise _fail(
                "invalid bound", f"[{section}]{key} must be finite positive"
            ) from None
    else:
        number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise _fail("invalid bound", f"[{section}]{key} must be finite positive")
    return number


def _validate_effort(section: str, key: str, value: Any) -> str:
    if type(value) is not str or value not in REASONING_EFFORTS:
        raise _fail(
            "unknown reasoning effort",
            f"[{section}]{key} must be one of: "
            + ", ".join(REASONING_EFFORTS),
        )
    return value


def _validate_bool(section: str, key: str, value: Any) -> bool:
    # Exact bool (order 046-a, requirement 1): integers 0/1, strings,
    # null and every other unexpected type are rejected - a truthy value
    # is not a boolean.
    if type(value) is not bool:
        raise _fail("wrong type", f"[{section}]{key} must be a boolean")
    return value


def _validate_prompt_file(section: str, key: str, value: Any) -> str:
    # Exact nonempty string (order 047-a, requirement 2): every other
    # type - and an empty or whitespace-only string, which names
    # nothing - is refused; an invalid explicit selection never falls
    # back to the shipped default.
    if type(value) is not str or not value.strip():
        raise _fail(
            "wrong type", f"[{section}]{key} must be a nonempty string"
        )
    return value


def parse_review_policy_document(
    document: Any, *, include_instruction: bool = True
) -> ReviewPolicy:
    """Strictly parse one decoded TOML document into a ReviewPolicy.

    Unknown top-level sections (other than the sibling ``[repair]`` and
    ``[protection]`` sections owned by protection_policy) and unknown
    ``[review]`` keys fail; absent known keys take the documented
    defaults.  Raises
    :class:`ReviewPolicyError` with a fixed content-free label on any
    deviation; never echoes the offending value.

    With ``include_instruction=False`` (the optional GaMS route,
    order 049-a R1) the reviewer instruction is never read or sent, so
    the returned policy carries the empty instruction snapshot: a
    missing prompt file or a small prompt bound cannot refuse GaMS
    startup.  The ``[review]`` table is still strictly parsed from the
    same snapshot.
    """
    if not isinstance(document, dict):
        raise _fail("malformed document", "top level must be a table")
    for key in document:
        if key != REVIEW_SECTION and key not in FOREIGN_SECTIONS:
            # Fixed content-free detail: the unknown (attacker-supplied)
            # section name is never echoed; only the allowed names are.
            raise _fail(
                "unknown section",
                "only the review, display, gams, coleslaw, grammar,"
                " foreign, repair and protection tables are allowed",
            )
    review = document.get(REVIEW_SECTION)
    if review is None:
        raise _fail("missing review section", "[review]")
    if not isinstance(review, dict):
        raise _fail("wrong type", "[review] must be a table")
    for key in review:
        if key not in KNOWN_FIELDS:
            # Fixed content-free detail: the unknown key name is never
            # echoed; only the fixed [review] table name is.
            raise _fail(
                "unknown key",
                "[review] accepts only the documented review keys",
            )
    values: dict[str, Any] = dict(_DEFAULTS)
    for key in INT_FIELDS:
        if key in review:
            values[key] = _validate_int(REVIEW_SECTION, key, review[key])
    if TIMEOUT_FIELD in review:
        values[TIMEOUT_FIELD] = _validate_timeout(
            REVIEW_SECTION, TIMEOUT_FIELD, review[TIMEOUT_FIELD]
        )
    if EFFORT_FIELD in review:
        values[EFFORT_FIELD] = _validate_effort(REVIEW_SECTION, EFFORT_FIELD, review[EFFORT_FIELD])
    if POST_LLM_VERIFICATION_FIELD in review:
        values[POST_LLM_VERIFICATION_FIELD] = _validate_bool(
            REVIEW_SECTION, POST_LLM_VERIFICATION_FIELD, review[POST_LLM_VERIFICATION_FIELD]
        )
    if PROMPT_FILE_FIELD in review:
        values[PROMPT_FILE_FIELD] = _validate_prompt_file(
            REVIEW_SECTION, PROMPT_FILE_FIELD, review[PROMPT_FILE_FIELD]
        )
    if include_instruction:
        return ReviewPolicy(**values)
    # GaMS route (order 049-a R1): the instruction text is never read
    # or sent, so the default instruction snapshot is bypassed.
    return ReviewPolicy(prompt_text="", **values)


def _resolve_config_path(explicit_path: str | os.PathLike | None) -> Path:
    if explicit_path is not None:
        return Path(explicit_path)
    env = os.environ.get(REVIEW_CONFIG_ENV)
    if env is not None:
        return Path(env)
    return SHIPPED_CONFIG_PATH


def _resolve_prompt_path(raw: str, config_path: Path) -> Path:
    # Absolute paths are honored as-is; relative paths resolve against
    # the SELECTED TOML file's directory, never the process cwd
    # (order 047-a, requirement 2).
    candidate = Path(raw)
    if candidate.is_absolute():
        return candidate
    return config_path.parent / candidate


def load_config_document(
    explicit_path: str | os.PathLike | None = None,
) -> dict[str, Any]:
    """Decode the selected config file ONCE (order 048-a, R1).

    The normal entry point decodes the SAME selected file a single time
    and passes the one decoded document to BOTH strict parsers (review
    and protection/repair) so the startup snapshot can never mix two
    independently reopened views of the file.  Discovery:
    ``explicit_path`` (canonical operator selection) wins; then
    ``CONCEPT_CONFIG``; then ONLY the shipped adjacent file.  Missing or
    unreadable files and malformed TOML refuse with a fixed content-free
    label before any listener/model/corpus work.
    """
    path = _resolve_config_path(explicit_path)
    try:
        with path.open("rb") as handle:
            document = tomllib.load(handle)
    except OSError:
        raise _fail("file missing or unreadable", path.name) from None
    except (tomllib.TOMLDecodeError, UnicodeDecodeError):
        # A byte file that is not valid UTF-8 is malformed TOML, not a
        # raw decode crash: the same fixed content-free label applies.
        raise _fail("malformed toml", path.name) from None
    if not isinstance(document, dict):
        raise _fail("malformed document", "top level must be a table")
    return document


def load_review_policy(
    explicit_path: str | os.PathLike | None = None,
    document: Any | None = None,
) -> ReviewPolicy:
    """Load and strictly validate the selected review policy file.

    ``document`` may carry an already-decoded TOML table (the single
    startup snapshot shared with the protection/repair parsers); when
    omitted the selected file is decoded here.  Discovery:
    ``explicit_path`` (canonical operator selection) wins; then
    ``CONCEPT_CONFIG``; then ONLY the shipped adjacent file.  Missing or
    unreadable files, malformed TOML, unknown sections/keys, wrong types
    (including bool-as-int), zero/negative/nonfinite numeric bounds and
    unknown effort names fail with a fixed content-free label.  The
    selected instruction file (``prompt_file``: an absolute path, or a
    path relative to the selected TOML file's directory; omitted keys
    deterministically keep the shipped adjacent prompt file) is loaded
    into the immutable per-instance snapshot bounded by the ACTUAL
    configured ``max_prompt_codepoints`` for both the omitted and the
    explicit selection, with fixed content-free refusals (missing/
    unreadable/non-regular, invalid UTF-8, blank, oversized).  Every
    refusal happens before any listener/model/corpus work when called
    at the normal entry point.
    """
    path = _resolve_config_path(explicit_path)
    if document is None:
        document = load_config_document(explicit_path)
    policy = parse_review_policy_document(document)
    if policy.prompt_file is None:
        # Omitted key (including older external TOMLs that omit it):
        # the shipped adjacent prompt file is the selected instruction.
        prompt_path = SHIPPED_PROMPT_PATH
    else:
        prompt_path = _resolve_prompt_path(policy.prompt_file, path)
    # The configured bound is enforced for BOTH the omitted and the
    # explicit selection (order 047-a, requirement 2).
    return replace(
        policy,
        prompt_text=_read_instruction(prompt_path, policy.max_prompt_codepoints),
    )


def validate_reviewer_timeout(value: Any) -> float:
    """Validate one whole-exchange reviewer timeout (finite positive
    int/float, bool excluded) - used for the selected file value and the
    legacy ``CONCEPT_REVIEWER_TIMEOUT`` environment override EQUALLY,
    before any bind.  A value that overflows the float conversion (for
    example an enormous integer) is a nonfinite bound, not a crash."""
    if type(value) is bool or type(value) not in (int, float):
        raise ReviewPolicyError(
            "wrong type", "CONCEPT_REVIEWER_TIMEOUT must be a number"
        )
    if type(value) is int:
        try:
            number = float(value)
        except OverflowError:
            raise ReviewPolicyError(
                "invalid bound", "CONCEPT_REVIEWER_TIMEOUT must be finite positive"
            ) from None
    else:
        number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ReviewPolicyError(
            "invalid bound", "CONCEPT_REVIEWER_TIMEOUT must be finite positive"
        )
    return number


# ---------------------------------------------------------------------------
# Optional single-target GaMS reviewer selection (order 049-a)
# ---------------------------------------------------------------------------


def _validate_gams_url(section: str, key: str, value: Any) -> str:
    """Strict operator GaMS base URL (order 049-a, requirement 1).

    Enabled mode requires an explicit HTTP(S) base ending ``/v1`` with
    no userinfo, query or fragment: a non-string or blank value, an
    opaque/missing/other scheme, a missing host, embedded userinfo, a
    query or fragment, or a path that does not end exactly in ``/v1``
    is a fixed content-free refusal - never echoed and never relaxed
    by redirect, fallback or normalization.
    """
    from urllib.parse import urlparse

    if type(value) is not str:
        raise _fail(
            "wrong type", f"[{section}]{key} must be a string"
        )
    if not value.strip():
        raise _fail(
            "invalid base url",
            f"[{section}]{key} must be an explicit HTTP(S) URL",
        )
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https"):
        raise _fail(
            "invalid base url",
            f"[{section}]{key} must be an explicit HTTP(S) URL",
        )
    if not parsed.hostname:
        raise _fail(
            "invalid base url",
            f"[{section}]{key} must name an explicit host",
        )
    if parsed.username is not None or parsed.password is not None:
        raise _fail(
            "invalid base url",
            f"[{section}]{key} must not carry userinfo",
        )
    if parsed.query or parsed.fragment:
        raise _fail(
            "invalid base url",
            f"[{section}]{key} must not carry a query or fragment",
        )
    if not parsed.path.endswith("/v1"):
        raise _fail(
            "invalid base url",
            f"[{section}]{key} must end in /v1",
        )
    return value


@dataclass(frozen=True)
class GamsPolicy:
    """Optional single-target GaMS reviewer selection (order 049-a).

    ``enabled`` is an exact bool defaulting to false (older files
    without the ``[gams]`` section stay disabled and keep the existing
    Qwen flow); ``base_url`` and ``model`` default to the empty string.
    When enabled, :func:`validate_gams_selection` enforces the explicit
    HTTP(S) ``/v1`` base, the nonblank model alias and the
    single-target review policy (``targets_per_call`` exactly 1).
    The credential is the optional ``GAMS_API_KEY`` environment value
    only (absent means no Authorization header); no Qwen/profile/client
    key inheritance, redirect or fallback exists, and no reviewer
    instruction text is ever needed or sent.
    """

    enabled: bool = DEFAULT_GAMS_ENABLED
    base_url: str = DEFAULT_GAMS_BASE_URL
    model: str = DEFAULT_GAMS_MODEL


def parse_gams_policy_document(document: Any) -> GamsPolicy:
    """Strictly parse the optional ``[gams]`` table (order 049-a).

    A missing section is the documented disabled default (older files
    keep working unchanged).  A present section must be a table of the
    three documented keys only: ``enabled`` is an exact bool, and
    ``base_url`` / ``model`` are exact strings (blank allowed while
    disabled; enabled content rules are enforced by
    :func:`validate_gams_selection`).  Unknown keys, a non-table
    section and wrong types refuse startup with fixed content-free
    labels, never echoing a value or credential.
    """
    if not isinstance(document, dict):
        raise _fail("malformed document", "top level must be a table")
    gams = document.get(GAMS_SECTION)
    if gams is None:
        return GamsPolicy()
    if not isinstance(gams, dict):
        raise _fail("wrong type", f"[{GAMS_SECTION}] must be a table")
    for key in gams:
        if key not in GAMS_KNOWN_FIELDS:
            # Fixed content-free detail: the unknown key name is never
            # echoed; only the fixed [gams] table name is.
            raise _fail(
                "unknown key",
                f"[{GAMS_SECTION}] accepts only the documented gams keys",
            )
    enabled = DEFAULT_GAMS_ENABLED
    base_url = DEFAULT_GAMS_BASE_URL
    model = DEFAULT_GAMS_MODEL
    if GAMS_ENABLED_FIELD in gams:
        enabled = _validate_bool(GAMS_SECTION, GAMS_ENABLED_FIELD, gams[GAMS_ENABLED_FIELD])
    if GAMS_BASE_URL_FIELD in gams:
        if type(gams[GAMS_BASE_URL_FIELD]) is not str:
            raise _fail(
                "wrong type", f"[{GAMS_SECTION}]{GAMS_BASE_URL_FIELD} must be a string"
            )
        base_url = gams[GAMS_BASE_URL_FIELD]
    if GAMS_MODEL_FIELD in gams:
        if type(gams[GAMS_MODEL_FIELD]) is not str:
            raise _fail(
                "wrong type", f"[{GAMS_SECTION}]{GAMS_MODEL_FIELD} must be a string"
            )
        model = gams[GAMS_MODEL_FIELD]
    return GamsPolicy(enabled=enabled, base_url=base_url, model=model)


def load_gams_policy(
    explicit_path: str | os.PathLike | None = None,
    document: Any | None = None,
) -> GamsPolicy:
    """Load the optional GaMS selection from the SAME selected file
    snapshot as the review and protection parsers (order 049-a, R1):
    ``document`` carries the one decoded table; discovery is identical
    to the review policy (explicit path, ``CONCEPT_CONFIG``, shipped
    adjacent file).  Missing file/section is the disabled default;
    malformed content refuses with a fixed content-free label before
    any listener/model/corpus work.
    """
    if document is None:
        document = load_config_document(explicit_path)
    return parse_gams_policy_document(document)


def validate_gams_selection(gams: GamsPolicy, policy: ReviewPolicy) -> None:
    """Enforce the enabled-GaMS content rules (order 049-a, R1).

    Called before any bind at the normal entry point.  While disabled
    the base/model values are inert.  Enabled requires: the explicit
    valid HTTP(S) base ending ``/v1`` (no userinfo/query/fragment), a
    valid nonblank model alias, and a single-target review policy
    (``targets_per_call`` exactly 1 - the GaMS route is one target per
    call and never widens the batch).  Fixed content-free refusal; no
    redirect, fallback, key inheritance or retry exists.
    """
    if not gams.enabled:
        return
    _validate_gams_url(GAMS_SECTION, GAMS_BASE_URL_FIELD, gams.base_url)
    if not gams.model.strip():
        raise _fail(
            "wrong type", f"[{GAMS_SECTION}]{GAMS_MODEL_FIELD} must be a nonblank model alias"
        )
    if policy.targets_per_call != 1:
        raise _fail(
            "invalid bound",
            f"[{GAMS_SECTION}]{GAMS_ENABLED_FIELD} requires [review]targets_per_call = 1",
        )


# ---------------------------------------------------------------------------
# Optional COLESLAW aggregate-evidence index selection (order 050-a)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ColeslawPolicy:
    """Optional COLESLAW aggregate-evidence index selection (order 050-a).

    ``enabled`` is an exact bool defaulting to false (older files without
    the ``[coleslaw]`` section stay disabled and never consult an
    aggregate index); ``index_path`` defaults to the empty string.  When
    enabled, :func:`validate_coleslaw_selection` enforces the GaMS
    dependency and an explicit index file name; the file itself is
    opened and schema-validated by the normal entry point before any
    bind (clear startup failure on an incompatible or missing index).
    The index only adds detection suspicion and attested alternatives
    for the opt-in GaMS ``moznosti`` array; it never changes an answer
    by itself and no credential is involved.
    """

    enabled: bool = DEFAULT_COLESLAW_ENABLED
    index_path: str = DEFAULT_COLESLAW_INDEX_PATH


def parse_coleslaw_policy_document(document: Any) -> ColeslawPolicy:
    """Strictly parse the optional ``[coleslaw]`` table (order 050-a).

    A missing section is the documented disabled default (older files
    keep working unchanged).  A present section must be a table of the
    two documented keys only: ``enabled`` is an exact bool and
    ``index_path`` is an exact string (blank allowed while disabled;
    the enabled content rules are enforced by
    :func:`validate_coleslaw_selection`).  Unknown keys, a non-table
    section and wrong types refuse startup with fixed content-free
    labels, never echoing a value or credential.
    """
    if not isinstance(document, dict):
        raise _fail("malformed document", "top level must be a table")
    coleslaw = document.get(COLESLAW_SECTION)
    if coleslaw is None:
        return ColeslawPolicy()
    if not isinstance(coleslaw, dict):
        raise _fail("wrong type", f"[{COLESLAW_SECTION}] must be a table")
    for key in coleslaw:
        if key not in COLESLAW_KNOWN_FIELDS:
            # Fixed content-free detail: the unknown key name is never
            # echoed; only the fixed [coleslaw] table name is.
            raise _fail(
                "unknown key",
                f"[{COLESLAW_SECTION}] accepts only the documented coleslaw keys",
            )
    enabled = DEFAULT_COLESLAW_ENABLED
    index_path = DEFAULT_COLESLAW_INDEX_PATH
    if COLESLAW_ENABLED_FIELD in coleslaw:
        enabled = _validate_bool(
            COLESLAW_SECTION, COLESLAW_ENABLED_FIELD, coleslaw[COLESLAW_ENABLED_FIELD]
        )
    if COLESLAW_INDEX_PATH_FIELD in coleslaw:
        if type(coleslaw[COLESLAW_INDEX_PATH_FIELD]) is not str:
            raise _fail(
                "wrong type",
                f"[{COLESLAW_SECTION}]{COLESLAW_INDEX_PATH_FIELD} must be a string",
            )
        index_path = coleslaw[COLESLAW_INDEX_PATH_FIELD]
    return ColeslawPolicy(enabled=enabled, index_path=index_path)


def load_coleslaw_policy(
    explicit_path: str | os.PathLike | None = None,
    document: Any | None = None,
) -> ColeslawPolicy:
    """Load the optional COLESLAW selection from the SAME selected file
    snapshot as the review, protection and GaMS parsers (order 050-a,
    R3): ``document`` carries the one decoded table; discovery is
    identical to the review policy (explicit path, ``CONCEPT_CONFIG``,
    shipped adjacent file).  Missing file/section is the disabled
    default; malformed content refuses with a fixed content-free label
    before any listener/model/corpus work.
    """
    if document is None:
        document = load_config_document(explicit_path)
    return parse_coleslaw_policy_document(document)


def validate_coleslaw_selection(
    coleslaw: ColeslawPolicy, gams: GamsPolicy
) -> None:
    """Enforce the enabled-COLESLAW content rules (order 050-a, R3).

    Called before any bind at the normal entry point.  While disabled
    the index_path value is inert.  Enabled requires: the GaMS reviewer
    to be enabled (the index only feeds the opt-in GaMS route -
    detection suspicion and attested ``moznosti`` alternatives - and
    never the built-in Qwen flow), and an explicit nonblank
    ``index_path`` naming the offline-built versioned aggregate index.
    The file itself is opened and schema-validated by the caller
    before bind.  Fixed content-free refusal; no fallback exists.
    """
    if not coleslaw.enabled:
        return
    if not gams.enabled:
        raise _fail(
            "missing gams",
            f"[{COLESLAW_SECTION}]{COLESLAW_ENABLED_FIELD} requires "
            f"[{GAMS_SECTION}]{GAMS_ENABLED_FIELD} = true",
        )
    if not coleslaw.index_path.strip():
        raise _fail(
            "wrong type",
            f"[{COLESLAW_SECTION}]{COLESLAW_INDEX_PATH_FIELD} must name an explicit index file",
        )


# ---------------------------------------------------------------------------
# Optional COLESLAW grammar route selection (order 051-a, R2)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class GrammarPolicy:
    """Optional demonstrated COLESLAW grammar-route selection
    (order 051-a, R2).

    ``enabled`` is an exact bool defaulting to false (older files
    without the ``[grammar]`` section stay disabled and never run the
    grammar constructions).  When enabled,
    :func:`validate_grammar_selection` enforces the GaMS dependency and
    the enabled COLESLAW dependency (the route reads ONLY the index v2
    distributions and pattern frequencies and every option rides the
    opt-in GaMS ``moznosti`` array); the index version requirement is
    enforced by the reader's schema validation at the normal entry
    point (clear startup failure on an index without the v2 tables).
    """

    enabled: bool = DEFAULT_GRAMMAR_ENABLED


def parse_grammar_policy_document(document: Any) -> GrammarPolicy:
    """Strictly parse the optional ``[grammar]`` table (order 051-a).

    A missing section is the documented disabled default (older files
    keep working unchanged).  A present section must be a table of the
    one documented key only: ``enabled`` is an exact bool.  Unknown
    keys, a non-table section and wrong types refuse startup with fixed
    content-free labels.
    """
    if not isinstance(document, dict):
        raise _fail("malformed document", "top level must be a table")
    grammar = document.get(GRAMMAR_SECTION)
    if grammar is None:
        return GrammarPolicy()
    if not isinstance(grammar, dict):
        raise _fail("wrong type", f"[{GRAMMAR_SECTION}] must be a table")
    for key in grammar:
        if key not in GRAMMAR_KNOWN_FIELDS:
            raise _fail(
                "unknown key",
                f"[{GRAMMAR_SECTION}] accepts only the documented grammar keys",
            )
    enabled = DEFAULT_GRAMMAR_ENABLED
    if GRAMMAR_ENABLED_FIELD in grammar:
        enabled = _validate_bool(
            GRAMMAR_SECTION, GRAMMAR_ENABLED_FIELD, grammar[GRAMMAR_ENABLED_FIELD]
        )
    return GrammarPolicy(enabled=enabled)


def load_grammar_policy(
    explicit_path: str | os.PathLike | None = None,
    document: Any | None = None,
) -> GrammarPolicy:
    """Load the optional grammar selection from the SAME selected file
    snapshot as the review, protection, GaMS and COLESLAW parsers
    (order 051-a, R2): ``document`` carries the one decoded table;
    discovery is identical to the review policy.  Missing
    file/section is the disabled default; malformed content refuses
    with a fixed content-free label before any listener/model/corpus
    work.
    """
    if document is None:
        document = load_config_document(explicit_path)
    return parse_grammar_policy_document(document)


def validate_grammar_selection(
    grammar: GrammarPolicy, gams: GamsPolicy, coleslaw: ColeslawPolicy
) -> None:
    """Enforce the enabled-grammar content rules (order 051-a, R2/R3).

    Called before any bind at the normal entry point.  While disabled
    the value is inert.  Enabled requires BOTH the GaMS reviewer and
    the COLESLAW index to be enabled (the route only adds detection
    suspicion and same-lemma attested options for the opt-in GaMS
    ``moznosti`` array and never the built-in Qwen flow).  The index
    file itself is opened and schema-validated by the caller before
    bind; the v2 requirement is enforced there.  Fixed content-free
    refusal; no fallback exists.
    """
    if not grammar.enabled:
        return
    if not gams.enabled:
        raise _fail(
            "missing gams",
            f"[{GRAMMAR_SECTION}]{GRAMMAR_ENABLED_FIELD} requires "
            f"[{GAMS_SECTION}]{GAMS_ENABLED_FIELD} = true",
        )
    if not coleslaw.enabled:
        raise _fail(
            "missing coleslaw",
            f"[{GRAMMAR_SECTION}]{GRAMMAR_ENABLED_FIELD} requires "
            f"[{COLESLAW_SECTION}]{COLESLAW_ENABLED_FIELD} = true",
        )


# ---------------------------------------------------------------------------
# Optional COLESLAW foreign-word route selection (order 051-a, R2)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ForeignPolicy:
    """Optional demonstrated spelling-gate plus Hunspell/Apertium
    foreign-word route selection (order 051-a, R2).

    ``enabled`` is an exact bool defaulting to false (older files stay
    disabled and never run the foreign route).  The seven path fields
    default to the empty string: the explicit tool/data resources are
    operator-provided and are validated (existing regular files,
    existing directories) only while enabled by
    :func:`validate_foreign_selection` - a missing resource is a clear
    startup failure, never a silent fallback.  The tools are invoked
    only through bounded local subprocesses (argv array, bounded
    stdout, hard timeout, never a shell).
    """

    enabled: bool = DEFAULT_FOREIGN_ENABLED
    hunspell_path: str = ""
    hr_aff_path: str = ""
    hr_dic_path: str = ""
    sl_aff_path: str = ""
    sl_dic_path: str = ""
    apertium_bin_dir: str = ""
    apertium_data_dir: str = ""


def parse_foreign_policy_document(document: Any) -> ForeignPolicy:
    """Strictly parse the optional ``[foreign]`` table (order 051-a).

    A missing section is the documented disabled default (older files
    keep working unchanged).  A present section must be a table of the
    eight documented keys only: ``enabled`` is an exact bool and every
    path key is an exact string (blank allowed while disabled).
    Unknown keys, a non-table section and wrong types refuse startup
    with fixed content-free labels, never echoing a value.
    """
    if not isinstance(document, dict):
        raise _fail("malformed document", "top level must be a table")
    foreign = document.get(FOREIGN_SECTION)
    if foreign is None:
        return ForeignPolicy()
    if not isinstance(foreign, dict):
        raise _fail("wrong type", f"[{FOREIGN_SECTION}] must be a table")
    for key in foreign:
        if key not in FOREIGN_KNOWN_FIELDS:
            raise _fail(
                "unknown key",
                f"[{FOREIGN_SECTION}] accepts only the documented foreign keys",
            )
    enabled = DEFAULT_FOREIGN_ENABLED
    paths: dict[str, str] = {}
    for key in FOREIGN_KNOWN_FIELDS:
        if key == FOREIGN_ENABLED_FIELD:
            continue
        if key in foreign:
            if type(foreign[key]) is not str:
                raise _fail(
                    "wrong type", f"[{FOREIGN_SECTION}]{key} must be a string"
                )
            paths[key] = foreign[key]
    if FOREIGN_ENABLED_FIELD in foreign:
        enabled = _validate_bool(
            FOREIGN_SECTION, FOREIGN_ENABLED_FIELD, foreign[FOREIGN_ENABLED_FIELD]
        )
    return ForeignPolicy(enabled=enabled, **paths)


def load_foreign_policy(
    explicit_path: str | os.PathLike | None = None,
    document: Any | None = None,
) -> ForeignPolicy:
    """Load the optional foreign selection from the SAME selected file
    snapshot as the review, protection, GaMS, COLESLAW and grammar
    parsers (order 051-a, R2): ``document`` carries the one decoded
    table; discovery is identical to the review policy.  Missing
    file/section is the disabled default; malformed content refuses
    with a fixed content-free label before any listener/model/corpus
    work.
    """
    if document is None:
        document = load_config_document(explicit_path)
    return parse_foreign_policy_document(document)


def _validate_foreign_path(
    section: str, key: str, value: str, *, directory: bool
) -> None:
    """Validate one explicit foreign tool/data path (order 051-a, R3):
    a nonblank value must name an existing regular file (or existing
    directory for the two ``*_dir`` keys).  Missing/unreadable is a
    clear startup refusal; the path is never echoed."""
    import stat as _stat

    if not value.strip():
        raise _fail(
            "wrong type",
            f"[{section}]{key} must name an explicit path when enabled",
        )
    try:
        info = Path(value).lstat()
    except OSError:
        raise _fail(
            "missing file",
            f"[{section}]{key} must name an existing path",
        ) from None
    if directory:
        if not _stat.S_ISDIR(info.st_mode) or _stat.S_ISLNK(info.st_mode):
            raise _fail(
                "wrong type",
                f"[{section}]{key} must name an existing directory",
            )
    else:
        if not _stat.S_ISREG(info.st_mode) or _stat.S_ISLNK(info.st_mode):
            raise _fail(
                "wrong type",
                f"[{section}]{key} must name an existing regular file",
            )


def _validate_foreign_pair(aff_path: str, dic_path: str) -> None:
    """Validate one Hunspell operator pair (order 051-b, R1): the
    ``.aff`` and ``.dic`` files must be COLOCATED (one directory)
    under a COMMON STEM - the real Hunspell dictionary selector is
    that stem, and Hunspell 1.7.x rejects a selector that carries
    the ``.dic`` extension.  An incompatible pair is a clear startup
    refusal; neither path is echoed."""
    aff = Path(aff_path)
    dic = Path(dic_path)
    if aff.suffix != ".aff" or dic.suffix != ".dic":
        raise _fail(
            "incompatible pair",
            f"[{FOREIGN_SECTION}] each aff/dic pair must name the "
            f"colocated '<stem>.aff' and '<stem>.dic' files",
        )
    if aff.parent != dic.parent or aff.stem != dic.stem:
        raise _fail(
            "incompatible pair",
            f"[{FOREIGN_SECTION}] each aff/dic pair must share one "
            f"colocated common stem",
        )


def validate_foreign_selection(
    foreign: ForeignPolicy, gams: GamsPolicy, coleslaw: ColeslawPolicy
) -> None:
    """Enforce the enabled-foreign content rules (order 051-a, R2/R3).

    Called before any bind at the normal entry point.  While disabled
    the path values are inert.  Enabled requires BOTH the GaMS
    reviewer and the COLESLAW index to be enabled (the route only adds
    detection suspicion and attested/translated single-word options
    for the opt-in GaMS ``moznosti`` array), plus every explicit
    tool/data path naming an existing resource - a missing resource
    fails startup clearly; an operational tool failure at runtime
    preserves the completed original.  Fixed content-free refusal; no
    fallback exists.

    Order 051-b, R1: while enabled the two Hunspell pairs must be
    COLOCATED common stems (``<stem>.aff`` next to ``<stem>.dic``);
    the runtime dictionary selector is derived from that validated
    pair, and an incompatible pair refuses startup.
    """
    if not foreign.enabled:
        return
    if not gams.enabled:
        raise _fail(
            "missing gams",
            f"[{FOREIGN_SECTION}]{FOREIGN_ENABLED_FIELD} requires "
            f"[{GAMS_SECTION}]{GAMS_ENABLED_FIELD} = true",
        )
    if not coleslaw.enabled:
        raise _fail(
            "missing coleslaw",
            f"[{FOREIGN_SECTION}]{FOREIGN_ENABLED_FIELD} requires "
            f"[{COLESLAW_SECTION}]{COLESLAW_ENABLED_FIELD} = true",
        )
    for key, value in (
        (FOREIGN_HUNSPELL_FIELD, foreign.hunspell_path),
        (FOREIGN_HR_AFF_FIELD, foreign.hr_aff_path),
        (FOREIGN_HR_DIC_FIELD, foreign.hr_dic_path),
        (FOREIGN_SL_AFF_FIELD, foreign.sl_aff_path),
        (FOREIGN_SL_DIC_FIELD, foreign.sl_dic_path),
    ):
        _validate_foreign_path(FOREIGN_SECTION, key, value, directory=False)
    for key, value in (
        (FOREIGN_AP_BIN_FIELD, foreign.apertium_bin_dir),
        (FOREIGN_AP_DATA_FIELD, foreign.apertium_data_dir),
    ):
        _validate_foreign_path(FOREIGN_SECTION, key, value, directory=True)
    # Order 051-b, R1: colocated common-stem pairs (the real Hunspell
    # selector is the stem; a '.dic'-suffixed selector is rejected by
    # the tool itself).
    for aff, dic in (
        (foreign.hr_aff_path, foreign.hr_dic_path),
        (foreign.sl_aff_path, foreign.sl_dic_path),
    ):
        _validate_foreign_pair(aff, dic)


#: Order 053-a, R1: the optional [display] table - the owner-approved
#: opt-in Markdown marking of the delivered repair spans.  Order
#: 053-b adds the request-scoped runtime trigger keys to the same
#: table.
DEFAULT_DISPLAY_MARK_SPANS = False
DISPLAY_MARK_SPANS_FIELD = "mark_spans"
DEFAULT_DISPLAY_ALLOW_MARKDOWN_RUNTIME = False
DISPLAY_ALLOW_MARKDOWN_RUNTIME_FIELD = "allow_markdown_runtime"
DEFAULT_DISPLAY_RUNTIME_TOKEN = ""
DISPLAY_RUNTIME_TOKEN_FIELD = "markdown_runtime_token"


@dataclass(frozen=True)
class DisplayPolicy:
    """Optional delivered-answer display selection (order 053-a).

    ``mark_spans`` false (the shipped default and the default for older
    TOMLs without the [display] table) keeps every wire byte identical
    to the unmarked behavior.  True puts standard Markdown emphasis
    directly in the delivered assistant answer (italic detection-only
    spans, bold accepted edit spans, bold italic overlap) for stock
    Markdown renderers; the unformatted repaired answer and its
    original-offset proof stay distinct from the display, and a
    style-only change never counts as a linguistic edit.

    Order 053-b: ``allow_markdown_runtime`` (exact bool, default
    false) enables the request-scoped trigger; when enabled the exact
    single-line ``markdown_runtime_token`` in the latest user text
    message of one eligible request is stripped before upstream
    forwarding and activates display for that request alone even with
    ``mark_spans`` false.  Both keys may be omitted (older files stay
    compatible and the trigger stays off).
    """

    mark_spans: bool = DEFAULT_DISPLAY_MARK_SPANS
    allow_markdown_runtime: bool = DEFAULT_DISPLAY_ALLOW_MARKDOWN_RUNTIME
    markdown_runtime_token: str = DEFAULT_DISPLAY_RUNTIME_TOKEN


def _valid_runtime_token(value: object) -> bool:
    """Order 053-b, R1: the runtime token is a nonempty single line
    without surrounding whitespace, so one exact line can never be
    ambiguous.  Content is never echoed by the validation."""
    return (
        type(value) is str
        and value != ""
        and "\n" not in value
        and "\r" not in value
        and value.strip() == value
    )


def parse_display_policy_document(document: Any) -> DisplayPolicy:
    """Strictly parse the optional ``[display]`` table (order 053-a).

    A missing section is the documented disabled default (older files
    keep working unchanged).  A present section must be a table of the
    documented keys only: ``mark_spans`` and ``allow_markdown_runtime``
    are exact bools and ``markdown_runtime_token`` is a string that
    must be a nonempty single line without surrounding whitespace
    (order 053-b).  Unknown keys, a non-table section, wrong types, a
    malformed token and an enabled trigger without a token refuse
    startup with fixed content-free labels, never echoing a value.
    """
    if not isinstance(document, dict):
        raise _fail("malformed document", "top level must be a table")
    display = document.get(DISPLAY_SECTION)
    if display is None:
        return DisplayPolicy()
    if not isinstance(display, dict):
        raise _fail("wrong type", f"[{DISPLAY_SECTION}] must be a table")
    for key in display:
        if key not in (
            DISPLAY_MARK_SPANS_FIELD,
            DISPLAY_ALLOW_MARKDOWN_RUNTIME_FIELD,
            DISPLAY_RUNTIME_TOKEN_FIELD,
        ):
            # Fixed content-free detail: the unknown key name is never
            # echoed; only the fixed [display] table name and the
            # documented key set are.
            raise _fail(
                "unknown key",
                f"[{DISPLAY_SECTION}] accepts only the documented display keys",
            )
    mark_spans = DEFAULT_DISPLAY_MARK_SPANS
    if DISPLAY_MARK_SPANS_FIELD in display:
        mark_spans = _validate_bool(
            DISPLAY_SECTION, DISPLAY_MARK_SPANS_FIELD, display[DISPLAY_MARK_SPANS_FIELD]
        )
    allow_markdown_runtime = DEFAULT_DISPLAY_ALLOW_MARKDOWN_RUNTIME
    if DISPLAY_ALLOW_MARKDOWN_RUNTIME_FIELD in display:
        allow_markdown_runtime = _validate_bool(
            DISPLAY_SECTION,
            DISPLAY_ALLOW_MARKDOWN_RUNTIME_FIELD,
            display[DISPLAY_ALLOW_MARKDOWN_RUNTIME_FIELD],
        )
    runtime_token = DEFAULT_DISPLAY_RUNTIME_TOKEN
    if DISPLAY_RUNTIME_TOKEN_FIELD in display:
        raw_token = display[DISPLAY_RUNTIME_TOKEN_FIELD]
        if type(raw_token) is not str or not _valid_runtime_token(raw_token):
            # Fixed content-free labels: the token content is never
            # echoed, only the fixed constraint is named.
            if type(raw_token) is not str:
                raise _fail(
                    "wrong type",
                    f"[{DISPLAY_SECTION}].{DISPLAY_RUNTIME_TOKEN_FIELD} must be a string",
                )
            raise _fail(
                "invalid token",
                f"[{DISPLAY_SECTION}].{DISPLAY_RUNTIME_TOKEN_FIELD} must be a "
                "nonempty single line without surrounding whitespace",
            )
        runtime_token = raw_token
    if allow_markdown_runtime and runtime_token == "":
        raise _fail(
            "missing token",
            f"[{DISPLAY_SECTION}].{DISPLAY_ALLOW_MARKDOWN_RUNTIME_FIELD} "
            "requires a nonempty "
            f"[{DISPLAY_SECTION}].{DISPLAY_RUNTIME_TOKEN_FIELD}",
        )
    return DisplayPolicy(
        mark_spans=mark_spans,
        allow_markdown_runtime=allow_markdown_runtime,
        markdown_runtime_token=runtime_token,
    )


def load_display_policy(
    explicit_path: str | os.PathLike | None = None,
    document: Any | None = None,
) -> DisplayPolicy:
    """Load the optional display selection from the SAME selected
    file snapshot (order 053-a, R1): ``document`` is the SAME already
    decoded TOML table the other strict parsers consumed at startup
    (order 048-a, R1); when omitted the selected file is decoded with
    the identical discovery."""
    if document is None:
        document = load_config_document(explicit_path)
    return parse_display_policy_document(document)

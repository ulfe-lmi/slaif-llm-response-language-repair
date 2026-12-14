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
GAMS_SECTION = "gams"

#: Sibling config sections owned by protection_policy (order 048-a):
#: ``[repair] enabled`` and the 24 ``[protection]`` switches.  The
#: review parser accepts (but never reads) them so the SAME selected
#: file carries both policies; the optional ``[gams]`` (order 049-a)
#: and ``[coleslaw]`` (order 050-a) sections are parsed by their own
#: strict parsers; any other section still refuses startup.
FOREIGN_SECTIONS: frozenset[str] = frozenset(
    {"repair", "protection", GAMS_SECTION, "coleslaw"}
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

#: Closed vocabulary of the exact ``[review]`` fields (order 040-a, R4).
INT_FIELDS: tuple[str, ...] = (
    "characters_per_call",
    "targets_per_call",
    "context_codepoints",
    "max_prompt_codepoints",
    "max_output_tokens",
    "max_request_bytes",
    "max_response_bytes",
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
                "only the review, gams, coleslaw, repair and protection tables are allowed",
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

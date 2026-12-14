"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE. GaMS reviewer.

Order 049-a, requirements 2-4: the optional single-target GaMS Chat
Completions reviewer.  It reuses the existing bounded owned exchange
(``run_review_exchange`` and its versioned worker) with one fresh
monotonic deadline anchored at ``review_batch`` entry, the typed
``ReviewerError`` failure labels and the normal lexical/integrity
replacement validation.

Wire (exactly these fields, no instruction text, id, history, tools or
duplicated sentence text - GaMS never receives the reviewer instruction):

    POST <base>/chat/completions
    {"model": <alias>,
     "messages": [{"role": "user",
                   "content": <compact UTF-8 JSON string with the inner
                   keys, in order, pred, izraz, za, mozności>}],
     "temperature": 0,
     "max_tokens": 128 (or the lower configured output cap),
     "stream": false}

``pred``/``izraz``/``za`` are bounded to the occurrence's own prepared
``before_target``/``target``/``after_target`` windows (never widened, no
second pass); the sentence-boundary trim is a documented heuristic that
only ever removes text outside the current sentence and never splits a
grapheme.  The strict envelope admits one completed assistant choice with
``finish_reason == "stop"``; ``content`` is exactly ``{"replacement":
null|str}``.  ``null`` keeps the original; a valid nonblank different
local string is a proposal bound to the occurrence id only (no supplied
offsets); an identity string is a no-op and keeps.  Usage comes from
valid chat ``prompt_tokens``/``completion_tokens``/``total_tokens`` or
stays explicitly unknown, independent of main usage.  Every network,
deadline, parse or model failure fails safely as the completed original
per the engine; there is no automatic retry and no raw payload or key
leakage (fixed content-free labels only).
"""

from __future__ import annotations

import json
import math
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from batch_review import (
    REASON_HTTP_FAILED,
    REASON_HTTP_NOT_OK,
    REASON_INVALID_ENCODING,
    REASON_PROMPT_OVERSIZE,
    REASON_REQUEST_OVERSIZE,
    BatchError,
    BatchProposal,
    BatchResult,
    BatchTarget,
    BatchUsage,
    strict_json_object,
)
from config import (
    API_MAX_MODEL_CODEPOINTS,
    REVIEW_BATCH_CONTEXT_CODEPOINTS,
    REVIEW_BATCH_MAX_PROPOSAL_JSON_CODEPOINTS,
    REVIEW_BATCH_MAX_REPLACEMENT_CODEPOINTS,
    REVIEW_BATCH_MAX_REPLACEMENT_WORDS,
)
from pandoc_protection import grapheme_boundary_sensitive
from qwen_client import ReviewerError
from review_policy import DEFAULT_POLICY, ReviewPolicy
from review_transport import ReviewTransportError, run_review_exchange

# Exact repository-local versioned worker for the owned transport child
# (order 019-a, requirement 2); executed by the running interpreter,
# never resolved by search or shell.
_GAMS_WORKER_PATH = Path(__file__).resolve().parent / "review_worker.py"

# Fixed wire bounds (order 049-a, R2): the GaMS chat exchange is bounded
# to 128 output tokens regardless of the configured (larger) reviewer
# output cap, and the ``moznosti`` array carries at most four distinct
# local alternatives excluding the original; on the enabled [coleslaw]
# route (order 050-a, R4) those alternatives are the bounded attested
# values carried on the target, and the array is empty otherwise.
GAMS_MAX_OUTPUT_TOKENS = 128
GAMS_MAX_ALTERNATIVES = 4

# Sentence-terminating punctuation for the conservative context trim.
_TERMINALS = frozenset(".!?")
# The characters a new sentence may start with besides uppercase
# (quotation marks and opening brackets).
_OPEN_START_CHARS = frozenset("\"'\u201c\u201d\u2018\u2019([{")
# Explicit compact set of common Slovenian abbreviations (casefolded,
# without the period) whose terminal is never a sentence end, on any
# side, even when the next visible word starts uppercase: titles and
# references such as ``dr. Novak`` or ``\u0161t. 12`` stay one sentence.
_ABBREVIATIONS = frozenset(
    {"dr", "prof", "univ", "ing", "mag", "\u0161t", "str", "npr", "itd",
     "tj", "let", "sl", "nvd"}
)


def _is_whitespace(char: str) -> bool:
    return char.isspace()


def _starts_new_sentence(char: str) -> bool:
    """Whether a visible word starting with ``char`` begins a sentence."""
    return char.isupper() or char in _OPEN_START_CHARS


def _preceding_word(text: str, index: int) -> str:
    """The alphanumeric word run ending just before ``index`` (may be
    empty at a window edge)."""
    start = index
    while start > 0 and text[start - 1].isalnum():
        start -= 1
    return text[start:index]


def _is_sentence_end(text: str, index: int) -> bool:
    """Shared conservative sentence-end test at ``text[index]``.

    Documented heuristic (order 049-a, R3), applied identically to
    both context sides:

    - only ``.!?`` can end a sentence;
    - a terminal run (``...``, ``!!``) never splits inside the run;
    - the terminal must be followed by whitespace with a VISIBLE next
      word (window edges are handled separately by the caller with the
      target in hand);
    - the next word must start uppercase or with a quote/bracket:
      lowercase (the abbreviation pattern) and digits (number
      references such as ``\u0161t. 12`` and list markers such as ``1.``)
      never split;
    - a ``.`` after a digit is never a boundary (decimals such as
      ``1.5`` are already excluded by the whitespace rule);
    - a ``.`` whose preceding visible word is in the explicit compact
      abbreviation set (``dr. Novak``, ``prof.`` ...) never splits; a
      missing visible word (a cap-cut fragment) keeps too;
    - ``!``/``?`` carry no abbreviation or decimal reading and are
      boundaries under the shared follow rules.

    Every guard fails toward keeping context, never toward a wrong cut.
    """
    char = text[index]
    if char not in _TERMINALS:
        return False
    if index > 0 and text[index - 1] in _TERMINALS:
        return False
    if index + 1 >= len(text) or not _is_whitespace(text[index + 1]):
        return False
    rest = text[index + 1 :].lstrip()
    if not rest or not _starts_new_sentence(rest[0]):
        return False
    if char == ".":
        if index > 0 and text[index - 1].isdigit():
            return False
        word = _preceding_word(text, index).casefold()
        if not word or word in _ABBREVIATIONS:
            return False
    return True


def _sentence_end_index(text: str, *, which: Literal["first", "last"]) -> int | None:
    """First/last index of a conservative sentence end in ``text``, or
    None.  One shared bounded scan for both context sides."""
    if which == "last":
        indices = range(len(text) - 1, -1, -1)
    elif which == "first":
        indices = range(len(text) - 1)
    else:
        raise ValueError("which must be 'first' or 'last'")
    for index in indices:
        if _is_sentence_end(text, index):
            return index
    return None


def _safe_cut(text: str, start: int) -> int | None:
    """First index >= ``start`` whose character is not grapheme-
    boundary-sensitive, or None when none exists (no split)."""
    for index in range(start, len(text)):
        if not grapheme_boundary_sensitive(text[index]):
            return index
    return None


def _before_ends_sentence(stripped: str, target: str) -> bool:
    """Whether the window-terminal of the before window (followed by
    whitespace) ended the previous sentence, so the target begins a new
    one and ``pred`` is empty.

    The target is part of the decision: a target that does not start a
    sentence proves the terminal an abbreviation (keep); a target that
    does starts a sentence makes a ``.`` a boundary only when its
    preceding visible word is NOT in the explicit abbreviation set
    (``dr. Novak`` keeps) and is not a cap-cut fragment (keeps).
    ``!``/``?`` have no abbreviation reading.
    """
    core = stripped
    while core and core[-1] in _TERMINALS:
        core = core[:-1]
    term = stripped[-1]
    first = target.lstrip()[:1]
    if not first or not _starts_new_sentence(first):
        return False
    if term == ".":
        word = _preceding_word(core, len(core)).casefold()
        if not word or word in _ABBREVIATIONS:
            return False
    return True


def _after_ends_sentence(after: str, target: str) -> bool:
    """Whether the leading terminal run of the after window ended the
    target's own sentence, so ``za`` keeps only that run.

    The target is part of the decision: when the target's final word is
    in the explicit abbreviation set (``dr`` + ``. Novak``) the terminal
    belongs to the abbreviation, not to the sentence, and the window is
    kept.  Otherwise the run is the sentence's own terminal and the next
    visible word must start a new sentence (uppercase/quote/bracket; a
    digit or lowercase never splits).
    """
    if len(after) < 2 or not _is_whitespace(after[1]):
        return False
    rest = after.lstrip("".join(_TERMINALS)).lstrip()
    if not rest or not _starts_new_sentence(rest[0]):
        return False
    t = target
    while t and t[-1] in _TERMINALS:
        t = t[:-1]
    return _preceding_word(t, len(t)).casefold() not in _ABBREVIATIONS


def trim_gams_context(
    before_target: str, after_target: str, max_codepoints: int, target: str
) -> tuple[str, str]:
    """Bound and sentence-trim the GaMS ``pred``/``za`` context windows.

    Pure and bounded (order 049-a, R3): the inputs are the occurrence's
    own prepared windows (already exact original slices) plus the exact
    target, which the edge rules need to separate a sentence end from
    an abbreviation that crosses the target boundary; the output is
    always a suffix of ``before_target`` and a prefix of ``after_target``
    (no widening, no relocation, no second pass).  Each side is capped
    at ``max_codepoints`` (the smaller of the fixed 240 and the
    configured ``context_codepoints``), then trimmed at the last/first
    conservative sentence end (one shared bounded helper for both
    sides).  Exact Unicode and whitespace adjacent to the target are
    preserved: ``pred`` always ends exactly where the target starts and
    ``za`` always starts exactly where it ends.  When the before window
    ends on a terminal followed by whitespace and the target starts a
    new sentence, ``pred`` is empty - the previous sentence never leaks
    into the current one (an abbreviation edge keeps, failing toward
    more context); when the after window starts on the target's own
    terminal run, ``za`` keeps only that run - the next sentence never
    leaks.  A candidate cut that would strand a grapheme-joining
    character is abandoned (the full capped window is kept) - the
    heuristic fails toward more context, never toward a split grapheme.
    """
    before = before_target
    after = after_target
    if len(before) > max_codepoints:
        # The cap cut can land at a joiner whose partner sits outside
        # the kept suffix: drop the dangling leading joiners.  (The
        # original window edge itself is already cluster-safe: the
        # GaMS edge trim in prepare_targets inspected the actual
        # original at that cut.)
        before = before[-max_codepoints:]
        if before and grapheme_boundary_sensitive(before[0]):
            safe = _safe_cut(before, 1)
            before = before[safe:] if safe is not None else ""
    if len(after) > max_codepoints:
        # The cap cut can land between a base (kept) and its tail
        # joiner (dropped): trim the INCOMPLETE cluster inward so the
        # sent context never carries a bare base; a complete cluster
        # strictly inside the kept prefix is preserved.
        cut = max_codepoints
        while (
            cut > 0
            and cut < len(after_target)
            and grapheme_boundary_sensitive(after_target[cut])
        ):
            cut -= 1
        after = after_target[:cut]
    # --- pred: the side before the target ---
    pred = before
    stripped = before.rstrip()
    if before != stripped and stripped and stripped[-1] in _TERMINALS:
        if _before_ends_sentence(stripped, target):
            # The previous sentence is complete and the target begins a
            # new one: no visible text belongs to the current sentence.
            pred = ""
    else:
        end = _sentence_end_index(before, which="last")
        if end is not None:
            cut = end + 1
            # ``cut`` points at the whitespace after the terminal (the
            # terminal itself ended the previous sentence).  The cut
            # must not strand a grapheme-joining character at the new
            # window edge.
            if cut < len(before) and not grapheme_boundary_sensitive(before[cut]):
                tail = before[cut:]
                if any(not _is_whitespace(ch) for ch in tail):
                    pred = tail
    # --- za: the side after the target ---
    za = after
    if after and after[0] in _TERMINALS:
        if _after_ends_sentence(after, target):
            run_end = 0
            while run_end + 1 < len(after) and after[run_end + 1] in _TERMINALS:
                run_end += 1
            # The cut must not strand a grapheme-joining character at
            # the new window edge.
            if not grapheme_boundary_sensitive(after[run_end + 1]):
                za = after[: run_end + 1]
    else:
        start = _sentence_end_index(after, which="first")
        # ``za`` keeps the terminal (it ends the current sentence); the
        # character after the cut must not be a stranded
        # grapheme-joiner.
        if start is not None and not grapheme_boundary_sensitive(after[start + 1]):
            za = after[: start + 1]
    return pred, za


def build_gams_content(
    pred: str,
    izraz: str,
    za: str,
    moznosti: Sequence[str] = (),
) -> str:
    """One compact UTF-8 JSON GaMS message content (pure builder).

    The inner keys are exactly ``pred``, ``izraz``, ``za``, ``moznosti``
    in that order (order 049-a, R2): bounded context, the exact target
    expression, bounded following context, and 0-4 DISTINCT nonblank
    local alternatives each different from the original ``izraz`` (the
    call default is the empty array - alternatives are never invented
    here; on the enabled [coleslaw] route, order 050-a R4, the caller
    passes the target's bounded attested alternatives and they are
    serialized as-is).  Each alternative carries the normal
    replacement lexical bounds.
    """
    if type(pred) is not str or type(izraz) is not str or type(za) is not str:
        raise ValueError("gams context fields must be strings")
    if not izraz:
        raise ValueError("gams target expression must be nonempty")
    alternatives: list[str] = []
    for item in moznosti:
        if type(item) is not str or not item.strip():
            raise ValueError("gams alternatives must be nonblank strings")
        if item == izraz:
            raise ValueError("gams alternative equals the original target")
        if item in alternatives:
            raise ValueError("gams alternatives must be distinct")
        if len(item) > REVIEW_BATCH_MAX_REPLACEMENT_CODEPOINTS:
            raise ValueError("gams alternative exceeds the replacement bound")
        if len(item.split()) > REVIEW_BATCH_MAX_REPLACEMENT_WORDS:
            raise ValueError("gams alternative exceeds the word bound")
        alternatives.append(item)
    if len(alternatives) > GAMS_MAX_ALTERNATIVES:
        raise ValueError("gams alternatives exceed the bound")
    return json.dumps(
        {"pred": pred, "izraz": izraz, "za": za, "moznosti": alternatives},
        ensure_ascii=False,
        separators=(",", ":"),
    )


def _gams_usage(value: object) -> BatchUsage | None:
    """Actual chat-completion usage, or None (unknown) when invalid.

    ``prompt_tokens``/``completion_tokens``/``total_tokens`` must each
    be a nonnegative int (bool is not an int); anything else leaves the
    usage explicitly unknown, never zero (order 049-a, R4).
    """
    if not isinstance(value, dict):
        return None
    tokens: list[int] = []
    for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
        item = value.get(key)
        if type(item) is not int or item < 0:
            return None
        tokens.append(item)
    return BatchUsage(tokens[0], tokens[1], tokens[2])


def parse_gams_envelope(
    envelope: dict[str, object], supplied_id: str, original: str
) -> BatchResult:
    """Strictly parse one completed GaMS chat-completion envelope.

    Admits exactly one choice with ``finish_reason == "stop"`` carrying
    one assistant message whose string ``content`` is exactly the
    bounded JSON object ``{"replacement": null|str}`` (the shared
    strict parser rejects fences, duplicate keys, nonfinite numbers,
    truncation and trailing prose).  Refusals and tool/function output
    are unsupported.  ``null`` is a keep; a valid nonblank string is a
    proposal bound to ``supplied_id`` only (no supplied offsets) after
    the normal replacement bounds; a string identical to the original
    target is a no-op and keeps.  Usage is carried separately or stays
    explicitly unknown.
    """
    usage = None
    if "usage" in envelope:
        usage = _gams_usage(envelope["usage"])
    choices = envelope.get("choices")
    if not isinstance(choices, list) or len(choices) != 1:
        raise BatchError("REVIEW_OUTPUT_COUNT")
    choice = choices[0]
    if not isinstance(choice, dict):
        raise BatchError("REVIEW_UNSUPPORTED_OUTPUT")
    for tool_key in ("tool_calls", "function_call"):
        if tool_key in choice:
            raise BatchError("REVIEW_UNSUPPORTED_OUTPUT")
    if choice.get("finish_reason") != "stop":
        raise BatchError("REVIEW_NOT_COMPLETED")
    message = choice.get("message")
    if not isinstance(message, dict):
        raise BatchError("REVIEW_UNSUPPORTED_OUTPUT")
    if message.get("role") != "assistant":
        raise BatchError("REVIEW_UNSUPPORTED_OUTPUT")
    for tool_key in ("tool_calls", "function_call"):
        if tool_key in message:
            raise BatchError("REVIEW_UNSUPPORTED_OUTPUT")
    if message.get("refusal") is not None:
        raise BatchError("REVIEW_UNSUPPORTED_OUTPUT")
    content = message.get("content")
    if type(content) is not str:
        raise BatchError("REVIEW_UNSUPPORTED_OUTPUT")
    if len(content) > REVIEW_BATCH_MAX_PROPOSAL_JSON_CODEPOINTS:
        raise BatchError("REVIEW_OUTPUT_OVERSIZE")
    inner = strict_json_object(content)
    if set(inner) != {"replacement"}:
        raise BatchError("REVIEW_SCHEMA")
    replacement = inner["replacement"]
    if replacement is None:
        proposal = BatchProposal(supplied_id, True, None, False)
    else:
        if type(replacement) is not str or not replacement.strip():
            raise BatchError("REVIEW_SCHEMA")
        if replacement == original:
            # Identity is a no-op: keep, never an identity edit.
            proposal = BatchProposal(supplied_id, True, None, False)
        else:
            if len(replacement) > REVIEW_BATCH_MAX_REPLACEMENT_CODEPOINTS:
                raise BatchError("REVIEW_REPLACEMENT_OVERSIZE")
            if len(replacement.split()) > REVIEW_BATCH_MAX_REPLACEMENT_WORDS:
                raise BatchError("REVIEW_REPLACEMENT_OVERSIZE")
            proposal = BatchProposal(supplied_id, False, replacement, False)
    return BatchResult({supplied_id: proposal}, usage)


def gams_chat_path(base_path: str) -> str:
    """The one Chat Completions endpoint path below the validated base."""
    return base_path.rstrip("/") + "/chat/completions"


class GamsReviewer:
    """The optional single-target GaMS Chat Completions reviewer.

    Constructor (order 049-a, R1 primary wire):
    ``GamsReviewer(base_url, model, *, api_key, policy)``.  The base URL
    must be an explicit HTTP(S) base ending ``/v1`` without userinfo,
    query or fragment; the model is the operator-chosen nonblank alias;
    the ONLY credential is the explicitly supplied ``api_key`` (the
    caller's ``GAMS_API_KEY`` environment value) - no Qwen/profile/client
    key inheritance, no fallback.  The exchange deadline, output cap and
    byte caps come from the supplied typed review policy; the GaMS wire
    never carries the reviewer instruction text.
    """

    def __init__(
        self,
        base_url: str,
        model: str,
        *,
        api_key: str | None = None,
        policy: ReviewPolicy = DEFAULT_POLICY,
    ):
        parsed = urlparse(base_url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ValueError("gams base URL must be an explicit HTTP(S) URL")
        if parsed.username is not None or parsed.password is not None:
            raise ValueError("gams base URL must not carry userinfo")
        if parsed.query or parsed.fragment:
            raise ValueError("gams base URL must not carry query or fragment")
        base_path = parsed.path.rstrip("/")
        if base_path != "/v1" and not base_path.endswith("/v1"):
            raise ValueError("gams base URL must end with /v1")
        if type(model) is not str or not model or len(model) > API_MAX_MODEL_CODEPOINTS:
            raise ValueError("gams model alias must be a nonblank string")
        if type(api_key) is not str and api_key is not None:
            raise ValueError("gams api key must be a string or absent")
        timeout = policy.timeout_seconds
        if type(timeout) is bool or not isinstance(timeout, (int, float)):
            raise ValueError("reviewer timeout must be a finite positive duration")
        if type(timeout) is int:
            try:
                effective = float(timeout)
            except OverflowError:
                raise ValueError(
                    "reviewer timeout must be a finite positive duration"
                ) from None
        else:
            effective = float(timeout)
        if not math.isfinite(effective) or effective <= 0:
            raise ValueError("reviewer timeout must be a finite positive duration")
        self.scheme = parsed.scheme
        self.host = parsed.hostname
        self.port = parsed.port
        self.base_path = base_path
        self.model = model
        self.timeout = effective
        self.policy = policy
        self.api_key = api_key

    def review_batch(
        self, sentence: str, targets: tuple[BatchTarget, ...]
    ) -> BatchResult:
        """One fresh bounded single-target GaMS exchange.

        ``sentence`` is the completed original answer carried for
        interface symmetry; the occurrence context already serialized
        into the single target is what the wire carries (the sentence
        itself is never duplicated into the request).  Exactly one
        target is required.  The anchored deadline covers worker
        startup, IPC and the child's actual exchange work plus the
        parent's result validation; a late success is a failure and
        there is no automatic retry (order 019-a, requirements 1-2).
        """
        if type(sentence) is not str:
            raise ReviewerError("gams sentence must be a string", reason="REVIEW_SCHEMA")
        if type(targets) is not tuple or len(targets) != 1:
            raise ReviewerError(
                "gams review requires exactly one target", reason="REVIEW_SCHEMA"
            )
        target = targets[0]
        if not isinstance(target, BatchTarget):
            raise ReviewerError(
                "gams review requires exactly one target", reason="REVIEW_SCHEMA"
            )
        deadline = time.monotonic() + self.timeout
        policy = self.policy
        limit = min(REVIEW_BATCH_CONTEXT_CODEPOINTS, policy.context_codepoints)
        pred, za = trim_gams_context(
            target.before_target, target.after_target, limit, target.target
        )
        # Order 050-a, R4: the opt-in COLESLAW attested alternatives
        # ride on the target (empty on every non-COLESLAW route, so
        # the wire stays byte-identical without the index).
        content = build_gams_content(
            pred, target.target, za, target.suggestions
        )
        if len(content) > policy.max_prompt_codepoints:
            raise ReviewerError(
                "gams prompt exceeds bound", reason=REASON_PROMPT_OVERSIZE
            )
        body = json.dumps(
            {
                "model": self.model,
                "messages": [{"role": "user", "content": content}],
                "temperature": 0,
                "max_tokens": min(GAMS_MAX_OUTPUT_TOKENS, policy.max_output_tokens),
                "stream": False,
            },
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
        if len(body) > policy.max_request_bytes:
            raise ReviewerError(
                "gams request exceeds bound", reason=REASON_REQUEST_OVERSIZE
            )
        try:
            result_status, payload = run_review_exchange(
                scheme=self.scheme,
                host=self.host,
                port=self.port,
                path=gams_chat_path(self.base_path),
                body=body,
                auth=self.api_key,
                deadline=deadline,
                worker_path=_GAMS_WORKER_PATH,
                request_max_bytes=policy.max_request_bytes,
                response_max_bytes=policy.max_response_bytes,
            )
        except ReviewTransportError as exc:
            raise ReviewerError(
                "gams HTTP request failed", reason=REASON_HTTP_FAILED
            ) from exc
        if result_status != 200 or len(payload) > policy.max_response_bytes:
            raise ReviewerError(
                "gams HTTP response was not successful", reason=REASON_HTTP_NOT_OK
            )
        try:
            decoded = payload.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ReviewerError(
                "gams response is not valid UTF-8", reason=REASON_INVALID_ENCODING
            ) from exc
        try:
            envelope = strict_json_object(decoded)
        except BatchError as exc:
            raise ReviewerError(
                "gams response is not a JSON object", reason=exc.reason
            ) from exc
        try:
            batch_result = parse_gams_envelope(envelope, target.id, target.target)
        except BatchError as exc:
            raise ReviewerError(
                "gams batch response is not acceptable", reason=exc.reason
            ) from exc
        # The anchored deadline is rechecked after the parent's own
        # result validation, before transferring the result (order
        # 019-a, requirement 1).
        if time.monotonic() >= deadline:
            raise ReviewerError(
                "gams HTTP request failed", reason=REASON_HTTP_FAILED
            )
        return batch_result

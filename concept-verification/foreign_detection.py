"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE.
COLESLAW foreign-word route (order 051-a, R2).

The demonstrated spelling gate plus Hunspell/Apertium foreign-word
route over one isolated lowercase word at a time: when the Croatian
dictionary knows the word, the Slovenian dictionary does not, and the
hbs-slv pipeline yields a different one-word Slovenian translation,
the translation rides the opt-in GaMS ``moznosti`` array; the spelling
gate offers the attested close-spelling alternatives for a word that
is UNKNOWN in the court index (the demonstrated "missing original,
attested replacement" filter).  The second attested form of the same
unambiguous lemma/POS (the demonstrated lemma relaxation) re-enters as
a recheck option at composed validation.

The tools are operator-provided and explicitly validated at startup
(``[foreign]``); they are invoked ONLY through bounded local
subprocesses: an argv array (never a shell), one isolated word per
call on stdin, a bounded stdout read and a hard timeout.  One
cumulative :data:`FOREIGN_SCAN_BUDGET_SECONDS` monotonic deadline per
``foreign_candidates`` pass is shared by every child of it, passed to
every child unchanged (each child's timeout is the remaining budget;
exhaustion is the same auxiliary failure).  Order 054-a, R2: the
pure dictionary-KNOWN checks of a scan are batched into at most two
real Hunspell list-mode calls (one per dictionary) over the unique
eligible words in source order; a legal token that is unsafe for the
line-based bulk protocol (not a unique alphabetic unit) keeps the
existing single-token analyze check with the same shared deadline.
Order 055-a, R4: the scan's Slovenian list-mode verdict now covers
EVERY unique eligible alphabetic word (not only the Croatian-known
subset), and a dictionary-PROVEN Slovenian-known same-language word
never acquires a spelling suggestion from COLESLAW legal-domain
rarity alone; the attested close-spelling gate stays reserved for a
form the actual scan does not prove Slovenian-known, and missing
evidence is never an implicit misspelling.

No
CLASSLA
runtime, no raw corpus text, no experimental log; an operational tool
failure raises :class:`ForeignToolError` and the engine preserves the
completed original with zero edits (the same fail-closed boundary as
the COLESLAW lookup).

Order 051-b, R1: the Hunspell selector is the COLOCATED COMMON STEM
of the validated operator pair (an extension-carrying selector is
rejected at startup and by the tool itself), and the single-input
analyze verdict is parsed strictly - the ``*`` acceptance marker,
the ``& ``/``# `` negative verdicts - with every malformed result
failing closed.
"""

from __future__ import annotations

import os
import select
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from coleslaw_index import ColeslawIndex
from detector import Candidate, Token, _between_is_open
from grammar_detection import _eligible_unit
from protected import Interval
from protection_policy import DEFAULT_PROTECTION_POLICY, ProtectionPolicy
from review_policy import (
    FOREIGN_TOOL_MAX_OUTPUT_BYTES,
    FOREIGN_TOOL_TIMEOUT_SECONDS,
    ForeignPolicy,
)
from runtime_detection import _clean_coleslaw_suggestions

# Fixed score of a foreign-route candidate (order 051-a, R2/R3): above
# every legacy detector score, exactly as the other domain routes.
FOREIGN_SCORE = 1.1
# Bounded option surface (order 050-a/051-a): at most four distinct
# local alternatives per target.
MAX_FOREIGN_OPTIONS = 4
# A lemma-relaxation variant must be attested in at least this many
# distinct documents (the demonstrated "both attested twice" rule,
# through the index's document support).
VARIANT_MIN_DOCS = 2

# One cumulative monotonic budget per optional foreign tool SCAN
# (order 051-a, R5): the whole ``foreign_candidates`` pass - every
# child of every distinct word - shares ONE deadline started before
# the token loop and passed to every word unchanged; each child's
# timeout is the REMAINING budget, and exhaustion is the auxiliary
# tool failure (fail-closed).  Standalone callers (no deadline, e.g.
# the composed-view recheck) keep the per-child
# ``FOREIGN_TOOL_TIMEOUT_SECONDS`` bound only.
FOREIGN_SCAN_BUDGET_SECONDS = 10.0

FOREIGN_TOOL_FAILED = "FOREIGN_TOOL_FAILED"


class ForeignToolError(RuntimeError):
    """One bounded operational foreign-tool failure.

    Fixed content-free label; the exception content, the word and the
    tool output are never echoed."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _child_timeout(deadline: float | None) -> float:
    """The hard timeout of ONE child under one scan budget
    (order 051-a, R5): the full per-child limit for callers outside a
    scan; inside a scan (``deadline`` set) the REMAINING cumulative
    budget, never above the per-child limit.  An exhausted budget is
    the existing auxiliary tool failure - the route fails closed -
    never a zero-timeout spawn."""
    if deadline is None:
        return FOREIGN_TOOL_TIMEOUT_SECONDS
    remaining = deadline - time.monotonic()
    if remaining <= 0.0:
        raise ForeignToolError(FOREIGN_TOOL_FAILED)
    return min(FOREIGN_TOOL_TIMEOUT_SECONDS, remaining)


# Structural prefixes of the single-input analyze-mode version
# banner (Hunspell 1.7.x prints at most one such line before the
# verdict, e.g. the "@(#)" ispell-compatibility line).
_BANNER_PREFIXES = ("@(#)", "Hunspell")


def _hunspell_selector(aff_path: str, dic_path: str) -> str:
    """The real Hunspell dictionary selector for ONE validated
    operator pair (order 051-b, R1): the colocated COMMON STEM of the
    ``.aff``/``.dic`` pair - Hunspell 1.7.x rejects a selector that
    carries the ``.dic`` extension.  A pair whose colocated common
    stem is unprovable is the auxiliary tool failure (fail-closed),
    never a guessed path."""
    aff = Path(aff_path)
    dic = Path(dic_path)
    if (
        aff.suffix != ".aff"
        or dic.suffix != ".dic"
        or aff.parent != dic.parent
        or aff.stem != dic.stem
    ):
        raise ForeignToolError(FOREIGN_TOOL_FAILED)
    return str(aff.with_suffix(""))


def _parse_analyze_verdict(out: str, word: str) -> bool:
    """The strict single-input analyze-mode verdict for ONE isolated
    word (order 051-b, R1, real Hunspell 1.7.x markers): the
    acceptance marker is a lone ``*`` line; the negative verdict is a
    ``& <word> ...`` line (suggestions present) or a ``# <word> 0``
    line (none); at most one structural version banner line precedes
    EXACTLY ONE verdict line.  Anything else - empty output, extra
    lines, a verdict naming another word - is a malformed result: the
    existing auxiliary tool failure (fail-closed)."""
    lines = out.splitlines()
    if lines and lines[0].lstrip().startswith(_BANNER_PREFIXES):
        lines = lines[1:]
    while lines and not lines[-1].strip():
        lines = lines[:-1]
    if len(lines) != 1:
        raise ForeignToolError(FOREIGN_TOOL_FAILED)
    verdict = lines[0].strip()
    if verdict == "*":
        return True
    if verdict.startswith("& ") or verdict.startswith("# "):
        if not verdict.split(" ", 1)[1].startswith(word + " "):
            raise ForeignToolError(FOREIGN_TOOL_FAILED)
        return False
    raise ForeignToolError(FOREIGN_TOOL_FAILED)


def _run_bounded(
    argv: list[str],
    payload: str,
    env_extra: dict[str, str] | None,
    deadline: float | None = None,
    strict_exit: bool = False,
) -> str:
    """One bounded local subprocess (order 051-a, R3/R5): argv array,
    no shell, the single payload on stdin, bounded stdout, hard
    timeout.  When the call sits inside one foreign tool scan
    (``deadline`` set) the child shares the scan's remaining
    cumulative budget; outside a scan the per-child limit alone
    bounds it.  Any operational failure is
    :class:`ForeignToolError`.

    Order 051-c, R1: ``strict_exit`` stages (the Apertium pipeline)
    treat EVERY nonzero exit as an operational failure; the default
    keeps the Hunspell tolerance (exit 1 is a dictionary verdict, not
    a stage failure)."""
    env = dict(os.environ)
    if env_extra:
        env.update(env_extra)
    try:
        proc = subprocess.run(
            argv,
            input=payload.encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=_child_timeout(deadline),
            env=env,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        raise ForeignToolError(FOREIGN_TOOL_FAILED) from None
    ok_exits = (0,) if strict_exit else (0, 1)
    if proc.returncode not in ok_exits:
        # A nonzero Apertium stage exit is an operational failure
        # (order 051-c, R1); for Hunspell, exit 1 is a dictionary
        # verdict, not a tool failure.
        raise ForeignToolError(FOREIGN_TOOL_FAILED)
    raw = proc.stdout[:FOREIGN_TOOL_MAX_OUTPUT_BYTES]
    return raw.decode("utf-8", errors="replace")


def _run_bounded_batch(
    argv: list[str],
    payload: str,
    deadline: float | None = None,
) -> str:
    """One bounded Hunspell list-mode child with a HARD capture
    (order 054-a, R2): the payload is handed to the child through a
    scoped temporary REGULAR FILE, so the write cannot deadlock on a
    full pipe before any timeout, and the reader stops as soon as
    the capture holds the max output bytes plus one - a longer
    stream is a truncated verdict and the existing auxiliary tool
    failure, never an unbounded buffer (the historical single-input
    runner keeps its semantics unchanged).  The hard timeout is the
    REMAINING shared budget inside a scan and the per-child limit
    outside one, enforced while reading.  List mode accepts exit 0
    ONLY: the real Hunspell exits 1 with EMPTY stdout for a missing
    dictionary, which must be the tool failure, never an all-known
    verdict.  Any spawn failure, deadline exhaustion, over-bound
    capture or nonzero exit is the same content-free tool failure."""
    timeout = _child_timeout(deadline)
    env = dict(os.environ)
    captured: bytearray = bytearray()
    limit = FOREIGN_TOOL_MAX_OUTPUT_BYTES + 1

    def _remaining() -> float:
        # The same deadline AFTER startup (order 054-a review): the
        # time the child spent on setup consumes the shared budget.
        if deadline is None:
            return timeout
        return min(timeout, deadline - time.monotonic())

    try:
        with tempfile.TemporaryFile() as stdin_file:
            stdin_file.write(payload.encode("utf-8"))
            stdin_file.seek(0)
            try:
                proc = subprocess.Popen(
                    argv,
                    stdin=stdin_file,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    env=env,
                )
            except OSError:
                raise ForeignToolError(FOREIGN_TOOL_FAILED) from None
            try:
                fd = proc.stdout.fileno()
                while len(captured) < limit:
                    remaining = _remaining()
                    if remaining <= 0:
                        raise ForeignToolError(FOREIGN_TOOL_FAILED)
                    ready, _, _ = select.select([fd], [], [], remaining)
                    if not ready:
                        raise ForeignToolError(FOREIGN_TOOL_FAILED)
                    chunk = os.read(fd, limit - len(captured))
                    if not chunk:
                        break
                    captured.extend(chunk)
                if len(captured) > FOREIGN_TOOL_MAX_OUTPUT_BYTES:
                    raise ForeignToolError(FOREIGN_TOOL_FAILED)
                if proc.wait(timeout=max(_remaining(), 0.0)) != 0:
                    raise ForeignToolError(FOREIGN_TOOL_FAILED)
            except (OSError, ValueError, subprocess.SubprocessError):
                raise ForeignToolError(FOREIGN_TOOL_FAILED) from None
            finally:
                if proc.stdout is not None:
                    proc.stdout.close()
                if proc.poll() is None:
                    proc.kill()
                proc.wait()
    except OSError:
        # The temporary payload file path (create/write/seek) is the
        # same auxiliary failure, never a raw OS error.
        raise ForeignToolError(FOREIGN_TOOL_FAILED) from None
    return captured.decode("utf-8", errors="replace")


def _hunspell_known(
    hunspell_path: str,
    selector: str,
    word: str,
    deadline: float | None = None,
) -> bool:
    """True iff the isolated word is known to the Hunspell dictionary
    named by the validated colocated stem ``selector`` (order 051-b,
    R1): one bounded single-input analyze call and the strict real
    marker parse - the ``*`` acceptance marker, the ``& ``/``# ``
    negative verdicts; a malformed result or tool failure is
    fail-closed."""
    out = _run_bounded(
        [hunspell_path, "-d", selector, "-a"], word, None, deadline
    )
    return _parse_analyze_verdict(out, word)


def _hunspell_unknown_batch(
    hunspell_path: str,
    selector: str,
    words: tuple[str, ...],
    deadline: float | None = None,
) -> frozenset[str]:
    """The bulk list-mode verdict (order 054-a, R2): ONE bounded
    ``hunspell -d SELECTOR -l`` call per bounded chunk of the unique
    eligible words - one line each, source order, nothing else on
    stdin.  List mode echoes exactly the input units NOT in the
    dictionary, so the known set is the complement: the same verdict
    the single-input analyze protocol derives per word, in list calls
    per dictionary per scan instead of one child per word.  Each
    chunk is bounded so its WORST-CASE echo (every input unit
    unknown) fits the max output bytes including newlines - valid
    analysis-sized input stays supported, and any over-bound capture
    is a truncated verdict.  The strict parse accepts only exact
    deduplicated input units validated against the CURRENT chunk: an
    unexpected line, a repeated echo, a missing final line
    terminator, a capture past the output bound or any operational
    failure is the existing content-free tool failure - never a
    partial verdict."""
    if not words:
        return frozenset()
    chunks: list[tuple[str, ...]] = []
    current: list[str] = []
    size = 0
    for word in words:
        line = len(word.encode("utf-8")) + 1
        if current and size + line > FOREIGN_TOOL_MAX_OUTPUT_BYTES:
            chunks.append(tuple(current))
            current = []
            size = 0
        current.append(word)
        size += line
    chunks.append(tuple(current))
    echoed: set[str] = set()
    for chunk in chunks:
        payload = "\n".join(chunk) + "\n"
        out = _run_bounded_batch(
            [hunspell_path, "-d", selector, "-l"], payload, deadline
        )
        if out and not out.endswith("\n"):
            # A final line without its terminator is a truncated
            # stream.
            raise ForeignToolError(FOREIGN_TOOL_FAILED)
        chunk_set = set(chunk)
        for line in out.splitlines():
            if line not in chunk_set or line in echoed:
                raise ForeignToolError(FOREIGN_TOOL_FAILED)
            echoed.add(line)
    return frozenset(echoed)


def _apertium_translations(
    bin_dir: str, data_dir: str, word: str, deadline: float | None = None
) -> tuple[str, ...]:
    """The bounded hbs-slv pipeline for ONE isolated word: the distinct
    lowercase Slovenian surface forms the chain yields (the input form
    itself excluded).  Any stage failure is a tool failure.

    Order 051-c, R1: the configured bin directory prefixes the
    EXECUTABLE ONLY - option tokens and the absolute data paths are
    passed verbatim (real lt-proc/cg-proc reject a path-prefixed
    ``-w``), the generator stage carries the lt-proc generation flag
    ``-g``, and every nonzero stage exit is an operational failure."""
    ap = os.path.join(data_dir, "apertium-hbs-slv")
    if not os.path.isdir(ap):
        raise ForeignToolError(FOREIGN_TOOL_FAILED)

    def stage(executable: str, *args: str) -> list[str]:
        return [os.path.join(bin_dir, executable), *args]

    pipeline: list[list[str]] = [
        stage("lt-proc", "-w", os.path.join(ap, "hbs-slv.automorf.bin")),
        stage("cg-proc", "-w", "-1", "-n", os.path.join(ap, "hbs-slv.rlx.bin")),
        stage("apertium-pretransfer"),
        stage("lt-proc", "-b", os.path.join(ap, "hbs-slv.autobil.bin")),
        stage("lrx-proc", os.path.join(ap, "hbs-slv.autolex.bin")),
        stage(
            "apertium-transfer",
            "-b",
            os.path.join(ap, "apertium-hbs-slv.hbs-slv.t1x"),
            os.path.join(ap, "hbs-slv.t1x.bin"),
        ),
        stage(
            "apertium-interchunk",
            os.path.join(ap, "apertium-hbs-slv.hbs-slv.t2x"),
            os.path.join(ap, "hbs-slv.t2x.bin"),
        ),
        stage(
            "apertium-postchunk",
            os.path.join(ap, "apertium-hbs-slv.hbs-slv.t3x"),
            os.path.join(ap, "hbs-slv.t3x.bin"),
        ),
        stage("lt-proc", "-g", os.path.join(ap, "hbs-slv.autogen.bin")),
        stage("lt-proc", "-p", os.path.join(ap, "hbs-slv.autopgen.bin")),
    ]
    data = word + "\n"
    for argv in pipeline:
        data = _run_bounded(argv, data, None, deadline, strict_exit=True)
    forms: set[str] = set()
    for line in data.splitlines():
        body = line.strip()
        if not body:
            continue
        form = body.split("/", 1)[0].strip().casefold()
        if form and form != word and form.isalpha():
            forms.add(form)
    return tuple(sorted(forms))


@dataclass(frozen=True)
class ForeignRoute:
    """The enabled foreign route: the v2 index plus the validated
    operator tool/data selection (order 051-a, R2)."""

    index: ColeslawIndex
    policy: ForeignPolicy


def _lemma_variants(index: ColeslawIndex, form: str) -> tuple[str, ...]:
    """The demonstrated lemma relaxation: the other attested forms of
    the same UNAMBIGUOUS (lemma, POS) group, each attested in at least
    :data:`VARIANT_MIN_DOCS` distinct documents, excluding the form
    itself.  Ambiguous groups (more than one lemma/POS) abstain."""
    rows = index.analyses(form)
    groups: set[tuple[str, str]] = {(r.lemma, r.upos) for r in rows}
    if len(groups) != 1:
        return ()
    (lemma, upos) = next(iter(groups))
    variants: list[tuple[int, int, str]] = []
    for cand, _feats, occ in index.inflections(lemma, upos, min_occurrences=1):
        if cand == form:
            continue
        # Document support of the candidate within this group is
        # attested through the form's own distribution rows; a form
        # absent from the distribution of this group is not a variant.
        group_docs = sum(r.documents for r in index.analyses(cand) if r.upos == upos)
        if group_docs >= VARIANT_MIN_DOCS:
            variants.append((-group_docs, -occ, cand))
    variants.sort()
    return tuple(v[2] for v in variants)


def foreign_word_options(
    route: ForeignRoute, word: str, deadline: float | None = None
) -> tuple[str, ...]:
    """The bounded option set for ONE isolated lowercase word (the
    demonstrated route, live tools): the hbs-slv translation when the
    Croatian dictionary knows the word, the Slovenian dictionary does
    not and the translation differs from the word; plus the spelling
    gate (attested close spellings) for a word UNKNOWN in the court
    index.  Deterministic, at most :data:`MAX_FOREIGN_OPTIONS`.

    Order 051-a, R5: the caller passes the SHARED scan deadline
    (started once per ``foreign_candidates`` pass and handed to every
    distinct word unchanged); each child's timeout is the remaining
    budget, and exhaustion fails closed before the next child.  A
    standalone call (``deadline`` None - the composed-view recheck)
    keeps the per-child limit only.
    """
    p = route.policy
    # Order 051-b, R1: the real selectors are the validated pairs'
    # colocated common stems (startup refused any incompatible pair).
    hr_selector = _hunspell_selector(p.hr_aff_path, p.hr_dic_path)
    sl_selector = _hunspell_selector(p.sl_aff_path, p.sl_dic_path)
    options: list[str] = []
    try:
        hr_known = _hunspell_known(p.hunspell_path, hr_selector, word, deadline)
    except ForeignToolError:
        raise
    if hr_known:
        sl_known = _hunspell_known(p.hunspell_path, sl_selector, word, deadline)
        if not sl_known:
            translations = _apertium_translations(
                p.apertium_bin_dir, p.apertium_data_dir, word, deadline
            )
            options.extend(translations)
    if not route.index.analyses(word):
        # Spelling gate: the original is missing from the court index;
        # the attested close spellings (index documents >= 2 by
        # contract) are the demonstrated replacement candidates.
        options.extend(route.index.word(word))
    return tuple(dict.fromkeys(options))[:MAX_FOREIGN_OPTIONS]


def _batch_word_options(
    route: ForeignRoute,
    words: tuple[str, ...],
    deadline: float | None,
    slovenian_known: set[str] | None = None,
) -> dict[str, tuple[str, ...]]:
    """The bounded option set for the UNIQUE eligible words of one
    scan (order 054-a, R2): the pure dictionary-known checks are the
    two batch list-mode verdicts (one per dictionary, over the unique
    ALPHABETIC units in source order), and a legal token that is
    unsafe for the line-based bulk protocol keeps the existing
    single-token check (``foreign_word_options``) with the same
    shared deadline.  Order 055-a, R4: the Slovenian verdict is the
    actual scan verdict for EVERY unique eligible alphabetic word,
    and a dictionary-PROVEN Slovenian-known same-language word no
    longer acquires a spelling suggestion from COLESLAW legal-domain
    rarity (the attested close-spelling gate applies only to a form
    the scan does not prove Slovenian-known; missing evidence is
    never an implicit misspelling).  Every other behavior - the
    translation when Croatian knows the word, Slovenian does not,
    the option order and the :data:`MAX_FOREIGN_OPTIONS` bound - is
    the per-word behavior.  ``slovenian_known`` (order 055-a, R4) is
    an optional caller-owned out-set: when supplied, it receives the
    actual Slovenian-known verdicts of THIS scan (request-local
    observation only; ``None`` keeps the historical call shape)."""
    p = route.policy
    hr_selector = _hunspell_selector(p.hr_aff_path, p.hr_dic_path)
    sl_selector = _hunspell_selector(p.sl_aff_path, p.sl_dic_path)
    bulk = tuple(w for w in words if w.isalpha())
    hr_unknown = (
        _hunspell_unknown_batch(p.hunspell_path, hr_selector, bulk, deadline)
        if bulk
        else frozenset()
    )
    # Order 055-a, R4: the Slovenian batch is the scan's ACTUAL
    # known/unknown verdict for EVERY unique eligible alphabetic word
    # (order 054-a ran it over the HR-known subset only) - still ONE
    # list-mode call per dictionary, source order and the same chunk
    # and deadline bounds.
    hr_known = set(bulk) - hr_unknown
    sl_unknown = (
        _hunspell_unknown_batch(p.hunspell_path, sl_selector, bulk, deadline)
        if bulk
        else frozenset()
    )
    sl_known = set(bulk) - sl_unknown
    # Order 055-a, R4: publish the scan's ACTUAL Slovenian-known
    # verdicts into the caller-owned out-set (no tool spawn, no
    # cross-request state on the shared route).
    if slovenian_known is not None:
        slovenian_known.update(sl_known)
    options: dict[str, tuple[str, ...]] = {}
    for word in words:
        if word.isalpha():
            raw: list[str] = []
            if word in hr_known and word in sl_unknown:
                raw.extend(
                    _apertium_translations(
                        p.apertium_bin_dir, p.apertium_data_dir, word, deadline
                    )
                )
            # Order 055-a, R4: a dictionary-PROVEN Slovenian-known
            # same-language word never acquires a spelling suggestion
            # from COLESLAW legal-domain rarity alone; the attested
            # close-spelling gate stays reserved for a form the actual
            # scan does not prove Slovenian-known.  A token without an
            # actual verdict (non-alphabetic, handled below) has no
            # such suppression: missing evidence is never an implicit
            # misspelling, so the historical behavior is unchanged.
            if not route.index.analyses(word) and word not in sl_known:
                raw.extend(route.index.word(word))
            options[word] = tuple(dict.fromkeys(raw))[:MAX_FOREIGN_OPTIONS]
        else:
            # A legal token unsafe for the bulk protocol (order 054-a,
            # R2): the existing single-token check with the same
            # shared deadline.
            options[word] = foreign_word_options(route, word, deadline)
    return options


def foreign_candidates(
    text: str,
    tokens: list[Token],
    intervals: list[Interval],
    route: ForeignRoute,
    policy: ProtectionPolicy = DEFAULT_PROTECTION_POLICY,
    slovenian_known: set[str] | None = None,
) -> list[Candidate]:
    """One bounded pass of the foreign route over the isolated words
    (order 051-a, R2).  Eligibility: an eligible unit (shared lexical /
    maximal-original / grapheme gate, lowercase or titlecase) with the
    open-gap proof to its right-hand neighbor context - the route never
    crosses a protected interval.  Each word is consulted at most once
    (per-text cache); a valid empty option set abstains.

    Order 051-a, R5: ONE cumulative :data:`FOREIGN_SCAN_BUDGET_SECONDS`
    monotonic deadline is shared by EVERY child of the pass - started
    before the token loop and passed to every distinct word unchanged
    (never reset per word); an exhausted budget fails closed before
    the next child spawn.

    Order 054-a, R2: the pure dictionary-known checks of the pass are
    batched into bounded real Hunspell list-mode calls over the
    unique eligible words in source order (one per dictionary); the
    per-occurrence case adaptation, the candidate order, the option
    order and the candidate evidence are the per-word behavior.
    ``slovenian_known`` (order 055-a, R4) is an optional caller-owned
    out-set that receives the ACTUAL Slovenian-known verdicts of this
    pass (freshly cleared first); ``None`` keeps the historical call
    shape."""
    deadline = time.monotonic() + FOREIGN_SCAN_BUDGET_SECONDS
    if slovenian_known is not None:
        slovenian_known.clear()
    occurrences: list[Token] = []
    for i, tok in enumerate(tokens):
        if not _eligible_unit(text, tok, policy):
            continue
        # Isolated word: the left gap (when present) must be the
        # sentence boundary or open whitespace exactly as the
        # demonstrated prototype gated it; a word mid-compound or
        # attached to punctuation never qualifies.
        left_ok = i == 0 or not text[tokens[i - 1].end : tok.start].strip()
        if not left_ok:
            continue
        if i + 1 < len(tokens) and not _between_is_open(
            tok, tokens[i + 1], intervals
        ):
            continue
        occurrences.append(tok)
    if not occurrences:
        return []
    words = tuple(dict.fromkeys(tok.key for tok in occurrences))
    word_options = _batch_word_options(route, words, deadline, slovenian_known)
    candidates: list[Candidate] = []
    for tok in occurrences:
        # Per-occurrence case adaptation from THIS token's surface
        # (order 054-a, R2 review): the raw options are looked up once
        # per word key - mixed-case duplicates included - and the
        # title-case is re-applied for every occurrence.
        adapted = []
        for option in word_options[tok.key]:
            if tok.text.istitle():
                option = option[0].upper() + option[1:]
            adapted.append(option)
        options = _clean_coleslaw_suggestions(
            tuple(dict.fromkeys(adapted))[:MAX_FOREIGN_OPTIONS], tok.text
        )
        if not options:
            continue
        candidates.append(
            Candidate(
                tok.start,
                tok.end,
                tok.text,
                FOREIGN_SCORE,
                {
                    "foreign_route": True,
                    "coleslaw_suggestions": options,
                },
            )
        )
    return candidates


def rederive_foreign(
    text: str,
    start: int,
    end: int,
    route: ForeignRoute,
    intervals: list[Interval],
    policy: ProtectionPolicy = DEFAULT_PROTECTION_POLICY,
) -> tuple[str, ...]:
    """The recheck after interacting edits for one foreign target in
    the composed view (order 051-a, R2): re-derive the word's options
    in the view plus the demonstrated lemma relaxation (the other
    attested forms of the same unambiguous lemma/POS).  ``()`` when
    the word no longer produces any option."""
    from detector import tokenize

    view_tokens = tokenize(text, intervals)
    token = next(
        (t for t in view_tokens if t.start == start and t.end == end), None
    )
    if token is None:
        return ()
    word = token.key
    options: list[str] = []
    try:
        options = list(foreign_word_options(route, word))
    except ForeignToolError:
        # A tool failure at recheck is the same fail-closed boundary:
        # the engine preserves the completed original (the caller
        # treats it as an operational lookup failure).
        raise
    for option in list(options):
        options.extend(_lemma_variants(route.index, option))
    return tuple(dict.fromkeys(options))[:MAX_FOREIGN_OPTIONS]

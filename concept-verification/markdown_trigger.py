r"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE.
Request-scoped runtime Markdown trigger (order 053-b).

Pure, content-bounded helper for the optional per-request display
directive: one exact configured token standing ALONE on a line of the
latest user text message activates the delivered-answer Markdown
display for that single request.  The module performs no transport,
no corpus access and no mutation beyond the caller-provided request
object (which the caller re-serializes and forwards); every
unmatched, unsupported or unparseable input is reported by returning
``None`` so the caller forwards the ORIGINAL bytes unchanged.

Exact matching rules (order 053-b, R2):

* Only the LATEST ``user`` message is scanned: the string ``input``
  of a Responses request, the content of the last user message of a
  Responses message list (string or ``input_text`` parts) or the
  content of the last user message of a Chat Completions ``messages``
  list (string or ``text`` parts).  Older messages, developer/system/
  assistant/tool content and every other field are never scanned.
* A line triggers only when the line (without its terminator) EQUALS
  the token exactly: token substrings, leading/trailing whitespace and
  quoted (blockquote) lines never trigger.  Line terminators are
  ``\n`` and ``\r\n`` (CRLF is a real terminator and the surrounding
  bytes are preserved); a bare ``\r`` is never a terminator, so a
  directive followed by ``\r`` alone is not an exact line.
* Fenced code blocks never trigger: a fence is opened by a run of
  three or more backticks or tildes and closed only by a run of the
  SAME character, at least as long as the opening run, with nothing
  but the run on the line (a shorter unlike run is content).
* A bare token line following a quoted (blockquote) paragraph is a
  lazy continuation inside the BlockQuote (Pandoc/CommonMark): it is
  skipped until an empty line or a clearly new block (heading, list
  item, fence or another quote) ends the quoted paragraph.  A blank
  line gives an unambiguous standalone directive afterwards.  Quoted
  lines themselves ("> ...") never trigger, and an empty quote line
  (">") breaks the quoted paragraph.  HTML-like lines (starting with
  "<") keep the skip state (a conservative HTML-block reading).
  Normal prose lines (no quote context) keep the plain exact-line
  trigger.
* Every exact directive line in that one message is removed
  (deterministic and idempotent): the line plus one adjacent line
  terminator (the trailing one when present, else the immediately
  preceding one).
"""

from __future__ import annotations

import json
import re

USER_ROLE = "user"
RESPONSES_INPUT_TEXT = "input_text"
CHAT_TEXT = "text"
FLAVOR_RESPONSES = "responses"
FLAVOR_CHAT = "chat"
_FLAVORS = frozenset({FLAVOR_RESPONSES, FLAVOR_CHAT})

#: A clearly new block that ends a quoted paragraph: an ATX heading or
#: a list item marker (a fence and a quote are handled by their own
#: state before this check).
_NEW_BLOCK_RE = re.compile(r"(#{1,6}|[-+*]|\d{1,9}[.)])\s|\A(#{1,6}|\d{1,9}[.)]|[-+*])\Z")


def _segments(text: str) -> list[tuple[str, str]]:
    """Split ``text`` into ``(line, terminator)`` pairs where the
    terminator is ``"\\r\\n"``, ``"\\n"`` or ``""`` (the final line).
    Dropping a line and re-joining the pairs preserves every
    surrounding byte."""
    segments: list[tuple[str, str]] = []
    start = 0
    i = 0
    length = len(text)
    while i < length:
        char = text[i]
        if char == "\n":
            segments.append((text[start:i], "\n"))
            i += 1
            start = i
        elif char == "\r" and i + 1 < length and text[i + 1] == "\n":
            segments.append((text[start:i], "\r\n"))
            i += 2
            start = i
        else:
            i += 1
    segments.append((text[start:], ""))
    return segments


def _fence_info(stripped: str) -> tuple[str, int] | None:
    """``(character, run length)`` when the line opens a code fence
    (a run of three or more backticks or tildes), else ``None``."""
    if not stripped:
        return None
    char = stripped[0]
    if char not in "`~":
        return None
    run = 0
    for c in stripped:
        if c != char:
            break
        run += 1
    if run < 3:
        return None
    return char, run


def _strip_directive_lines(text: str, token: str) -> str | None:
    """Return ``text`` with every exact directive line removed, or
    ``None`` when no line triggers (the caller then keeps the original
    bytes).  See the module docstring for the exact line rules."""
    if token not in text:
        return None
    marked: list[tuple[str, str, bool]] = []  # (line, term, dropped)
    fence: tuple[str, int] | None = None
    quoted_paragraph = False
    for line, term in _segments(text):
        stripped = line.lstrip()
        if stripped == "":
            # An empty line is an unambiguous block boundary.
            quoted_paragraph = False
            marked.append((line, term, False))
            continue
        if fence is not None:
            # A fence closes only on the same character with a run at
            # least as long as the opener and nothing after the run:
            # a shorter or unlike run is content of the open block.
            info = _fence_info(stripped)
            if (
                info is not None
                and info[0] == fence[0]
                and info[1] >= fence[1]
                and stripped == fence[0] * info[1]
            ):
                fence = None
                quoted_paragraph = False
            marked.append((line, term, False))
            continue
        info = _fence_info(stripped)
        if info is not None:
            # A fence is a new block: it ends any quoted paragraph and
            # stays open (no trigger inside) until its matching closer.
            fence = info
            quoted_paragraph = False
            marked.append((line, term, False))
            continue
        if stripped.startswith(">"):
            inner = stripped[1:]
            if inner.startswith(" "):
                inner = inner[1:]
            # A content line continues the quoted paragraph (a bare
            # following line is its lazy continuation); an empty
            # quote line breaks it.  A quote line never triggers.
            quoted_paragraph = inner.strip() != ""
            marked.append((line, term, False))
            continue
        if quoted_paragraph:
            if _NEW_BLOCK_RE.match(stripped) is None:
                # Lazy continuation of the quoted paragraph (or an
                # HTML-like line): never a standalone directive.
                marked.append((line, term, False))
                continue
            quoted_paragraph = False
        if line == token:
            marked.append((line, term, True))
            continue
        marked.append((line, term, False))
    if not any(dropped for _line, _term, dropped in marked):
        return None
    out: list[tuple[str, str]] = []
    for line, term, dropped in marked:
        if dropped:
            # A trailing directive without its own terminator removes
            # the immediately preceding terminator instead.
            if term == "" and out and out[-1][1]:
                out[-1] = (out[-1][0], "")
            continue
        out.append((line, term))
    return "".join(line + term for line, term in out)


def _latest_user_text_sources(request: dict, flavor: str) -> list[tuple[object, str]]:
    """Mutable ``(container, key)`` pairs of the latest user text of
    ``request`` for one supported flavor, or ``[]`` when the input is
    not a supported plain user text shape.  The pairs reference the
    actual parsed containers so an in-place rewrite re-serializes the
    exact changed request."""
    if flavor == FLAVOR_RESPONSES:
        value = request.get("input")
        if type(value) is str:
            return [(request, "input")]
        if not isinstance(value, list):
            return []
        messages: list[object] = value
    else:
        value = request.get("messages")
        if not isinstance(value, list):
            return []
        messages = value
    latest: dict | None = None
    for message in messages:
        if isinstance(message, dict) and message.get("role") == USER_ROLE:
            latest = message
    if latest is None:
        return []
    content = latest.get("content")
    if type(content) is str:
        return [(latest, "content")]
    if not isinstance(content, list):
        return []
    part_type = RESPONSES_INPUT_TEXT if flavor == FLAVOR_RESPONSES else CHAT_TEXT
    pairs: list[tuple[object, str]] = []
    for part in content:
        if (
            isinstance(part, dict)
            and part.get("type") == part_type
            and type(part.get("text")) is str
        ):
            pairs.append((part, "text"))
    return pairs


def strip_latest_user_directive(
    request: dict, token: str, flavor: str
) -> bytes | None:
    """Rewrite the latest user text of one parsed request in place when
    at least one exact directive line matches; return the re-serialized
    request (UTF-8 JSON, ``ensure_ascii=False``, compact separators,
    key order and every other field preserved) or ``None`` when nothing
    changed.  Lone-surrogate fallback mirrors the proxy's existing
    serialization (order 035-c, R6)."""
    if flavor not in _FLAVORS:
        return None
    sources = _latest_user_text_sources(request, flavor)
    if not sources:
        return None
    changed = False
    for container, key in sources:
        stripped = _strip_directive_lines(container[key], token)
        if stripped is not None:
            container[key] = stripped
            changed = True
    if not changed:
        return None
    try:
        return json.dumps(request, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    except UnicodeEncodeError:
        return json.dumps(request, ensure_ascii=True, separators=(",", ":")).encode("utf-8")

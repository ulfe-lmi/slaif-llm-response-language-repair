"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE.

Order 053-a, R4: a small local demonstration of the opt-in delivered-
answer Markdown marking.  No remote deployment, no model call, no
network: the ACTUAL transform pipeline (transform_json and
transform_sse) runs offline over one synthetic completed answer with
a fake repair and a fake complete details ledger, and the real shared
display finalization hook (proxy._display_hook_for) inserts the
documented emphasis delimiters (bold italic on the accepted edit,
which also carries the detection span).  The script prints the exact
expected Markdown for each supported transport and self-checks it; a
mismatch exits nonzero.

Run from the concept-verification directory:

    ../.venv/bin/python -B demo_markdown_marking.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import proxy  # noqa: E402
import repair_details  # noqa: E402

ANSWER = "To je presenetliv zapisano."
REPLACEMENT = "tako"
#: The single detection span in ORIGINAL code-point coordinates.
SPAN = (6, 17)
EXPECTED_MARKED = "To je ***tako*** zapisano."


class _DemoEngine:
    """The minimal request-local span-ledger surface the real display
    hook consumes: the switch on plus the actual pre-selection
    observation of the one (fake) detection pass."""

    display_mark_spans = True

    def __init__(self, spans: list[tuple[int, int]]) -> None:
        self._spans = tuple(spans)

    def take_detection_spans(self) -> tuple[tuple[int, int], ...] | None:
        spans = self._spans
        self._spans = None
        return spans


def _fake_details_hook(
    original: str, new_text: str, output_index: int | None, content_index: int | None
) -> dict[str, object]:
    """The complete built-details shape the real hook would produce
    for the one accepted edit (pre-format coordinates)."""
    if original != ANSWER or new_text != "To je tako zapisano.":
        raise AssertionError("unexpected repair identity")
    return {
        "status": repair_details.STATUS_COMPLETE,
        "offset_unit": "unicode_codepoints",
        "original_text": original,
        "edits": [
            {
                "original_start": SPAN[0],
                "original_end": SPAN[1],
                "replacement": REPLACEMENT,
                "repaired_start": SPAN[0],
                "repaired_end": SPAN[0] + len(REPLACEMENT),
            }
        ],
    }


def _repair(text: str) -> str:
    return text.replace("presenetliv", REPLACEMENT, 1)


def _json_body() -> bytes:
    return json.dumps(
        {
            "object": "response",
            "id": "r",
            "status": "completed",
            "output": [
                {
                    "type": "message",
                    "id": "m",
                    "role": "assistant",
                    "output_index": 0,
                    "status": "completed",
                    "content": [
                        {"type": "output_text", "text": ANSWER, "content_index": 0}
                    ],
                }
            ],
        },
        ensure_ascii=False,
    ).encode()


def _sse_body() -> bytes:
    completed = {
        "object": "response",
        "id": "r",
        "status": "completed",
        "output": [
            {
                "type": "message",
                "id": "m",
                "role": "assistant",
                "status": "completed",
                "output_index": 0,
                "content": [
                    {"type": "output_text", "text": ANSWER, "content_index": 0}
                ],
            }
        ],
    }
    return (
        'data: {"type":"response.output_text.delta","item_id":"m","delta":'
        + json.dumps(ANSWER)
        + "}\n\n"
        'data: {"type":"response.completed","response":'
        + json.dumps(completed, ensure_ascii=False)
        + "}\n\n"
    ).encode()


def main() -> int:
    failures: list[str] = []

    # JSON transport.
    display_hook = proxy._display_hook_for(_DemoEngine([SPAN]))
    out_json, flag = proxy.transform_json(
        _json_body(), _repair, _fake_details_hook, display_hook
    )
    value = json.loads(out_json.decode("utf-8"))
    text = value["output"][0]["content"][0]["text"]
    ext = value["llm_language_repair"]
    print("JSON delivered answer:")
    print("  " + text)
    print(f"JSON edit flag (linguistic): {flag}")
    print(f"JSON coordinate_basis: {ext.get('coordinate_basis')}")
    if text != EXPECTED_MARKED:
        failures.append(f"json text: {text!r}")
    if flag is not True:
        failures.append(f"json flag: {flag!r}")
    if ext.get("coordinate_basis") != "pre_format_delivered":
        failures.append(f"json coordinate_basis: {ext.get('coordinate_basis')!r}")
    # The pre-format proof stays exact: original_text and repaired_*
    # refer to the unformatted repaired answer, not the marked bytes.
    edit = ext["edits"][0]
    if ext.get("original_text") != ANSWER:
        failures.append(f"json original_text: {ext.get('original_text')!r}")
    if (edit["repaired_start"], edit["repaired_end"]) != (SPAN[0], SPAN[0] + len(REPLACEMENT)):
        failures.append(f"json repaired coords: {edit!r}")

    # SSE transport (the delta carries the FINAL marked text; the
    # terminal completed event carries the metadata).
    display_hook = proxy._display_hook_for(_DemoEngine([SPAN]))
    out_sse, flag_sse = proxy.transform_sse(
        _sse_body(), _repair, _fake_details_hook, display_hook
    )
    print("SSE delivered stream:")
    for line in out_sse.decode("utf-8").splitlines():
        print("  " + line)
    if flag_sse is not True:
        failures.append(f"sse flag: {flag_sse!r}")
    if EXPECTED_MARKED.encode("utf-8") not in out_sse:
        failures.append("sse missing marked text")
    if b'"coordinate_basis":"pre_format_delivered"' not in out_sse:
        failures.append("sse missing coordinate_basis")
    # The marked delimiters are inserted ONCE around the exact span:
    # the pre-format answer plus the delimiter runs, nothing else.
    if out_sse.count(b"***tako***") != 2:  # delta + terminal copy
        failures.append("sse marked occurrence count")

    if failures:
        print("DEMO FAILED: " + "; ".join(failures))
        return 1
    print("demo OK: both transports deliver the exact expected Markdown")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

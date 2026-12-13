"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE. GaMS reviewer.

Order 049-a secondary acceptance: the optional single-target GaMS Chat
Completions reviewer (``gams_reviewer.py``).  The REAL adapter is
exercised against a local HTTP stub through the owned transport child
(exact route/body/header, isolated credential - no Qwen key ever sent,
non-200, oversize, encoding, pre-dispatch limits, anchored deadline),
plus the pure builder / context / envelope contract: the compact UTF-8
JSON content with the inner keys pred, izraz, za, mozności in order, the
conservative sentence-boundary context trim (abbreviation, decimal and
window-edge cases) and the strict one-choice ``{"replacement":
null|str}`` envelope with chat usage.
"""

from __future__ import annotations

import json
import os
import socket
import sys
import threading
import time
import unittest
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, cast

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from batch_review import (  # noqa: E402
    BatchError,
    BatchProposal,
    BatchResult,
    BatchTarget,
    BatchUsage,
)
from config import (  # noqa: E402
    REVIEW_BATCH_CONTEXT_CODEPOINTS,
    REVIEW_BATCH_MAX_PROPOSAL_JSON_CODEPOINTS,
    REVIEW_BATCH_MAX_REPLACEMENT_CODEPOINTS,
    REVIEW_BATCH_MAX_REPLACEMENT_WORDS,
)
from gams_reviewer import (  # noqa: E402
    GAMS_MAX_ALTERNATIVES,
    GAMS_MAX_OUTPUT_TOKENS,
    GamsReviewer,
    build_gams_content,
    gams_chat_path,
    parse_gams_envelope,
    trim_gams_context,
)
from qwen_client import ReviewerError  # noqa: E402
from review_policy import DEFAULT_POLICY, ReviewPolicy  # noqa: E402


def _target(
    before: str = " ", target: str = "presenetliv", after: str = " ", id: str = "t0"
) -> BatchTarget:
    return BatchTarget(
        id=id,
        before_target=before,
        target=target,
        after_target=after,
        truncated_before=False,
        truncated_after=False,
    )


def _choice(
    content: object = '{"replacement":null}',
    finish: str = "stop",
    *,
    role: str = "assistant",
    message_extra: dict[str, object] | None = None,
    choice_extra: dict[str, object] | None = None,
) -> dict[str, object]:
    message: dict[str, object] = {"role": role, "content": content}
    if message_extra is not None:
        message.update(message_extra)
    choice: dict[str, object] = {
        "index": 0,
        "message": message,
        "finish_reason": finish,
    }
    if choice_extra is not None:
        choice.update(choice_extra)
    return choice


def _chat_envelope(
    content: object = '{"replacement":null}',
    *,
    finish: str = "stop",
    usage: object = None,
    choices: object = None,
    message_extra: dict[str, object] | None = None,
    choice_extra: dict[str, object] | None = None,
    role: str = "assistant",
) -> dict[str, object]:
    if choices is None:
        choices = [_choice(content, finish, role=role, message_extra=message_extra,
                           choice_extra=choice_extra)]
    value: dict[str, object] = {
        "id": "cmpl-1",
        "object": "chat.completion",
        "created": 1,
        "model": "gams-12b",
        "choices": choices,
    }
    if usage is not None:
        value["usage"] = usage
    return value


def _payload(envelope: object) -> bytes:
    return json.dumps(envelope, ensure_ascii=False).encode("utf-8")


class _GaMSUpstream(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    payload: bytes = b"{}"
    status: int = 200
    delay: float = 0.0
    recorded: list[dict[str, object]] = []

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length)
        self.__class__.recorded.append(
            {"path": self.path, "headers": dict(self.headers.items()), "body": body}
        )
        if self.delay:
            time.sleep(self.delay)
        try:
            self.send_response(self.status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(self.payload)))
            self.end_headers()
            self.wfile.write(self.payload)
        except (BrokenPipeError, ConnectionResetError, OSError):
            # A deadline-terminated owned child closes the socket early;
            # the stub must not crash the serving thread.
            pass

    def log_message(self, *_args: object) -> None:
        return

class ConstructorTests(unittest.TestCase):
    def _build(
        self,
        url: str,
        model: str = "gams-alias",
        *,
        api_key: str | None = None,
        policy: ReviewPolicy | None = None,
    ) -> GamsReviewer:
        effective = policy if policy is not None else DEFAULT_POLICY
        return GamsReviewer(url, model, api_key=api_key, policy=effective)

    def test_valid_bases(self) -> None:
        for url in (
            "http://127.0.0.1:8080/v1",
            "http://127.0.0.1/v1",
            "https://gams.internal:8443/v1/",
            "http://127.0.0.1:8080/api/v1",
        ):
            reviewer = self._build(url)
            self.assertEqual(reviewer.model, "gams-alias")
        self.assertEqual(gams_chat_path("/v1"), "/v1/chat/completions")
        self.assertEqual(gams_chat_path("/api/v1"), "/api/v1/chat/completions")

    def test_invalid_bases_rejected(self) -> None:
        for url in (
            "ftp://127.0.0.1/v1",
            "http:///v1",
            "http://127.0.0.1:8080/",
            "http://127.0.0.1:8080/v1x",
            "http://127.0.0.1:8080/v1/responses",
            "http://user:pass@127.0.0.1:8080/v1",
            "http://127.0.0.1:8080/v1?proxy=1",
            "http://127.0.0.1:8080/v1#frag",
        ):
            with self.assertRaises(ValueError):
                self._build(url)

    def test_model_and_key_validation(self) -> None:
        for model in ("", "x" * 201):
            with self.assertRaises(ValueError):
                self._build("http://127.0.0.1/v1", model)
        with self.assertRaises(ValueError):
            self._build("http://127.0.0.1/v1", api_key=123)  # type: ignore[arg-type]
        self.assertIsNone(self._build("http://127.0.0.1/v1").api_key)

    def test_invalid_policy_timeout_rejected(self) -> None:
        for bad in (0, -1.0, float("nan")):
            policy = replace(DEFAULT_POLICY, timeout_seconds=bad)
            with self.assertRaises(ValueError):
                self._build("http://127.0.0.1/v1", policy=policy)

    def test_no_qwen_key_inheritance(self) -> None:
        old = os.environ.get("QWEN_API_KEY")
        os.environ["QWEN_API_KEY"] = "qwen-secret"
        try:
            self.assertIsNone(self._build("http://127.0.0.1/v1").api_key)
        finally:
            if old is None:
                del os.environ["QWEN_API_KEY"]
            else:
                os.environ["QWEN_API_KEY"] = old


class BuilderTests(unittest.TestCase):
    def test_exact_compact_key_order_and_empty_defaults(self) -> None:
        self.assertEqual(
            build_gams_content("p", "i", "z"),
            '{"pred":"p","izraz":"i","za":"z","moznosti":[]}',
        )

    def test_compact_utf8_not_escaped(self) -> None:
        self.assertEqual(
            build_gams_content("p", "izraz š", "z"),
            '{"pred":"p","izraz":"izraz š","za":"z","moznosti":[]}',
        )

    def test_zero_to_four_distinct_alternatives(self) -> None:
        self.assertEqual(
            build_gams_content("p", "i", "z", ["a", "b", "c", "d"]),
            '{"pred":"p","izraz":"i","za":"z","moznosti":["a","b","c","d"]}',
        )

    def test_alternative_bounds_rejected(self) -> None:
        for bad in (
            ["a"] * GAMS_MAX_ALTERNATIVES,  # duplicates
            ["a", "b", "c", "d", "e"],  # five
            ["i"],  # equals the original
            ["  "],  # blank
            [123],  # not a string
            ["x" * (REVIEW_BATCH_MAX_REPLACEMENT_CODEPOINTS + 1)],  # oversize
            [" ".join("w" * 8 for _ in range(REVIEW_BATCH_MAX_REPLACEMENT_WORDS + 1))],
        ):
            with self.assertRaises(ValueError):
                build_gams_content("p", "i", "z", bad)  # type: ignore[arg-type]

    def test_field_types_rejected(self) -> None:
        with self.assertRaises(ValueError):
            build_gams_content(1, "i", "z")  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            build_gams_content("p", "", "z")


class ContextTests(unittest.TestCase):
    MAX = REVIEW_BATCH_CONTEXT_CODEPOINTS

    def _pred(self, before: str, target: str = "x") -> str:
        return trim_gams_context(before, " ", self.MAX, target)[0]

    def _za(self, after: str, target: str = "x") -> str:
        return trim_gams_context(" ", after, self.MAX, target)[1]

    def test_no_terminal_keeps_full_window(self) -> None:
        self.assertEqual(self._pred("To je le besedilo"), "To je le besedilo")
        self.assertEqual(self._za(" besedilo nadaljuje"), " besedilo nadaljuje")

    def test_before_window_edge_drops_previous_sentence(self) -> None:
        # The window ends on a terminal + whitespace and the target starts
        # a new sentence: the previous sentence must not leak.
        self.assertEqual(self._pred("Prejšnja poved. ", "Novo"), "")
        self.assertEqual(self._pred("Prvi stavek. Drugi stavek. ", "Nova"), "")
        self.assertEqual(self._pred("Konec vprašanja? ", "Nova"), "")

    def test_before_window_edge_abbreviation_keeps(self) -> None:
        self.assertEqual(self._pred("Obiskal je dr. ", "Novak"), "Obiskal je dr. ")
        self.assertEqual(self._pred("Npr. ", "nekaj"), "Npr. ")

    def test_internal_abbreviation_and_number_keep(self) -> None:
        self.assertEqual(self._pred("On je dr. Novak "), "On je dr. Novak ")
        self.assertEqual(self._pred("Pogledaj št. 12 "), "Pogledaj št. 12 ")
        self.assertEqual(self._pred("Vrednost je 1.5 in "), "Vrednost je 1.5 in ")
        self.assertEqual(self._pred("Pogledaj 1. Novo "), "Pogledaj 1. Novo ")

    def test_internal_real_boundary_trims(self) -> None:
        self.assertEqual(self._pred("Prvi stavek konec. Druga "), " Druga ")
        self.assertEqual(self._pred("Nekaj! Nova stvar "), " Nova stvar ")
        # A short word that is NOT an abbreviation still ends a sentence.
        self.assertEqual(self._pred("konec je tu. Druga "), " Druga ")
        # Exact whitespace adjacent to the target is preserved.
        self.assertEqual(self._pred("stavek.   Druga"), "   Druga")

    def test_after_window_leading_terminal_keeps_only_run(self) -> None:
        # The target ends the sentence: only the own terminal run stays.
        self.assertEqual(self._za(". Druga poved.", "tu"), ".")
        self.assertEqual(self._za(". Nova stvar pride.", "konec"), ".")

    def test_after_window_abbreviation_and_number_keep(self) -> None:
        self.assertEqual(self._za(". Novak je tu.", "dr"), ". Novak je tu.")
        self.assertEqual(self._za(". 12 v dokumentu.", "št"), ". 12 v dokumentu.")

    def test_after_internal_boundary_trims(self) -> None:
        self.assertEqual(self._za(" zapisano. Drugi stavek.", "x"), " zapisano.")
        self.assertEqual(self._za(" je tu. Druga.", "x"), " je tu.")

    def test_after_window_ending_in_terminal_keeps(self) -> None:
        self.assertEqual(self._za(" nadaljuje se."), " nadaljuje se.")

    def test_cap_bounds_both_sides(self) -> None:
        before = "a" * (self.MAX + 100)
        after = "b" * (self.MAX + 100)
        pred, za = trim_gams_context(before, after, self.MAX, "x")
        self.assertEqual(len(pred), self.MAX)
        self.assertEqual(len(za), self.MAX)
        smaller = trim_gams_context(before, after, 50, "x")
        self.assertEqual(len(smaller[0]), 50)
        self.assertEqual(len(smaller[1]), 50)

    def test_cap_cut_never_strands_grapheme_joiner(self) -> None:
        before = "a" * 60 + "\u0301" + "b" * 239  # cap cut lands on the mark
        pred, _ = trim_gams_context(before, " ", self.MAX, "x")
        self.assertEqual(pred, "b" * 239)


class EnvelopeParseTests(unittest.TestCase):
    def _parse(self, content: object, **kwargs: Any) -> BatchResult:
        return parse_gams_envelope(_chat_envelope(content, **kwargs), "t0", "presenetliv")

    def test_valid_proposal_bound_to_id_with_usage(self) -> None:
        result = self._parse(
            '{"replacement":"tako"}',
            usage={"prompt_tokens": 10, "completion_tokens": 3, "total_tokens": 13},
        )
        self.assertEqual(
            result,
            BatchResult({"t0": BatchProposal("t0", False, "tako", False)},
                        BatchUsage(10, 3, 13)),
        )

    def test_null_replacement_keeps(self) -> None:
        result = self._parse('{"replacement":null}')
        self.assertEqual(result.proposals["t0"], BatchProposal("t0", True, None, False))
        self.assertIsNone(result.usage)

    def test_identity_replacement_keeps(self) -> None:
        result = self._parse('{"replacement":"presenetliv"}')
        self.assertEqual(result.proposals["t0"], BatchProposal("t0", True, None, False))

    def test_usage_invalid_stays_unknown(self) -> None:
        for bad in (
            None,
            "usage",
            {"prompt_tokens": True, "completion_tokens": 1, "total_tokens": 2},
            {"prompt_tokens": 1, "completion_tokens": 1},
            {"prompt_tokens": -1, "completion_tokens": 1, "total_tokens": 2},
        ):
            result = self._parse('{"replacement":"tako"}', usage=bad)
            self.assertIsNone(result.usage)

    def test_finish_reason_not_stop(self) -> None:
        for finish in ("length", "tool_calls", "content_filter", "none"):
            with self.assertRaises(BatchError) as caught:
                self._parse('{"replacement":"tako"}', finish=finish)
            self.assertEqual(caught.exception.reason, "REVIEW_NOT_COMPLETED")

    def test_refusal_and_tool_output_unsupported(self) -> None:
        # Explicit null refusal is an absent refusal: fine.
        result = self._parse('{"replacement":"tako"}', message_extra={"refusal": None})
        self.assertEqual(result.proposals["t0"].replacement, "tako")
        with self.assertRaises(BatchError) as caught:
            self._parse('{"replacement":"tako"}', message_extra={"refusal": "nope"})
        self.assertEqual(caught.exception.reason, "REVIEW_UNSUPPORTED_OUTPUT")
        with self.assertRaises(BatchError) as caught:
            self._parse('{"replacement":"tako"}',
                        choice_extra={"tool_calls": [{"id": "1"}]})
        self.assertEqual(caught.exception.reason, "REVIEW_UNSUPPORTED_OUTPUT")
        with self.assertRaises(BatchError) as caught:
            self._parse('{"replacement":"tako"}',
                        message_extra={"tool_calls": [{"id": "1"}]})
        self.assertEqual(caught.exception.reason, "REVIEW_UNSUPPORTED_OUTPUT")
        with self.assertRaises(BatchError) as caught:
            self._parse(None)
        self.assertEqual(caught.exception.reason, "REVIEW_UNSUPPORTED_OUTPUT")
        with self.assertRaises(BatchError) as caught:
            self._parse('{"replacement":"tako"}', role="user")
        self.assertEqual(caught.exception.reason, "REVIEW_UNSUPPORTED_OUTPUT")

    def test_choice_count(self) -> None:
        with self.assertRaises(BatchError) as caught:
            self._parse('{"replacement":"tako"}', choices=[])
        self.assertEqual(caught.exception.reason, "REVIEW_OUTPUT_COUNT")
        two = [_choice('{"replacement":"tako"}'), _choice('{"replacement":"tako"}')]
        with self.assertRaises(BatchError) as caught:
            self._parse('{"replacement":"tako"}', choices=two)
        self.assertEqual(caught.exception.reason, "REVIEW_OUTPUT_COUNT")
        with self.assertRaises(BatchError) as caught:
            self._parse('{"replacement":"tako"}', choices="nope")
        self.assertEqual(caught.exception.reason, "REVIEW_OUTPUT_COUNT")

    def test_content_size_and_strict_json(self) -> None:
        with self.assertRaises(BatchError) as caught:
            self._parse("x" * (REVIEW_BATCH_MAX_PROPOSAL_JSON_CODEPOINTS + 1))
        self.assertEqual(caught.exception.reason, "REVIEW_OUTPUT_OVERSIZE")
        with self.assertRaises(BatchError) as caught:
            self._parse('```json\n{"replacement":"tako"}\n```')
        self.assertEqual(caught.exception.reason, "REVIEW_FENCED_OUTPUT")
        with self.assertRaises(BatchError) as caught:
            self._parse('{"replacement":"tako"} trailing prose')
        self.assertEqual(caught.exception.reason, "REVIEW_INVALID_JSON")
        with self.assertRaises(BatchError) as caught:
            self._parse('{"replacement": "tako"')
        self.assertEqual(caught.exception.reason, "REVIEW_INVALID_JSON")
        with self.assertRaises(BatchError) as caught:
            self._parse("[]")
        self.assertEqual(caught.exception.reason, "REVIEW_INVALID_JSON")
        with self.assertRaises(BatchError) as caught:
            self._parse('{"replacement":"a","replacement":"b"}')
        self.assertEqual(caught.exception.reason, "REVIEW_DUPLICATE_KEY")
        with self.assertRaises(BatchError) as caught:
            self._parse('{"replacement":1e999}')
        self.assertEqual(caught.exception.reason, "REVIEW_INVALID_NUMBER")

    def test_schema_and_replacement_bounds(self) -> None:
        with self.assertRaises(BatchError) as caught:
            self._parse('{"replacement":"tako","keep":true}')
        self.assertEqual(caught.exception.reason, "REVIEW_SCHEMA")
        with self.assertRaises(BatchError) as caught:
            self._parse('{"other":"tako"}')
        self.assertEqual(caught.exception.reason, "REVIEW_SCHEMA")
        with self.assertRaises(BatchError) as caught:
            self._parse('{"replacement":"   "}')
        self.assertEqual(caught.exception.reason, "REVIEW_SCHEMA")
        with self.assertRaises(BatchError) as caught:
            self._parse('{"replacement":42}')
        self.assertEqual(caught.exception.reason, "REVIEW_SCHEMA")
        oversize = '{"replacement":"' + "x" * (
            REVIEW_BATCH_MAX_REPLACEMENT_CODEPOINTS + 1
        ) + '"}'
        with self.assertRaises(BatchError) as caught:
            self._parse(oversize)
        self.assertEqual(caught.exception.reason, "REVIEW_REPLACEMENT_OVERSIZE")
        many_words = '{"replacement":"' + " ".join(
            "w" * 8 for _ in range(REVIEW_BATCH_MAX_REPLACEMENT_WORDS + 1)
        ) + '"}'
        with self.assertRaises(BatchError) as caught:
            self._parse(many_words)
        self.assertEqual(caught.exception.reason, "REVIEW_REPLACEMENT_OVERSIZE")


class TransportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.server = HTTPServer(("127.0.0.1", 0), _GaMSUpstream)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port = self.server.server_address[1]
        _GaMSUpstream.recorded = []
        _GaMSUpstream.payload = b"{}"
        _GaMSUpstream.status = 200
        _GaMSUpstream.delay = 0.0

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(5)

    def _reviewer(
        self,
        policy: ReviewPolicy | None = None,
        api_key: str | None = "gams-key",
        model: str = "gams-alias",
    ) -> GamsReviewer:
        return GamsReviewer(
            f"http://127.0.0.1:{self.port}/v1",
            model,
            api_key=api_key,
            policy=policy if policy is not None else DEFAULT_POLICY,
        )

    def _done(
        self,
        reviewer: GamsReviewer,
        targets: tuple[BatchTarget, ...],
        content: str = '{"replacement":"tako"}',
        usage: dict[str, object] | None = None,
    ) -> BatchResult:
        _GaMSUpstream.payload = _payload(_chat_envelope(content, usage=usage))
        return reviewer.review_batch("To je presenetliv zapisano.", targets)

    def test_single_request_exact_route_body_and_headers(self) -> None:
        reviewer = self._reviewer()
        targets = (
            _target(before="Prvi stavek konec. Druga ", target="presenetliv",
                    after=" zapisano."),
        )
        result = self._done(reviewer, targets)
        self.assertEqual(len(_GaMSUpstream.recorded), 1)
        record = _GaMSUpstream.recorded[0]
        self.assertEqual(record["path"], "/v1/chat/completions")
        headers = cast(dict[str, str], record["headers"])
        self.assertEqual(headers.get("Authorization"), "Bearer gams-key")
        self.assertEqual(headers.get("Content-Type"), "application/json")
        self.assertEqual(headers.get("Accept"), "application/json")
        body = cast(bytes, record["body"])
        content = build_gams_content(" Druga ", "presenetliv", " zapisano.")
        expected = json.dumps(
            {
                "model": "gams-alias",
                "messages": [{"role": "user", "content": content}],
                "temperature": 0,
                "max_tokens": GAMS_MAX_OUTPUT_TOKENS,
                "stream": False,
            },
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
        self.assertEqual(body, expected)
        inner = json.loads(content)
        self.assertEqual(list(inner), ["pred", "izraz", "za", "moznosti"])
        self.assertEqual(inner["moznosti"], [])
        proposal = result.proposals["t0"]
        self.assertEqual((proposal.keep, proposal.replacement,
                          proposal.needs_wider_edit), (False, "tako", False))
        self.assertIsNone(result.usage)

    def test_no_api_key_omits_authorization(self) -> None:
        reviewer = self._reviewer(api_key=None)
        self._done(reviewer, (_target(),))
        headers = cast(dict[str, str], _GaMSUpstream.recorded[0]["headers"])
        self.assertNotIn("Authorization", headers)

    def test_qwen_key_never_sent(self) -> None:
        old = os.environ.get("QWEN_API_KEY")
        os.environ["QWEN_API_KEY"] = "qwen-secret"
        try:
            reviewer = self._reviewer(api_key=None)
            self._done(reviewer, (_target(),))
            headers = cast(dict[str, str], _GaMSUpstream.recorded[0]["headers"])
            self.assertNotIn("Authorization", headers)
        finally:
            if old is None:
                del os.environ["QWEN_API_KEY"]
            else:
                os.environ["QWEN_API_KEY"] = old

    def test_max_tokens_respects_lower_configured_cap(self) -> None:
        policy = replace(DEFAULT_POLICY, max_output_tokens=64)
        reviewer = self._reviewer(policy=policy)
        self._done(reviewer, (_target(),))
        body = json.loads(cast(bytes, _GaMSUpstream.recorded[0]["body"]))
        self.assertEqual(body["max_tokens"], 64)

    def test_null_replacement_keeps_and_usage_carried(self) -> None:
        reviewer = self._reviewer()
        result = self._done(
            reviewer,
            (_target(),),
            content='{"replacement":null}',
            usage={"prompt_tokens": 7, "completion_tokens": 2, "total_tokens": 9},
        )
        self.assertEqual(result.proposals["t0"], BatchProposal("t0", True, None, False))
        self.assertEqual(result.usage, BatchUsage(7, 2, 9))

    def _raw(self, reviewer: GamsReviewer, payload: bytes) -> BatchResult:
        _GaMSUpstream.payload = payload
        return reviewer.review_batch("To je presenetliv zapisano.", (_target(),))

    def test_non_200_http_not_ok(self) -> None:
        _GaMSUpstream.status = 500
        with self.assertRaises(ReviewerError) as caught:
            self._done(self._reviewer(), (_target(),))
        self.assertEqual(caught.exception.reason, "REVIEW_HTTP_NOT_OK")

    def test_oversized_payload_http_not_ok(self) -> None:
        prefix = b'{"pad": "'
        suffix = b'"}'
        payload = prefix + b"x" * (40000 - len(prefix) - len(suffix)) + suffix
        with self.assertRaises(ReviewerError) as caught:
            self._raw(self._reviewer(), payload)
        self.assertEqual(caught.exception.reason, "REVIEW_HTTP_NOT_OK")

    def test_invalid_utf8_invalid_encoding(self) -> None:
        with self.assertRaises(ReviewerError) as caught:
            self._raw(self._reviewer(), b'{"choices": [\xff\xfe]}')
        self.assertEqual(caught.exception.reason, "REVIEW_INVALID_ENCODING")

    def test_non_json_and_truncated_payload_rejected(self) -> None:
        for raw in (b"not json", b'{"choices": ['):
            with self.assertRaises(ReviewerError) as caught:
                self._raw(self._reviewer(), raw)
            self.assertEqual(caught.exception.reason, "REVIEW_INVALID_JSON")

    def test_invalid_envelope_reasons_through_adapter(self) -> None:
        cases: list[tuple[dict[str, object], str]] = [
            (_chat_envelope('{"replacement":"tako"}', finish="length"),
             "REVIEW_NOT_COMPLETED"),
            (_chat_envelope('{"replacement":"tako"}', choices=[]),
             "REVIEW_OUTPUT_COUNT"),
            (_chat_envelope('{"replacement":"tako"}',
                            message_extra={"refusal": "nope"}),
             "REVIEW_UNSUPPORTED_OUTPUT"),
            (_chat_envelope('{"replacement":"tako"}',
                            choice_extra={"tool_calls": []}),
             "REVIEW_UNSUPPORTED_OUTPUT"),
        ]
        for envelope, reason in cases:
            with self.assertRaises(ReviewerError) as caught:
                self._raw(self._reviewer(), _payload(envelope))
            self.assertEqual(caught.exception.reason, reason)

    def test_exactly_one_target_required_before_dispatch(self) -> None:
        reviewer = self._reviewer()
        for targets in ((), (_target(), _target(id="t1"))):
            _GaMSUpstream.recorded = []
            with self.assertRaises(ReviewerError) as caught:
                reviewer.review_batch("To je presenetliv zapisano.", targets)
            self.assertEqual(caught.exception.reason, "REVIEW_SCHEMA")
            self.assertEqual(_GaMSUpstream.recorded, [])

    def test_request_oversize_pre_dispatch(self) -> None:
        policy = replace(DEFAULT_POLICY, max_request_bytes=10)
        reviewer = self._reviewer(policy=policy)
        with self.assertRaises(ReviewerError) as caught:
            self._done(reviewer, (_target(),))
        self.assertEqual(caught.exception.reason, "REVIEW_REQUEST_OVERSIZE")
        self.assertEqual(_GaMSUpstream.recorded, [])

    def test_prompt_oversize_pre_dispatch(self) -> None:
        policy = replace(DEFAULT_POLICY, max_prompt_codepoints=5)
        reviewer = self._reviewer(policy=policy)
        with self.assertRaises(ReviewerError) as caught:
            self._done(reviewer, (_target(),))
        self.assertEqual(caught.exception.reason, "REVIEW_PROMPT_OVERSIZE")
        self.assertEqual(_GaMSUpstream.recorded, [])

    def test_hanging_exchange_bounded_deadline(self) -> None:
        policy = replace(DEFAULT_POLICY, timeout_seconds=0.5)
        reviewer = self._reviewer(policy=policy)
        _GaMSUpstream.delay = 1.2
        started = time.monotonic()
        with self.assertRaises(ReviewerError) as caught:
            self._done(reviewer, (_target(),))
        wall = time.monotonic() - started
        self.assertEqual(caught.exception.reason, "REVIEW_HTTP_FAILED")
        self.assertLess(wall, 3.0, f"wall={wall:.2f}")
        self.assertEqual(len(_GaMSUpstream.recorded), 1)

    def test_connection_refused_http_failed(self) -> None:
        stopper = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        stopper.bind(("127.0.0.1", 0))
        dead_port = stopper.getsockname()[1]
        stopper.close()
        reviewer = GamsReviewer(
            f"http://127.0.0.1:{dead_port}/v1", "gams-alias", api_key="gams-key",
            policy=replace(DEFAULT_POLICY, timeout_seconds=2.0),
        )
        with self.assertRaises(ReviewerError) as caught:
            reviewer.review_batch("To je presenetliv zapisano.", (_target(),))
        self.assertEqual(caught.exception.reason, "REVIEW_HTTP_FAILED")
        self.assertEqual(_GaMSUpstream.recorded, [])


if __name__ == "__main__":
    unittest.main()

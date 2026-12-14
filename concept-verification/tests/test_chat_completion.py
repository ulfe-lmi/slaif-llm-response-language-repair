"""Order 052-a: real-listener tests for the inbound Chat route.

The transparent runnable proxy entry point routes POST
/v1/chat/completions to the dedicated adapter BEFORE the generic
passthrough: buffered JSON repairs exactly one completed assistant
string choice through the shared engine (with the automatic
llm_language_repair extension at the JSON root), and the SSE lifecycle
(secondary-owned ChatSSEState) streams reasoning while holding answer
text pending completion and repair.  All requests here traverse the
ACTUAL listener: real proxy server, real upstream HTTP server,
scripted real reviewer transport, real corpus.
"""

from __future__ import annotations

import http.client
import json
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import proxy  # noqa: E402
from qwen_client import ResponsesReviewer  # noqa: E402
from tests.test_responses_contract import (  # noqa: E402
    _EDIT_T0_KEEP_T1,
    _KEEP_BOTH,
    _TEXT_EDITED_T0,
    TWO_TARGET_FIXTURE_POLICY,
    _review_payload,
)
from tests.test_review_batch import (  # noqa: E402
    TEXT,
    _build_corpus,
    _FakeUpstream,
    _real_spec,
)

try:
    import chat_completions_sse  # noqa: F401,E402

    _HAS_CHAT_SSE = True
except ImportError:
    _HAS_CHAT_SSE = False


class ChatUpstream(BaseHTTPRequestHandler):
    """Recorded synthetic upstream with an optional write gate.

    With stream_gate set, the body is written in two slices: the
    pre-gate slice is flushed and chunk_written is set BEFORE the
    handler waits, so a test can prove the client already received
    that slice while the upstream still holds the continuation.
    """

    source = b"chat upstream body"
    status = 200
    content_type = "application/json"
    recorded: list[tuple[str, str, bytes, list[tuple[str, str]]]] = []
    stream_gate = None
    chunk_written = None
    chunk_split = 5
    extra_headers: list[tuple[str, str]] = []

    def relay(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        type(self).recorded.append(
            (self.command, self.path, body, list(self.headers.items()))
        )
        self.send_response(self.status)
        self.send_header("Content-Type", self.content_type)
        self.send_header("Content-Length", str(len(self.source)))
        self.send_header("X-Upstream", "preserved")
        for key, value in type(self).extra_headers:
            self.send_header(key, value)
        self.send_header("Connection", "close, X-Hop")
        self.send_header("X-Hop", "removed")
        self.end_headers()
        if self.command != "HEAD":
            if type(self).stream_gate is not None:
                split = type(self).chunk_split
                self.wfile.write(self.source[:split])
                self.wfile.flush()
                if type(self).chunk_written is not None:
                    type(self).chunk_written.set()
                type(self).stream_gate.wait(10)
                self.wfile.write(self.source[split:])
            else:
                self.wfile.write(self.source)

    do_GET = do_HEAD = do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = relay

    def log_message(self, *_args):
        pass


class ChatJsonListenerTests(unittest.TestCase):
    """R1/R3 at the actual listener: buffered JSON, one completed
    assistant string choice, metadata, logprobs, no-review paths."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        ChatUpstream.source = b"chat upstream body"
        ChatUpstream.status = 200
        ChatUpstream.content_type = "application/json"
        ChatUpstream.recorded = []
        ChatUpstream.stream_gate = None
        ChatUpstream.chunk_written = None
        ChatUpstream.extra_headers = []
        _FakeUpstream.recorded = []
        _FakeUpstream.status = 200
        _FakeUpstream.delay = 0.0
        _FakeUpstream.payload = _review_payload(_EDIT_T0_KEEP_T1)
        self.main = ThreadingHTTPServer(("127.0.0.1", 0), ChatUpstream)
        self.review = ThreadingHTTPServer(("127.0.0.1", 0), _FakeUpstream)
        reviewer = ResponsesReviewer(
            f"http://127.0.0.1:{self.review.server_port}/v1",
            "synthetic",
            api_key="review-key",
            policy=TWO_TARGET_FIXTURE_POLICY,
        )
        self.engine = proxy.RepairEngine(
            _build_corpus(Path(self.temp.name)),
            reviewer,
            pandoc=_real_spec(),
            policy=TWO_TARGET_FIXTURE_POLICY,
        )
        self.proxy = proxy.ConceptProxy(
            ("127.0.0.1", 0),
            f"http://127.0.0.1:{self.main.server_port}/v1",
            self.engine,
            passthrough_mode=True,
        )
        self.servers = [self.proxy, self.main, self.review]
        self.threads = []
        for server in self.servers:
            thread = threading.Thread(target=server.serve_forever)
            thread.start()
            self.threads.append(thread)

    def tearDown(self):
        for server in self.servers:
            server.shutdown()
            server.server_close()
        for thread in self.threads:
            thread.join(5)
            self.assertFalse(thread.is_alive())
        self.temp.cleanup()

    def request(self, path="/v1/chat/completions", body=None, **kwargs):
        client = http.client.HTTPConnection("127.0.0.1", self.proxy.server_port, timeout=15)
        client.request("POST", path, body=body, headers={}, **kwargs)
        response = client.getresponse()
        result = response.status, response.read(), response.getheaders()
        client.close()
        return result

    def chat_body(self, **extra):
        payload = {
            "model": "synthetic",
            "messages": [{"role": "user", "content": "Pozdrav."}],
        }
        payload.update(extra)
        return json.dumps(payload, ensure_ascii=False).encode()

    def upstream_chat_json(self, content, **extra):
        envelope = {
            "id": "chatcmpl-1",
            "object": "chat.completion",
            "created": 123,
            "model": "synthetic",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 5, "completion_tokens": 6, "total_tokens": 11},
        }
        envelope.update(extra)
        return json.dumps(envelope, ensure_ascii=False).encode()

    def test_single_choice_repaired_with_metadata_and_review(self):
        ChatUpstream.source = self.upstream_chat_json(TEXT)
        status, body, _headers = self.request(body=self.chat_body())
        self.assertEqual(status, 200)
        value = json.loads(body)
        # The exact original-span edit, applied once, on choice 0.
        self.assertEqual(
            value["choices"][0]["message"]["content"], _TEXT_EDITED_T0
        )
        # Unrelated metadata, usage, ids and finish reason preserved.
        self.assertEqual(value["id"], "chatcmpl-1")
        self.assertEqual(value["object"], "chat.completion")
        self.assertEqual(value["created"], 123)
        self.assertEqual(value["model"], "synthetic")
        self.assertEqual(value["choices"][0]["finish_reason"], "stop")
        self.assertEqual(
            value["usage"],
            {"prompt_tokens": 5, "completion_tokens": 6, "total_tokens": 11},
        )
        # One actual reviewer request through the shared engine.
        self.assertEqual(len(_FakeUpstream.recorded), 1)
        # The automatic extension: complete, one applied edit at the
        # first presenetliv span (code-point coordinates).
        ext = value["llm_language_repair"]
        self.assertEqual(ext["status"], "complete")
        self.assertEqual(ext["offset_unit"], "unicode_codepoints")
        self.assertEqual(ext["original_text"], TEXT)
        self.assertEqual(len(ext["edits"]), 1)
        edit = ext["edits"][0]
        start = TEXT.find("presenetliv")
        self.assertEqual(edit["original_start"], start)
        self.assertEqual(edit["original_end"], start + len("presenetliv"))
        self.assertEqual(edit["replacement"], "tako")
        self.assertEqual(edit["repaired_start"], start)
        self.assertEqual(edit["repaired_end"], start + len("tako"))

    def test_zero_edit_keeps_text_and_still_attaches_complete_metadata(self):
        _FakeUpstream.payload = _review_payload(_KEEP_BOTH)
        ChatUpstream.source = self.upstream_chat_json(TEXT)
        status, body, _headers = self.request(body=self.chat_body())
        self.assertEqual(status, 200)
        value = json.loads(body)
        self.assertEqual(value["choices"][0]["message"]["content"], TEXT)
        ext = value["llm_language_repair"]
        self.assertEqual(ext["status"], "complete")
        self.assertEqual(ext["edits"], [])
        self.assertEqual(len(_FakeUpstream.recorded), 1)

    def test_multiple_choices_pass_through_without_review(self):
        envelope = {
            "id": "chatcmpl-2",
            "object": "chat.completion",
            "created": 123,
            "model": "synthetic",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": TEXT},
                    "finish_reason": "stop",
                },
                {
                    "index": 1,
                    "message": {"role": "assistant", "content": "Druga."},
                    "finish_reason": "stop",
                },
            ],
            "usage": {"prompt_tokens": 5, "completion_tokens": 6, "total_tokens": 11},
        }
        ChatUpstream.source = json.dumps(envelope).encode()
        status, body, _headers = self.request(body=self.chat_body())
        self.assertEqual(status, 200)
        self.assertEqual(body, ChatUpstream.source)
        self.assertNotIn("llm_language_repair", json.loads(body))
        self.assertEqual(_FakeUpstream.recorded, [])

    def test_tool_calls_pass_through_without_review(self):
        envelope = {
            "id": "chatcmpl-3",
            "object": "chat.completion",
            "created": 123,
            "model": "synthetic",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": None},
                    "tool_calls": [
                        {
                            "id": "call_1",
                            "type": "function",
                            "function": {"name": "lookup", "arguments": "{}"},
                        }
                    ],
                    "finish_reason": "tool_calls",
                }
            ],
            "usage": {"prompt_tokens": 5, "completion_tokens": 6, "total_tokens": 11},
        }
        ChatUpstream.source = json.dumps(envelope).encode()
        status, body, _headers = self.request(body=self.chat_body())
        self.assertEqual(status, 200)
        self.assertEqual(body, ChatUpstream.source)
        self.assertEqual(_FakeUpstream.recorded, [])

    def test_legacy_function_call_pass_through_without_review(self):
        envelope = {
            "id": "chatcmpl-4",
            "object": "chat.completion",
            "created": 123,
            "model": "synthetic",
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": TEXT,
                        "function_call": {"name": "lookup", "arguments": "{}"},
                    },
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 5, "completion_tokens": 6, "total_tokens": 11},
        }
        ChatUpstream.source = json.dumps(envelope).encode()
        status, body, _headers = self.request(body=self.chat_body())
        self.assertEqual(status, 200)
        self.assertEqual(body, ChatUpstream.source)
        self.assertEqual(_FakeUpstream.recorded, [])

    def test_offset_annotations_pass_through_without_review(self):
        envelope = {
            "id": "chatcmpl-5",
            "object": "chat.completion",
            "created": 123,
            "model": "synthetic",
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": TEXT,
                        "annotations": [
                            {"type": "url_citation", "text_offset_start": 0}
                        ],
                    },
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 5, "completion_tokens": 6, "total_tokens": 11},
        }
        ChatUpstream.source = json.dumps(envelope).encode()
        status, body, _headers = self.request(body=self.chat_body())
        self.assertEqual(status, 200)
        self.assertEqual(body, ChatUpstream.source)
        self.assertEqual(_FakeUpstream.recorded, [])

    def test_finish_length_pass_through_without_review(self):
        # Mutate the decoded envelope and re-encode: the fixture
        # builder emits spaced JSON, so a compact literal replace
        # never matches.
        envelope = json.loads(self.upstream_chat_json(TEXT))
        envelope["choices"][0]["finish_reason"] = "length"
        ChatUpstream.source = json.dumps(envelope, ensure_ascii=False).encode()
        status, body, _headers = self.request(body=self.chat_body())
        self.assertEqual(status, 200)
        self.assertEqual(body, ChatUpstream.source)
        self.assertEqual(_FakeUpstream.recorded, [])

    def test_choice_logprobs_stripped_on_edit_and_zero_review_paths(self):
        # Eligible with an accepted edit: the choice logprobs are gone.
        def with_logprobs():
            envelope = json.loads(self.upstream_chat_json(TEXT))
            envelope["choices"][0]["logprobs"] = {"tokens": []}
            return json.dumps(envelope, ensure_ascii=False).encode()

        ChatUpstream.source = with_logprobs()
        status, body, _headers = self.request(body=self.chat_body())
        self.assertEqual(status, 200)
        value = json.loads(body)
        self.assertEqual(value["choices"][0]["message"]["content"], _TEXT_EDITED_T0)
        self.assertNotIn("logprobs", value["choices"][0])

        # Ineligible multi-choice with logprobs: stripped, zero review,
        # and an unrelated top-level same-named field is preserved.
        multi = {
            "object": "chat.completion",
            "logprobs": {"kept": True},
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": "A"},
                    "finish_reason": "stop",
                    "logprobs": {"tokens": []},
                },
                {
                    "index": 1,
                    "message": {"role": "assistant", "content": "B"},
                    "finish_reason": "stop",
                    "logprobs": {"tokens": []},
                },
            ],
        }
        # The accepted edit above already reviewed once; the
        # zero-review multi-choice path must add NO further review
        # call (counter delta, not an absolute zero).
        reviews_before = len(_FakeUpstream.recorded)
        self.assertGreater(reviews_before, 0)
        ChatUpstream.source = json.dumps(multi).encode()
        status, body, _headers = self.request(body=self.chat_body())
        self.assertEqual(status, 200)
        value = json.loads(body)
        self.assertEqual(value["logprobs"], {"kept": True})
        for choice in value["choices"]:
            self.assertNotIn("logprobs", choice)
        self.assertEqual(len(_FakeUpstream.recorded), reviews_before)

    def test_non200_response_r3_normalized_without_review(self):
        envelope = {
            "object": "chat.completion",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": "x"},
                    "finish_reason": "stop",
                    "logprobs": {"tokens": []},
                }
            ],
        }
        ChatUpstream.status = 400
        ChatUpstream.source = json.dumps(envelope).encode()
        status, body, _headers = self.request(body=self.chat_body())
        self.assertEqual(status, 400)
        value = json.loads(body)
        self.assertNotIn("logprobs", value["choices"][0])
        self.assertEqual(_FakeUpstream.recorded, [])

    def test_structured_response_format_never_repairs_json_string_content(self):
        ChatUpstream.source = self.upstream_chat_json('{"answer": "To je presenetliv"}')
        status, body, _headers = self.request(
            body=self.chat_body(response_format={"type": "json_object"})
        )
        self.assertEqual(status, 200)
        value = json.loads(body)
        self.assertEqual(
            value["choices"][0]["message"]["content"],
            '{"answer": "To je presenetliv"}',
        )
        self.assertNotIn("llm_language_repair", value)
        self.assertEqual(_FakeUpstream.recorded, [])

    def test_malformed_upstream_json_opaque_byte_identical(self):
        ChatUpstream.source = b'{"object": "chat.completion", broken'
        status, body, _headers = self.request(body=self.chat_body())
        self.assertEqual(status, 200)
        self.assertEqual(body, ChatUpstream.source)
        self.assertEqual(_FakeUpstream.recorded, [])

    def test_upstream_metadata_and_headers_preserved(self):
        ChatUpstream.source = self.upstream_chat_json(TEXT)
        ChatUpstream.extra_headers = [("X-Custom", "kept")]
        _FakeUpstream.payload = _review_payload(_KEEP_BOTH)
        status, body, headers = self.request(body=self.chat_body())
        self.assertEqual(status, 200)
        header_map = {}
        for key, value in headers:
            header_map.setdefault(key.lower(), []).append(value)
        self.assertEqual(header_map.get("x-upstream"), ["preserved"])
        self.assertEqual(header_map.get("x-custom"), ["kept"])
        self.assertIsNone(header_map.get("x-hop"))
        self.assertEqual(len(_FakeUpstream.recorded), 1)

    def test_strict_mode_keeps_responses_only(self):
        strict = proxy.ConceptProxy(
            ("127.0.0.1", 0),
            f"http://127.0.0.1:{self.main.server_port}/v1",
            self.engine,
            passthrough_mode=False,
        )
        thread = threading.Thread(target=strict.serve_forever)
        thread.start()
        try:
            client = http.client.HTTPConnection("127.0.0.1", strict.server_port, timeout=5)
            client.request("POST", "/v1/chat/completions", body=self.chat_body())
            response = client.getresponse()
            response.read()
            self.assertEqual(response.status, 404)
            client.close()
        finally:
            strict.shutdown()
            strict.server_close()
            thread.join(5)
        self.assertFalse(thread.is_alive())
        self.assertEqual(_FakeUpstream.recorded, [])


@unittest.skipUnless(
    _HAS_CHAT_SSE, "secondary-owned chat_completions_sse module not in tree yet"
)
class ChatSseListenerTests(unittest.TestCase):
    """R2 at the actual listener: reasoning streams while the answer is
    held, exact reconstruction, finish/usage/[DONE], no-review paths."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        ChatUpstream.source = b"chat upstream body"
        ChatUpstream.status = 200
        ChatUpstream.content_type = "text/event-stream"
        ChatUpstream.recorded = []
        ChatUpstream.stream_gate = None
        ChatUpstream.chunk_written = None
        ChatUpstream.extra_headers = []
        _FakeUpstream.recorded = []
        _FakeUpstream.status = 200
        _FakeUpstream.delay = 0.0
        _FakeUpstream.payload = _review_payload(_EDIT_T0_KEEP_T1)
        self.main = ThreadingHTTPServer(("127.0.0.1", 0), ChatUpstream)
        self.review = ThreadingHTTPServer(("127.0.0.1", 0), _FakeUpstream)
        reviewer = ResponsesReviewer(
            f"http://127.0.0.1:{self.review.server_port}/v1",
            "synthetic",
            api_key="review-key",
            policy=TWO_TARGET_FIXTURE_POLICY,
        )
        self.engine = proxy.RepairEngine(
            _build_corpus(Path(self.temp.name)),
            reviewer,
            pandoc=_real_spec(),
            policy=TWO_TARGET_FIXTURE_POLICY,
        )
        self.proxy = proxy.ConceptProxy(
            ("127.0.0.1", 0),
            f"http://127.0.0.1:{self.main.server_port}/v1",
            self.engine,
            passthrough_mode=True,
        )
        self.servers = [self.proxy, self.main, self.review]
        self.threads = []
        for server in self.servers:
            thread = threading.Thread(target=server.serve_forever)
            thread.start()
            self.threads.append(thread)

    def tearDown(self):
        for server in self.servers:
            server.shutdown()
            server.server_close()
        for thread in self.threads:
            thread.join(5)
            self.assertFalse(thread.is_alive())
        self.temp.cleanup()

    def request_sse(self, body):
        client = http.client.HTTPConnection("127.0.0.1", self.proxy.server_port, timeout=20)
        client.request("POST", "/v1/chat/completions", body=body)
        response = client.getresponse()
        return client, response

    def chunk(self, index=None, delta=None, finish=None, **extra):
        value = {
            "id": "chatcmpl-9",
            "object": "chat.completion.chunk",
            "created": 123,
            "model": "synthetic",
            "choices": [
                {
                    "index": 0,
                    "delta": delta if delta is not None else {},
                    **({"finish_reason": finish} if finish is not None else {}),
                }
            ],
        }
        value.update(extra)
        return "data: " + json.dumps(value, ensure_ascii=False) + "\n\n"

    def test_mixed_reasoning_arrives_while_upstream_held_open(self):
        # A mixed reasoning/content frame first, then the upstream
        # HOLDS the connection open; the client must receive the
        # reasoning BEFORE the gate releases and before any answer
        # text, and the released stream must reconstruct the exact
        # assistant text with one finish, the usage-only chunk and
        # exactly one [DONE].
        first = self.chunk(
            delta={"role": "assistant", "reasoning": "Mislim... ", "content": "To je presen"}
        )
        usage_chunk = (
            'data: {"id":"chatcmpl-9","object":"chat.completion.chunk",'
            '"created":123,"model":"synthetic","choices":[],'
            '"usage":{"prompt_tokens":5,"completion_tokens":6,'
            '"total_tokens":11}}\n\n'
        )
        rest = (
            self.chunk(delta={"content": "etliv zapisano, to je presenetliv zapisano."})
            + self.chunk(delta={}, finish="stop")
            + usage_chunk
            + "data: [DONE]\n\n"
        )
        ChatUpstream.source = (first + rest).encode()
        gate = threading.Event()
        ChatUpstream.stream_gate = gate
        ChatUpstream.chunk_written = threading.Event()
        # The pre-gate slice covers the whole mixed frame.
        ChatUpstream.chunk_split = len(first.encode())
        client, response = self.request_sse(
            self.chat_body_request(stream=True)
        )
        self.assertEqual(response.status, 200)
        received = b""

        def read_all() -> None:
            nonlocal received
            while True:
                chunk = response.read1(65536)
                if not chunk:
                    break
                received += chunk

        reader = threading.Thread(target=read_all)
        reader.start()
        self.assertTrue(ChatUpstream.chunk_written.wait(5))
        # Wait until the client has actually received the reasoning.
        deadline = time.monotonic() + 10
        while b"Mislim... " not in received and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertIn(b"Mislim... ", received)
        # The upstream is STILL held open, and the mixed frame's answer
        # content was withheld (the early projection carries no content
        # key at all).
        self.assertFalse(gate.is_set())
        self.assertNotIn(b'"content"', received)
        gate.set()
        reader.join(15)
        self.assertFalse(reader.is_alive())
        full = received
        client.close()
        # Reconstruct the answer from the delivered content deltas.
        content = self._reconstruct(full)
        self.assertEqual(content, _TEXT_EDITED_T0)
        # Terminal framing: one finish, one usage-only chunk and one
        # [DONE], in that stream order.  The proxy re-renders held
        # frames compactly, so the wire frames are parsed instead of
        # literal-matched.
        frames = []
        for line in full.split(b"\n"):
            if not line.startswith(b"data: "):
                continue
            payload = line[6:]
            frames.append(None if payload == b"[DONE]" else json.loads(payload))
        finish_positions = [
            i
            for i, frame in enumerate(frames)
            if frame is not None
            and any(
                isinstance(choice, dict)
                and choice.get("finish_reason") == "stop"
                for choice in frame.get("choices", [])
            )
        ]
        usage_positions = [
            i
            for i, frame in enumerate(frames)
            if frame is not None and "usage" in frame
        ]
        done_positions = [i for i, frame in enumerate(frames) if frame is None]
        self.assertEqual(len(finish_positions), 1)
        self.assertEqual(len(usage_positions), 1)
        self.assertEqual(len(done_positions), 1)
        self.assertLess(finish_positions[0], usage_positions[0])
        self.assertLess(usage_positions[0], done_positions[0])
        self.assertEqual(full.count(b"Mislim... "), 1)
        self.assertEqual(len(_FakeUpstream.recorded), 1)

    def test_unterminated_trailing_frame_no_review_and_preserved(self):
        # A valid stop + DONE completion followed by an UNTERMINATED
        # trailing frame at EOF is not a clean chat stream: the
        # listener must not dispatch review (the scripted reviewer
        # would otherwise edit), must keep the answer unedited, must
        # attach no metadata, and must preserve the trailing bytes
        # verbatim.
        source = (
            self.chunk(delta={"role": "assistant", "content": TEXT})
            + self.chunk(delta={}, finish="stop")
            + "data: [DONE]\n\n"
            + "data: {"
        )
        ChatUpstream.source = source.encode()
        client, response = self.request_sse(self.chat_body_request(stream=True))
        self.assertEqual(response.status, 200)
        full = response.read()
        client.close()
        self.assertEqual(_FakeUpstream.recorded, [])
        self.assertEqual(self._reconstruct(full), TEXT)
        self.assertNotIn(b"llm_language_repair", full)
        self.assertEqual(full.count(b"data: [DONE]"), 1)
        self.assertTrue(full.endswith(b"data: {"))

    @staticmethod
    def _reconstruct(raw: bytes) -> str:
        parts = []
        for line in raw.split(b"\n"):
            if not line.startswith(b"data: "):
                continue
            payload = line[6:]
            if payload == b"[DONE]":
                continue
            try:
                value = json.loads(payload)
            except ValueError:
                continue
            for choice in value.get("choices", []):
                delta = choice.get("delta")
                if isinstance(delta, dict) and isinstance(delta.get("content"), str):
                    parts.append(delta["content"])
        return "".join(parts)

    def chat_body_request(self, **extra):
        payload = {
            "model": "synthetic",
            "messages": [{"role": "user", "content": "Pozdrav."}],
        }
        payload.update(extra)
        return json.dumps(payload, ensure_ascii=False).encode()


if __name__ == "__main__":
    unittest.main()

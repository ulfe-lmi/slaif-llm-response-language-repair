"""Contract tests for the plain-terminal repair chat example.

Every test drives the real ``examples/repair_chat.py`` as a subprocess
against an owned loopback HTTP server (``127.0.0.1`` port 0) with purely
synthetic Codex homes, TOML configs, catalogs and credentials: no real
profile, no real key, no network beyond the loopback interfaces.

The client's transport is the official OpenAI Python SDK (pinned in the
``client`` dependency group); the owned server speaks raw HTTP bytes, so
the SDK's real request serialisation, SSE parser, typed event boundary and
error mapping are exercised end to end.  The request mode is fixed per run:
buffered (default, JSON responses) or ``--stream`` (SSE responses, with the
R3 JSON fallback when the server actually returns JSON).
"""

from __future__ import annotations

import contextlib
import json
import os
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Iterator, Sequence
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
CLIENT = REPO_ROOT / "examples" / "repair_chat.py"
KEY_ENV = "SYN_042_KEY"
KEY = "synthetic-042-key"
STREAM_ARGS = ("--stream",)

CATALOG_2 = {
    "models": [
        {
            "slug": "alpha",
            "display_name": "First",
            "default_reasoning_level": "medium",
            "supported_reasoning_levels": [{"effort": "low"}, {"effort": "medium"}],
        },
        {
            "slug": "beta",
            "display_name": "Second",
            "default_reasoning_level": "low",
            "supported_reasoning_levels": [
                {"effort": "low"},
                {"effort": "medium"},
                {"effort": "high"},
            ],
        },
    ]
}


class Request:
    """One request observed by the owned loopback server."""

    def __init__(self, method: str, path: str, headers: dict[str, str], body: bytes) -> None:
        self.method = method
        self.path = path
        self.headers = headers
        self.body = body

    def header(self, name: str) -> str | None:
        for key, value in self.headers.items():
            if key.lower() == name.lower():
                return value
        return None

    @property
    def json_body(self) -> Any:
        # The outgoing request body is untrusted-by-design JSON; tests
        # index it directly.
        return json.loads(self.body.decode("utf-8"))


class Server:
    """Owned ThreadingHTTPServer with scripted responses per POST index.

    Response specs: ``status``, ``headers`` and ``chunks`` (bytes, or a
    ``("wait", event)`` tuple that holds the stream until the event is
    set).  HTTP/1.0 close-delimited bodies keep the reads simple for both
    the SDK transport and the test assertions.  Handler threads are
    non-daemon; unexpected handler errors (other than client disconnects)
    are collected and asserted on in :meth:`stop`, so a fixture bug can
    never masquerase as a pass.
    """

    def __init__(self, responses: list[dict[str, Any]] | None = None) -> None:
        self.requests: list[Request] = []
        self.responses = list(responses or [])
        self.handler_errors: list[str] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            timeout = 30  # finite deadline for accepted sockets

            def log_message(self, *args: object) -> None:
                pass

            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length)
                outer.requests.append(
                    Request("POST", self.path, dict(self.headers.items()), body)
                )
                spec: dict[str, Any] = outer.responses.pop(0) if outer.responses else {}
                self.send_response(int(spec.get("status", 200)))
                for name, value in spec.get("headers", {}).items():
                    self.send_header(name, value)
                self.end_headers()
                for chunk in spec.get("chunks", []):
                    if isinstance(chunk, tuple):
                        chunk[1].wait(30)
                    else:
                        self.wfile.write(chunk)
                        self.wfile.flush()

            def do_GET(self) -> None:
                outer.requests.append(
                    Request("GET", self.path, dict(self.headers.items()), b"")
                )
                self.send_response(404)
                self.end_headers()

        def _collect_error(request: object, client_address: object) -> None:
            # Client disconnects (timeout/SIGINT aborts) are expected;
            # anything else is collected and asserted on in stop().
            exc = sys.exc_info()[1]
            if exc is None or isinstance(exc, (BrokenPipeError, ConnectionResetError)):
                return
            outer.handler_errors.append(f"{type(exc).__name__}: {exc}")

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.httpd.daemon_threads = False
        self.httpd.handle_error = _collect_error  # type: ignore[method-assign]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=False)
        self._released = False

    @property
    def port(self) -> int:
        return self.httpd.server_address[1]

    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}/v1"

    def start(self) -> None:
        self.thread.start()

    def release(self) -> None:
        """Idempotent resource release: stop serving, close the socket and
        join all owned threads.  Fixture holds must already be released by
        the caller (finally blocks); this never masks handler errors."""
        if self._released:
            return
        self._released = True
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(10)
        if self.thread.is_alive():
            raise RuntimeError("owned server thread did not terminate")

    def stop(self) -> None:
        # Release first so cleanup completes even when the error
        # assertions below fail.
        self.release()
        assert self.handler_errors == [], self.handler_errors


@contextlib.contextmanager
def owned_server(responses: list[dict[str, Any]] | None = None) -> Iterator[Server]:
    server = Server(responses)
    server.start()
    try:
        yield server
    finally:
        server.stop()


def write_home(base: Path, config: str | None, models: str | None = None) -> Path:
    """Create a synthetic codex home under ``base``; returns the home dir."""
    home = base / "codex-home"
    home.mkdir(parents=True, exist_ok=True)
    if config is not None:
        (home / "config.toml").write_text(config, encoding="utf-8")
    if models is not None:
        (home / "models.json").write_text(models, encoding="utf-8")
    return home


def config_for(
    server: Server | None = None,
    *,
    base_url: str | None = None,
    model: str | None = "alpha",
    effort: str | None = "low",
    catalog: str | None = None,
    wire_api: str = "responses",
    bearer: bool = False,
    headers: dict[str, str] | None = None,
    extra: str = "",
) -> str:
    if base_url is None:
        assert server is not None, "config_for needs server or base_url"
        base_url = server.base_url()
    lines = [f'model = "{model}"', 'model_provider = "prov"']
    if effort is not None:
        lines.append(f'model_reasoning_effort = "{effort}"')
    if catalog is not None:
        lines.append(f'model_catalog_json = "{catalog}"')
    lines += [
        "",
        "[model_providers.prov]",
        'name = "Synthetic"',
        f'base_url = "{base_url}"',
        f'wire_api = "{wire_api}"',
        "requires_openai_auth = false",
    ]
    if bearer:
        lines.append(f'experimental_bearer_token = "{KEY}"')
    else:
        lines.append(f'env_key = "{KEY_ENV}"')
    if headers:
        lines.append("[model_providers.prov.http_headers]")
        for name, value in headers.items():
            lines.append(f"{name} = {json.dumps(value)}")
    if extra:
        lines.append(extra)
    return "\n".join(lines) + "\n"


def env_for(home: Path, **extra: str) -> dict[str, str]:
    env = {
        "HOME": str(home.parent),
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        KEY_ENV: KEY,
    }
    env.update(extra)
    return env


def run_client(
    home: Path,
    stdin: str,
    args: tuple[str, ...] = (),
    *,
    timeout: float = 30,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(CLIENT), "--codex-home", str(home), *args],
        input=stdin,
        capture_output=True,
        text=True,
        timeout=timeout,
        cwd=str(REPO_ROOT),
        env=env or env_for(home),
    )


def sse(obj: object) -> bytes:
    return ("data: " + json.dumps(obj, ensure_ascii=False) + "\r\n\r\n").encode("utf-8")


def response_obj(
    status: str = "completed",
    output: list[dict[str, object]] | None = None,
    extension: dict[str, object] | None = None,
    error: object = None,
) -> dict[str, object]:
    # The SDK's typed Response model requires a minimal set of fields; the
    # fixture supplies them so only the fields under test vary.  Unknown
    # root fields (the repair extension) survive via the SDK's
    # extra-fields retention.
    value: dict[str, object] = {
        "id": "resp_1",
        "object": "response",
        "created_at": 1,
        "model": "synthetic-model",
        "status": status,
        "error": error,
        "output": output if output is not None else [],
        "parallel_tool_calls": True,
        "tool_choice": "auto",
        "tools": [],
    }
    if extension is not None:
        value["llm_language_repair"] = extension
    return value


def message_output(text: str) -> dict[str, object]:
    return {
        "type": "message",
        "id": "m1",
        "status": "completed",
        "role": "assistant",
        "content": [{"type": "output_text", "text": text, "annotations": []}],
    }


def reasoning_output(
    item_id: str,
    content: list[dict[str, object]] | None = None,
    summary: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    value: dict[str, object] = {"type": "reasoning", "id": item_id, "status": "completed"}
    if content is not None:
        value["content"] = content
    if summary is not None:
        value["summary"] = summary
    return value


def json_spec(value: object, status: int = 200) -> dict[str, object]:
    return {
        "status": status,
        "headers": {"Content-Type": "application/json"},
        "chunks": [json.dumps(value, ensure_ascii=False).encode("utf-8")],
    }


def sse_spec(chunks: Sequence[object]) -> dict[str, object]:
    return {
        "status": 200,
        "headers": {"Content-Type": "text/event-stream"},
        "chunks": list(chunks),
    }


def stdout_lines(proc: subprocess.CompletedProcess[str]) -> list[str]:
    return proc.stdout.splitlines()

def test_help_exits_zero_without_network(tmp_path: Path) -> None:
    proc = run_client(tmp_path / "no-such-home", "", args=("--help",))
    assert proc.returncode == 0
    assert "usage" in proc.stdout
    assert "/model" in proc.stdout and "/thinking" in proc.stdout


def test_missing_config_fails_clearly(tmp_path: Path) -> None:
    home = write_home(tmp_path, None)
    with owned_server() as server:
        proc = run_client(home, "Hej.\n")
    assert proc.returncode == 1
    assert "no configuration found" in proc.stderr
    assert server.requests == []


def test_missing_profile_refuses_silent_fallback(tmp_path: Path) -> None:
    with owned_server() as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n", args=("--profile", "ghost"))
    assert proc.returncode == 1
    assert "profile 'ghost' not found" in proc.stderr
    assert "refusing" in proc.stderr
    assert server.requests == []


def test_profile_table_inherits_root_settings(tmp_path: Path) -> None:
    with owned_server([json_spec(response_obj(output=[message_output("Odgovor.")]))]) as server:
        config = config_for(server, model="alpha") + '\n[profiles.pick]\nmodel = "beta"\n'
        home = write_home(tmp_path, config)
        proc = run_client(home, "Hej.\n", args=("--profile", "pick"))
    assert proc.returncode == 0
    assert len(server.requests) == 1
    body = server.requests[0].json_body
    assert body["model"] == "beta"
    assert body["reasoning"] == {"effort": "low"}  # inherited from root config


def test_standalone_profile_is_complete_selected_file(tmp_path: Path) -> None:
    with owned_server([json_spec(response_obj(output=[message_output("Odgovor.")]))]) as other:
        config_other = config_for(other, model="gamma", effort="high")
        with owned_server() as root_server:
            home = write_home(tmp_path, config_for(root_server, model="alpha"))
            (home / "beta.config.toml").write_text(config_other, encoding="utf-8")
            proc = run_client(home, "Hej.\n", args=("--profile", "beta"))
    assert proc.returncode == 0
    assert len(other.requests) == 1
    assert other.requests[0].json_body["model"] == "gamma"
    assert other.requests[0].json_body["reasoning"] == {"effort": "high"}
    assert root_server.requests == []


def test_cli_overrides_profile_and_root(tmp_path: Path) -> None:
    with owned_server(
        [
            json_spec(response_obj(output=[message_output("A")])),
            json_spec(response_obj(output=[message_output("B")])),
        ]
    ) as server:
        home = write_home(tmp_path, config_for(server), models=json.dumps(CATALOG_2))
        proc = run_client(
            home, "Hej.\n", args=("--model", "beta", "--thinking", "high")
        )
    assert proc.returncode == 0
    body = server.requests[0].json_body
    assert body["model"] == "beta"
    assert body["reasoning"] == {"effort": "high"}


def test_models_flag_overrides_broken_catalog_path(tmp_path: Path) -> None:
    explicit = tmp_path / "explicit-catalog.json"
    explicit.write_text(json.dumps({"models": [{"slug": "gamma"}]}), encoding="utf-8")
    with owned_server([json_spec(response_obj(output=[message_output("Odgovor.")]))]) as server:
        home = write_home(
            tmp_path, config_for(server, model="gamma", catalog="missing.json")
        )
        proc = run_client(home, "Hej.\n", args=("--models", str(explicit)))
    assert proc.returncode == 0
    assert server.requests[0].json_body["model"] == "gamma"


def test_relative_catalog_resolved_against_config_dir(tmp_path: Path) -> None:
    with owned_server([json_spec(response_obj(output=[message_output("Odgovor.")]))]) as server:
        home = write_home(
            tmp_path,
            config_for(server, model="alpha", catalog="models.json"),
            models=json.dumps(CATALOG_2),
        )
        proc = run_client(home, "Hej.\n")
    assert proc.returncode == 0
    assert server.requests[0].json_body["model"] == "alpha"


def test_tilde_catalog_expanded_from_home(tmp_path: Path) -> None:
    (tmp_path / "models.json").write_text(json.dumps(CATALOG_2), encoding="utf-8")
    with owned_server([json_spec(response_obj(output=[message_output("Odgovor.")]))]) as server:
        home = write_home(
            tmp_path, config_for(server, model="alpha", catalog="~/models.json")
        )
        proc = run_client(home, "Hej.\n")
    assert proc.returncode == 0
    assert server.requests[0].json_body["model"] == "alpha"


def test_catalog_not_found_fails(tmp_path: Path) -> None:
    with owned_server() as server:
        home = write_home(tmp_path, config_for(server, catalog="missing.json"))
        proc = run_client(home, "Hej.\n")
    assert proc.returncode == 1
    assert "model catalog not found" in proc.stderr
    assert server.requests == []


def test_non_responses_wire_api_rejected(tmp_path: Path) -> None:
    with owned_server() as server:
        home = write_home(tmp_path, config_for(server, wire_api="chat"))
        proc = run_client(home, "Hej.\n")
    assert proc.returncode == 1
    assert "only the Responses wire API" in proc.stderr
    assert server.requests == []


def test_env_key_unset_fails(tmp_path: Path) -> None:
    with owned_server() as server:
        home = write_home(tmp_path, config_for(server))
        env = env_for(home)
        del env[KEY_ENV]
        proc = run_client(home, "Hej.\n", env=env)
    assert proc.returncode == 1
    assert f"'{KEY_ENV}' is not set" in proc.stderr
    assert server.requests == []


def test_oauth_only_provider_gets_fixed_explanation(tmp_path: Path) -> None:
    with owned_server() as server:
        home = write_home(tmp_path, config_for(server).replace(f'env_key = "{KEY_ENV}"\n', ""))
        proc = run_client(home, "Hej.\n")
    assert proc.returncode == 1
    assert "auth.json" in proc.stderr and "OAuth" in proc.stderr
    assert "Traceback" not in proc.stderr
    assert server.requests == []


def test_invalid_env_key_credential_rejected_without_echo(tmp_path: Path) -> None:
    sentinel = "bad-env-credential"
    with owned_server() as server:
        home = write_home(tmp_path, config_for(server))
        env = env_for(home, **{KEY_ENV: f"line1\n{sentinel}\u001b[31m"})
        proc = run_client(home, "Hej.\n", env=env)
    assert proc.returncode == 1
    assert "not a valid single-line printable ASCII header value" in proc.stderr
    assert sentinel not in proc.stdout + proc.stderr
    assert "Traceback" not in proc.stderr
    assert server.requests == []


def test_invalid_direct_bearer_credential_rejected_without_echo(tmp_path: Path) -> None:
    sentinel = "bad-bearer-credential"
    # TOML-escaped control characters decode to a real CR/LF + BEL value.
    escaped = f"{sentinel}\\r\\nEvil: 1\\u0007"
    with owned_server() as server:
        config = config_for(server, bearer=True).replace(f'"{KEY}"', f'"{escaped}"')
        home = write_home(tmp_path, config)
        proc = run_client(home, "Hej.\n")
    assert proc.returncode == 1
    assert "not a valid single-line printable ASCII header value" in proc.stderr
    assert sentinel not in proc.stdout + proc.stderr
    assert "Traceback" not in proc.stderr
    assert server.requests == []


def test_url_scheme_userinfo_and_trailing_responses_rejected(tmp_path: Path) -> None:
    for base_url, needle in (
        ("ftp://127.0.0.1:1/v1", "unsupported URL scheme"),
        ("http://user:pass@127.0.0.1:1/v1", "userinfo"),
        ("http://127.0.0.1:1/v1/responses", "must not already end"),
    ):
        with owned_server() as server:
            broken = config_for(server).replace(
                f'base_url = "{server.base_url()}"', f'base_url = "{base_url}"'
            )
            home = write_home(tmp_path / needle, broken)
            proc = run_client(home, "Hej.\n")
        assert proc.returncode == 1, base_url
        assert needle in proc.stderr
        assert server.requests == []


def test_codex_home_environment_variable_is_ignored(tmp_path: Path) -> None:
    with owned_server(
        [json_spec(response_obj(output=[message_output("Pravi.")]))]
    ) as real, owned_server() as decoy:
        decoy_home = write_home(tmp_path / "decoy", config_for(decoy, model="decoy-model"))
        real_home = write_home(tmp_path, config_for(real))
        proc = run_client(
            real_home,
            "Hej.\n",
            env=env_for(real_home, CODEX_HOME=str(decoy_home)),
        )
    assert proc.returncode == 0
    assert len(real.requests) == 1
    assert decoy.requests == []


# ---------------------------------------------------------------------------
# Request shape, header invariants, history
# ---------------------------------------------------------------------------


def test_request_shape_and_client_owned_headers(tmp_path: Path) -> None:
    with owned_server(
        [json_spec(response_obj(output=[message_output("Odgovor.")]))]
    ) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Pozdrav.\n")
    assert proc.returncode == 0
    req = server.requests[0]
    assert req.method == "POST" and req.path == "/v1/responses"
    body = req.json_body
    assert body["model"] == "alpha"
    # Buffered mode is the default: the SDK request carries stream=False.
    assert body["store"] is False and body["stream"] is False
    assert body["reasoning"] == {"effort": "low"}
    assert body["input"] == [
        {"role": "user", "content": [{"type": "input_text", "text": "Pozdrav."}]}
    ]
    for forbidden in ("tools", "previous_response_id", "conversation", "metadata"):
        assert forbidden not in body
    # Order 044-a: the extension is automatic on the proxy side; the
    # client sends no opt-in header at all.
    assert req.header("X-LLM-Language-Repair-Details") is None
    assert req.header("Authorization") == f"Bearer {KEY}"
    assert (req.header("Content-Type") or "").startswith("application/json")
    assert "request mode: buffered (completed response)" in proc.stdout


def test_stream_flag_requests_streamed_events(tmp_path: Path) -> None:
    with owned_server(
        [sse_spec([sse({"type": "response.completed", "response": response_obj(
            output=[message_output("Odgovor.")])})])]
    ) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Pozdrav.\n", args=STREAM_ARGS)
    assert proc.returncode == 0
    body = server.requests[0].json_body
    assert body["stream"] is True and body["store"] is False
    assert "request mode: stream (live events)" in proc.stdout
    assert "Delivered response" in proc.stdout


def test_history_is_delivered_only_across_turns(tmp_path: Path) -> None:
    first = response_obj(
        output=[message_output("Prvi odgovor.")],
        extension={
            "version": 1,
            "status": "complete",
            "output_index": 0,
            "content_index": 0,
            "original_text": "IZVIRNIK-tekst",
        },
    )
    with owned_server(
        [
            json_spec(first),
            json_spec(response_obj(output=[message_output("Drugi odgovor.")])),
        ]
    ) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Prvi.\nDrugi.\n")
    assert proc.returncode == 0
    second_input = server.requests[1].json_body["input"]
    assert second_input == [
        {"role": "user", "content": [{"type": "input_text", "text": "Prvi."}]},
        {
            "role": "assistant",
            "content": [{"type": "input_text", "text": "Prvi odgovor."}]},
        {"role": "user", "content": [{"type": "input_text", "text": "Drugi."}]},
    ]
    second_raw = json.dumps(second_input, ensure_ascii=False)
    assert "IZVIRNIK-tekst" not in second_raw
    assert "llm_language_repair" not in second_raw


def test_noncompleted_terminal_not_committed(tmp_path: Path) -> None:
    # Both turns run in stream mode: a completed event carrying a
    # non-completed response must not commit; the following valid turn
    # starts from only its new prompt.
    held = sse_spec(
        [sse({"type": "response.completed",
              "response": response_obj(status="in_progress")})]
    )
    good = sse_spec(
        [sse({"type": "response.completed",
              "response": response_obj(output=[message_output("Veljaven.")])})]
    )
    with owned_server([held, good]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Neveljaven.\nVeljaven.\n", args=STREAM_ARGS)
    assert proc.returncode == 0
    assert len(server.requests) == 2
    assert len(server.requests[1].json_body["input"]) == 1
    assert proc.stdout.count("Delivered response") == 1
    assert "response failed on the endpoint" in proc.stdout


def test_json_terminal_statuses_rejected(tmp_path: Path) -> None:
    cases = (
        (
            response_obj(status="queued", output=[message_output("X")]),
            "response failed on the endpoint",
        ),
        (
            response_obj(status="incomplete", output=[message_output("X")]),
            "response incomplete on the endpoint",
        ),
        (
            response_obj(
                status="completed",
                output=[message_output("X")],
                error={"code": "boom", "message": "synthetic failure"},
            ),
            "response failed on the endpoint",
        ),
    )
    for index, (value, expected) in enumerate(cases):
        with owned_server([json_spec(value)]) as server:
            home = write_home(tmp_path / str(index), config_for(server))
            proc = run_client(home, "Hej.\n")
        assert expected in proc.stdout, (index, proc.stdout)
        assert "Delivered response" not in proc.stdout
        assert server.requests[0] is not None


def test_completed_without_answer_text_not_committed(tmp_path: Path) -> None:
    value = response_obj(
        output=[
            reasoning_output("r1", content=[{"type": "reasoning.text", "text": "misel"}])
        ]
    )
    with owned_server([json_spec(value)]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n")
    assert proc.returncode == 0
    assert "No assistant answer text was returned" in proc.stdout
    assert "Delivered response" not in proc.stdout


def test_buffered_non_object_and_invalid_body_rejected(tmp_path: Path) -> None:
    # Buffered mode: the SDK's typed Response boundary rejects a
    # non-object JSON body and a non-JSON body with fixed, secret-free
    # diagnostics instead of a traceback.
    for index, (chunks, expected) in enumerate(
        [
            # The SDK returns a non-object JSON body as-is; the client
            # rejects it with the fixed non-object diagnostic.
            ([json.dumps([1, 2]).encode()], "non-object JSON"),
            ([b"not json at all"], "malformed data"),
        ]
    ):
        with owned_server(
            [{"status": 200, "headers": {"Content-Type": "application/json"}, "chunks": chunks}]
        ) as server:
            home = write_home(tmp_path / str(index), config_for(server))
            proc = run_client(home, "Hej.\n")
        assert expected in proc.stdout, (index, proc.stdout)
        assert "Delivered response" not in proc.stdout
        assert proc.returncode == 0
        assert "Traceback" not in proc.stderr


def test_buffered_invalid_utf8_body_rejected_without_traceback(tmp_path: Path) -> None:
    # The invalid byte is not valid UTF-8; the owned server sends it in a
    # JSON content type.  The client must fail with the fixed malformed
    # diagnostic and return to the prompt, without a traceback.
    with owned_server(
        [{"status": 200, "headers": {"Content-Type": "application/json"},
          "chunks": [b"\xff\xfe not utf-8"]}]
    ) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n")
    assert proc.returncode == 0
    assert "malformed data" in proc.stdout
    assert "Delivered response" not in proc.stdout
    assert "Traceback" not in proc.stderr


# ---------------------------------------------------------------------------
# SSE integrity and untrusted-input safety
# ---------------------------------------------------------------------------


def test_named_sse_fields_accepted_before_data(tmp_path: Path) -> None:
    chunks = [
        b"event: response.completed\r\nid: synthetic-1\r\nretry: 1000\r\n",
        sse({"type": "response.completed", "response": response_obj(
            output=[message_output("Odgovor.")])}),
    ]
    with owned_server([sse_spec(chunks)]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n", args=STREAM_ARGS)
    assert proc.returncode == 0
    assert "Delivered response" in proc.stdout
    assert "Odgovor." in proc.stdout
    assert "Original response was not provided." in proc.stdout


def test_malformed_sse_data_is_honest_failure(tmp_path: Path) -> None:
    chunks = [
        b"data: {broken}\r\n\r\n",
        sse({"type": "response.completed", "response": response_obj(
            output=[message_output("Odgovor.")])}),
    ]
    with owned_server([sse_spec(chunks)]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\nDrugic.\n", args=STREAM_ARGS)
    assert "malformed stream data" in proc.stdout
    assert "Delivered response" not in proc.stdout
    assert "Traceback" not in proc.stderr
    assert proc.returncode == 0
    assert len(server.requests) == 2
    assert len(server.requests[1].json_body["input"]) == 1


def test_stream_invalid_utf8_is_honest_failure(tmp_path: Path) -> None:
    # The SDK's SSE decoder decodes lines as UTF-8; an invalid byte is a
    # stream failure with a fixed diagnostic, not a traceback.
    chunks = [
        b"data: {\"type\": \"response.created\",\r\n \xff",
    ]
    with owned_server([sse_spec(chunks)]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n", args=STREAM_ARGS)
    assert proc.returncode == 0
    assert "invalid UTF-8" in proc.stdout
    assert "Delivered response" not in proc.stdout
    assert "Traceback" not in proc.stderr


def test_non_object_sse_frame_is_malformed(tmp_path: Path) -> None:
    # The SDK yields non-object frames as-is; the client detects the
    # missing string event type and fails honestly.
    chunks = [
        b"data: [1, 2]\r\n\r\n",
        sse({"type": "response.completed", "response": response_obj(
            output=[message_output("Odgovor.")])}),
    ]
    with owned_server([sse_spec(chunks)]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n", args=STREAM_ARGS)
    assert "malformed stream data" in proc.stdout
    assert "Delivered response" not in proc.stdout


def test_line_without_field_ends_stream_without_terminal(tmp_path: Path) -> None:
    # The SDK's spec-compliant decoder ignores a line that forms no SSE
    # field, so a frame-less stream simply never reaches a terminal event.
    with owned_server([sse_spec([b"garbageline\r\n\r\n"])]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n", args=STREAM_ARGS)
    assert "stream ended before completion" in proc.stdout
    assert "Delivered response" not in proc.stdout
    assert "Traceback" not in proc.stderr


def test_unknown_wellformed_event_types_ignored(tmp_path: Path) -> None:
    chunks = [
        sse({"type": "response.created", "response": response_obj()}),
        sse({"type": "response.synthetic_marker", "value": 1}),
        sse({"type": "response.completed", "response": response_obj(
            output=[message_output("Odgovor.")])}),
    ]
    with owned_server([sse_spec(chunks)]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n", args=STREAM_ARGS)
    assert proc.returncode == 0
    assert "Delivered response" in proc.stdout
    assert "Odgovor." in proc.stdout


def test_premature_eof_is_not_success(tmp_path: Path) -> None:
    chunks = [
        sse({"type": "response.reasoning_text.delta", "item_id": "rs_1",
             "output_index": 0, "content_index": 0, "delta": "del"}),
    ]
    with owned_server([sse_spec(chunks)]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n", args=STREAM_ARGS)
    assert "stream ended before completion" in proc.stdout
    assert "Delivered response" not in proc.stdout
    assert proc.returncode == 0


def test_response_failed_and_incomplete_events(tmp_path: Path) -> None:
    for index, (event_type, expected) in enumerate(
        [("response.failed", "response failed on the endpoint"),
         ("response.incomplete", "response incomplete on the endpoint")]
    ):
        with owned_server(
            [sse_spec([sse({"type": event_type, "response": response_obj()})])]
        ) as server:
            home = write_home(tmp_path / str(index), config_for(server))
            proc = run_client(home, "Hej.\n", args=STREAM_ARGS)
        assert expected in proc.stdout
        assert "Delivered response" not in proc.stdout


def test_known_stream_failure_code_is_fixed_diagnostic(tmp_path: Path) -> None:
    # The closed-set gateway code becomes a fixed, content-free diagnostic;
    # the server-provided message (carrying a synthetic credential) is never
    # echoed.
    failed = response_obj(
        status="failed",
        error={"code": "responses_stream_event_not_supported", "message": KEY},
    )
    chunks = [
        sse({"type": "response.created", "response": response_obj()}),
        sse({"type": "response.failed", "response": failed}),
    ]
    with owned_server([sse_spec(chunks)]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n", args=STREAM_ARGS)
    assert proc.returncode == 0
    assert "responses_stream_event_not_supported" in proc.stdout
    assert "without --stream" in proc.stdout
    assert KEY not in proc.stdout + proc.stderr
    assert "Delivered response" not in proc.stdout


def test_error_event_payload_never_echoed(tmp_path: Path) -> None:
    secret_event = sse({"type": "error", "code": KEY, "message": KEY,
                        "sequence_number": 0})
    with owned_server([sse_spec([secret_event])]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n", args=STREAM_ARGS)
    assert "the endpoint reported an error" in proc.stdout
    assert KEY not in proc.stdout + proc.stderr
    assert "Delivered response" not in proc.stdout


def test_http_error_and_bearer_never_printed(tmp_path: Path) -> None:
    with owned_server(
        [
            {"status": 500, "headers": {"Content-Type": "text/plain"},
             "chunks": [f"secret {KEY}".encode()]},
        ]
    ) as server:
        home = write_home(tmp_path, config_for(server, bearer=True))
        proc = run_client(home, "Hej.\n")
    assert proc.returncode == 0
    assert "HTTP 500 from the endpoint" in proc.stdout
    assert KEY not in proc.stdout + proc.stderr


def test_redirect_is_refused_without_cross_origin_request(tmp_path: Path) -> None:
    with owned_server() as sink:
        redirect = {"status": 302, "headers": {"Location": f"http://127.0.0.1:{sink.port}/sink"},
                    "chunks": []}
        with owned_server([redirect]) as server:
            home = write_home(tmp_path, config_for(server))
            proc = run_client(home, "Hej.\n")
    assert proc.returncode == 0
    assert "HTTP 302 from the endpoint" in proc.stdout
    assert "Delivered response" not in proc.stdout
    assert sink.requests == []


def test_timeout_mid_stream_returns_to_prompt(tmp_path: Path) -> None:
    hold = threading.Event()
    chunks = [
        sse({"type": "response.reasoning_text.delta", "item_id": "rs_1",
             "output_index": 0, "content_index": 0, "delta": "del"}),
        ("wait", hold),
    ]
    with owned_server([sse_spec(chunks)]) as server:
        home = write_home(tmp_path, config_for(server))
        try:
            proc = run_client(home, "Hej.\n/quit\n", args=STREAM_ARGS + ("--timeout", "1"))
        finally:
            hold.set()
    assert proc.returncode == 0
    assert "request timed out after 1 seconds" in proc.stdout
    assert "Delivered response" not in proc.stdout


def test_stream_json_fallback_read_timeout_returns_to_prompt(tmp_path: Path) -> None:
    # --stream receives a JSON content type and the body is held: the
    # owned response read must surface the finite timeout as a fixed
    # diagnostic (no traceback, back at the prompt), not an uncaught
    # transport exception.
    hold = threading.Event()
    spec = {
        "status": 200,
        "headers": {"Content-Type": "application/json"},
        "chunks": [b'{"partial": ', ("wait", hold)],
    }
    with owned_server([spec]) as server:
        home = write_home(tmp_path, config_for(server))
        try:
            proc = run_client(home, "Hej.\n/quit\n", args=STREAM_ARGS + ("--timeout", "0.3"))
        finally:
            hold.set()
    assert proc.returncode == 0
    assert "request timed out after 0.3 seconds" in proc.stdout
    assert "Delivered response" not in proc.stdout
    assert "Traceback" not in proc.stderr
# ---------------------------------------------------------------------------
# R3 JSON fallback (stream request, JSON reply) and SDK typed boundary
# ---------------------------------------------------------------------------


def test_stream_mode_json_fallback_delivers(tmp_path: Path) -> None:
    # --stream with a server that actually answers application/json: the
    # same single request is parsed through the SDK's typed Response model
    # and commits exactly like the buffered path (R3 honest JSON fallback).
    value = response_obj(
        output=[
            reasoning_output("r1", summary=[{"type": "summary_text", "text": "misel"}]),
            message_output("Odgovor."),
        ],
        extension={
            "version": 1,
            "status": "complete",
            "output_index": 1,
            "content_index": 0,
            "original_text": "Izvirnik.",
        },
    )
    with owned_server([json_spec(value)]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n", args=STREAM_ARGS)
    assert proc.returncode == 0
    assert server.requests[0].json_body["stream"] is True
    assert "Delivered response" in proc.stdout
    assert "Odgovor." in proc.stdout
    assert "Izvirnik." in proc.stdout
    assert "misel" in proc.stdout
    assert "Original response was not provided." not in proc.stdout


def test_stream_mode_mixed_sse_then_json_turns(tmp_path: Path) -> None:
    # One run, two turns, stream mode: the first reply is SSE and the
    # second is JSON (as the gateway may answer either way per request).
    # Both must commit, and the second request carries the delivered-only
    # history of the first.
    sse_turn = sse_spec(
        [sse({"type": "response.completed",
              "response": response_obj(output=[message_output("Prvi.")])})]
    )
    json_turn = json_spec(response_obj(output=[message_output("Drugi.")]))
    with owned_server([sse_turn, json_turn]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Prvi.\nDrugi.\n", args=STREAM_ARGS)
    assert proc.returncode == 0
    assert proc.stdout.count("Delivered response") == 2
    assert "Prvi." in proc.stdout and "Drugi." in proc.stdout
    second_input = server.requests[1].json_body["input"]
    assert second_input == [
        {"role": "user", "content": [{"type": "input_text", "text": "Prvi."}]},
        {"role": "assistant", "content": [{"type": "input_text", "text": "Prvi."}]},
        {"role": "user", "content": [{"type": "input_text", "text": "Drugi."}]},
    ]


def test_unknown_terminal_namespace_preserved_and_ignored(tmp_path: Path) -> None:
    # The SDK preserves an unknown output-item namespace on its typed
    # model (it does not reject the whole response).  The client's
    # answer contract is unaffected: the valid message item is the only
    # answer material, the nested look-alike original of the unknown item
    # is never printed, and the fixed missing-original line is shown
    # because the root extension is absent.
    value = response_obj(
        output=[
            {"type": "llm_language_repair", "id": "x", "original_text": "Ne sme."},
            message_output("Odgovor."),
        ]
    )
    with owned_server([json_spec(value)]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n")
    assert proc.returncode == 0
    assert "Delivered response" in proc.stdout
    assert "Odgovor." in proc.stdout
    assert "Ne sme." not in proc.stdout
    assert "Original response was not provided." in proc.stdout
    assert "Traceback" not in proc.stderr


def test_startup_shows_selected_mode(tmp_path: Path) -> None:
    with owned_server(
        [json_spec(response_obj(output=[message_output("A")]))]
    ) as server:
        home = write_home(tmp_path, config_for(server))
        buffered = run_client(home, "/quit\n")
    assert "request mode: buffered (completed response)" in buffered.stdout
    with owned_server(
        [sse_spec([sse({"type": "response.completed",
                        "response": response_obj(output=[message_output("B")])})])]
    ) as server:
        home = write_home(tmp_path, config_for(server))
        streamed = run_client(home, "/quit\n", args=STREAM_ARGS)
    assert "request mode: stream (live events)" in streamed.stdout


# ---------------------------------------------------------------------------
# Reasoning display: contiguous streaming, dedup, buffered rendering
# ---------------------------------------------------------------------------


def test_streamed_thinking_contiguous_and_not_repeated(tmp_path: Path) -> None:
    thinking = "Preverjam slovenski stavek."
    final = response_obj(
        output=[
            reasoning_output(
                "rs_1",
                content=[{"type": "reasoning.text", "text": thinking}],
                summary=[],
            ),
            message_output("Odgovor."),
        ]
    )
    chunks = [
        b": heartbeat\r\n\r\n",
        sse({"type": "response.reasoning_text.delta", "item_id": "rs_1",
             "output_index": 0, "content_index": 0, "delta": thinking[:10]}),
        sse({"type": "response.reasoning_text.delta", "item_id": "rs_1",
             "output_index": 0, "content_index": 0, "delta": thinking[10:]}),
        sse({"type": "response.completed", "response": final}),
        b"data: [DONE]\r\n\r\n",
    ]
    with owned_server([sse_spec(chunks)]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n", args=STREAM_ARGS)
    assert proc.returncode == 0
    assert thinking in proc.stdout
    assert proc.stdout.count(thinking) == 1
    assert proc.stdout.count("Thinking") == 1
    assert "Delivered response" in proc.stdout


def test_done_only_reasoning_printed_once(tmp_path: Path) -> None:
    text = "Celotna razmislitev."
    final = response_obj(
        output=[
            reasoning_output("rs_2", content=[{"type": "reasoning.text", "text": text}]),
            message_output("Odgovor."),
        ]
    )
    chunks = [
        sse({"type": "response.reasoning_text.done", "item_id": "rs_2",
             "output_index": 0, "content_index": 0, "text": text}),
        sse({"type": "response.completed", "response": final}),
    ]
    with owned_server([sse_spec(chunks)]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n", args=STREAM_ARGS)
    assert proc.returncode == 0
    assert proc.stdout.count(text) == 1


def test_terminal_item_only_reasoning_not_dropped(tmp_path: Path) -> None:
    text = "Samostojna razmislitev."
    final = response_obj(
        output=[
            reasoning_output("r9", content=[{"type": "reasoning.text", "text": text}]),
            message_output("Odgovor."),
        ]
    )
    with owned_server(
        [sse_spec([sse({"type": "response.completed", "response": final})])]
    ) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n", args=STREAM_ARGS)
    assert proc.returncode == 0
    assert proc.stdout.count(text) == 1
    assert "Thinking" in proc.stdout


def test_buffered_reasoning_shown_with_answer(tmp_path: Path) -> None:
    # Buffered mode: the completed response carries the reasoning item;
    # its parts are shown once, before the delivered answer.
    raw = "Izvirna razmislitev."
    summary = "Povzetek razmislega."
    value = response_obj(
        output=[
            reasoning_output(
                "r1",
                content=[{"type": "reasoning.text", "text": raw}],
                summary=[{"type": "summary_text", "text": summary}],
            ),
            message_output("Odgovor."),
        ]
    )
    with owned_server([json_spec(value)]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n")
    assert proc.returncode == 0
    assert proc.stdout.count(raw) == 1
    assert proc.stdout.count(summary) == 1
    assert "Thinking" in proc.stdout
    assert "Thinking summary" in proc.stdout
    assert "Delivered response" in proc.stdout


def test_output_item_done_event_only_reasoning(tmp_path: Path) -> None:
    raw_text = "Vidni izvirni zapis."
    summary_text = "Vidni povzetek iz item.done."
    done_item = reasoning_output(
        "r1",
        content=[{"type": "reasoning.text", "text": raw_text}],
        summary=[{"type": "summary_text", "text": summary_text}],
    )
    # The terminal snapshot repeats the same reasoning item without the
    # text; a message item done event must never be printed.
    final = response_obj(
        output=[
            reasoning_output("r1", content=[], summary=[]),
            message_output("Odgovor."),
        ]
    )
    chunks = [
        sse({"type": "response.output_item.done", "output_index": 0, "item": done_item}),
        sse({"type": "response.output_item.done", "output_index": 1,
             "item": message_output("Ne sme izpisati.")}),
        sse({"type": "response.completed", "response": final}),
    ]
    with owned_server([sse_spec(chunks)]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n", args=STREAM_ARGS)
    assert proc.returncode == 0
    assert proc.stdout.count(raw_text) == 1
    assert proc.stdout.count(summary_text) == 1
    assert "Ne sme izpisati." not in proc.stdout
    assert "Delivered response" in proc.stdout


def test_json_summary_only_is_displayed_as_summary(tmp_path: Path) -> None:
    summary = "Samo povzetek misli."
    value = response_obj(
        output=[
            reasoning_output("r1", summary=[{"type": "summary_text", "text": summary}]),
            message_output("Odgovor."),
        ]
    )
    with owned_server([json_spec(value)]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n")
    assert proc.returncode == 0
    assert summary in proc.stdout
    lines = stdout_lines(proc)
    # The heading may share the "you> " prompt line; a raw "Thinking"
    # heading would only ever appear as its own line.
    assert "Thinking summary" in proc.stdout
    assert "Thinking" not in lines
    assert any(line.endswith("Thinking summary") for line in lines)
def test_extension_unavailable_with_list_reason_does_not_crash(tmp_path: Path) -> None:
    value = response_obj(
        output=[message_output("Odgovor.")],
        extension={"version": 1, "status": "unavailable", "reason": []},
    )
    with owned_server([json_spec(value)]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n")
    assert proc.returncode == 0
    assert "Odgovor." in proc.stdout
    assert "Original response was not provided." in proc.stdout
    assert "(reason:" not in proc.stdout
    assert "Traceback" not in proc.stderr


def test_extension_unavailable_fixed_reason_shown(tmp_path: Path) -> None:
    value = response_obj(
        output=[message_output("Odgovor.")],
        extension={"version": 1, "status": "unavailable",
                   "reason": "EDIT_MAPPING_UNAVAILABLE"},
    )
    with owned_server([json_spec(value)]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n")
    assert proc.returncode == 0
    assert "Original response was not provided." in proc.stdout
    assert "(reason: EDIT_MAPPING_UNAVAILABLE)" in proc.stdout


def test_extension_bool_version_and_wrong_indexes_rejected(tmp_path: Path) -> None:
    cases = (
        {"version": True, "status": "complete", "output_index": 0,
         "content_index": 0, "original_text": "Ne sme izbrati."},
        {"version": 2, "status": "complete", "output_index": 0,
         "content_index": 0, "original_text": "Ne sme izbrati."},
        {"version": 1, "status": "complete", "output_index": 5,
         "content_index": 0, "original_text": "Ne sme izbrati."},
        {"version": 1, "status": "complete", "output_index": 0,
         "content_index": 0, "original_text": 123},
    )
    for index, extension in enumerate(cases):
        value = response_obj(output=[message_output("Odgovor.")], extension=extension)
        with owned_server([json_spec(value)]) as server:
            home = write_home(tmp_path / str(index), config_for(server))
            proc = run_client(home, "Hej.\n")
        assert proc.returncode == 0, (index, proc.stderr)
        assert "Odgovor." in proc.stdout, index
        assert "Original response was not provided." in proc.stdout, index
        assert "Ne sme izbrati." not in proc.stdout, index


def test_extension_edits_summary_and_unicode_original(tmp_path: Path) -> None:
    original = "Lep sončn dan 😀."
    delivered = "Lep sončen dan 😀."
    value = response_obj(
        output=[message_output(delivered)],
        extension={
            "version": 1,
            "status": "complete",
            "output_index": 0,
            "content_index": 0,
            "original_text": original,
            "edits": [
                {"original_start": 4, "original_end": 9,
                 "repaired_start": 4, "repaired_end": 10, "replacement": "sončen"}
            ],
        },
    )
    with owned_server([json_spec(value)]) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n")
    assert proc.returncode == 0
    assert f"Original response\n{original}" in proc.stdout
    assert f"Delivered response\n{delivered}" in proc.stdout
    assert "Applied edits: 1 edit(s), code-point ranges: 4-9 -> 4-10" in proc.stdout


# ---------------------------------------------------------------------------
# Configured-header invariants and menu/session behaviour
# ---------------------------------------------------------------------------


def test_client_owned_headers_cannot_be_overridden(tmp_path: Path) -> None:
    for index, (name, value) in enumerate(
        [
            ("Authorization", "Bearer other"),
            ("content-type", "text/plain"),
        ]
    ):
        with owned_server() as server:
            home = write_home(tmp_path / str(index), config_for(server, headers={name: value}))
            proc = run_client(home, "Hej.\n")
        assert proc.returncode == 1, (name, proc.stderr)
        assert "header" in (proc.stderr + proc.stdout).lower()
        assert "Traceback" not in proc.stderr
        assert server.requests == []


def test_configured_details_header_is_plain_user_header(tmp_path: Path) -> None:
    # Order 044-a: the retired opt-in header is no longer client-owned,
    # so a configured value is a plain validated user header that the
    # client sends as-is (the proxy strips it before the main forward).
    with owned_server(
        [json_spec(response_obj(output=[message_output("Odgovor.")]))]
    ) as server:
        home = write_home(
            tmp_path,
            config_for(server, headers={"x-llm-language-repair-details": "0"}),
        )
        proc = run_client(home, "Hej.\n")
    assert proc.returncode == 0
    assert server.requests[0].header("x-llm-language-repair-details") == "0"


def test_crlf_header_value_rejected(tmp_path: Path) -> None:
    with owned_server() as server:
        config = config_for(server, headers={"evil": "x\r\nEvil: 1"})
        home = write_home(tmp_path, config)
        proc = run_client(home, "Hej.\n")
    assert proc.returncode == 1
    assert "CR or LF" in proc.stderr
    assert "Traceback" not in proc.stderr
    assert server.requests == []


def test_valid_extra_header_is_sent(tmp_path: Path) -> None:
    with owned_server(
        [json_spec(response_obj(output=[message_output("Odgovor.")]))]
    ) as server:
        home = write_home(tmp_path, config_for(server, headers={"x-synthetic": "da"}))
        proc = run_client(home, "Hej.\n")
    assert proc.returncode == 0
    assert server.requests[0].header("x-synthetic") == "da"
    assert (
        server.requests[0].header("X-LLM-Language-Repair-Details") is None
    )


def test_unexpected_fixture_errors_are_collected_not_masked(tmp_path: Path) -> None:
    # A malformed fixture chunk makes the handler raise TypeError.  The
    # client must still fail honestly, and the collected error must remain
    # visible so a fixture bug can never masquerade as a passing test.
    server = Server(
        [
            {
                "status": 200,
                "headers": {"Content-Type": "text/event-stream"},
                "chunks": [None],
            }
        ]
    )
    server.start()
    try:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "Hej.\n", args=STREAM_ARGS)
        assert proc.returncode == 0
        assert "stream ended before completion" in proc.stdout
        assert "Delivered response" not in proc.stdout
    finally:
        server.release()
    assert server.handler_errors, "unexpected handler error was not collected"
    assert any("TypeError" in error for error in server.handler_errors)

def test_model_menu_selects_on_next_line(tmp_path: Path) -> None:
    with owned_server(
        [json_spec(response_obj(output=[message_output("Odgovor.")]))]
    ) as server:
        home = write_home(tmp_path, config_for(server), models=json.dumps(CATALOG_2))
        proc = run_client(home, "/model\n2\nHej.\n")
    assert proc.returncode == 0
    lines = stdout_lines(proc)
    assert any(line.strip().startswith("1. alpha") and "[current]" in line for line in lines)
    assert any(line.strip().startswith("2. beta") for line in lines)
    assert server.requests[0].json_body["model"] == "beta"


def test_model_menu_blank_and_zero_cancel(tmp_path: Path) -> None:
    with owned_server(
        [
            json_spec(response_obj(output=[message_output("A")])),
            json_spec(response_obj(output=[message_output("B")])),
        ]
    ) as server:
        home = write_home(tmp_path, config_for(server), models=json.dumps(CATALOG_2))
        blank = run_client(home, "/model\n\nHej.\n")
        zero = run_client(home, "/model\n0\n/quit\n")
    assert blank.returncode == 0
    assert "cancelled" in blank.stdout
    assert server.requests[0].json_body["model"] == "alpha"
    assert zero.returncode == 0
    assert "cancelled" in zero.stdout
    assert len(server.requests) == 1


def test_model_menu_invalid_selection_unchanged(tmp_path: Path) -> None:
    with owned_server(
        [json_spec(response_obj(output=[message_output("A")])),
         json_spec(response_obj(output=[message_output("B")])),
         json_spec(response_obj(output=[message_output("C")])),
        ]
    ) as server:
        home = write_home(tmp_path, config_for(server), models=json.dumps(CATALOG_2))
        invalid = run_client(home, "/model\n99\nHej.\n")
        by_name = run_client(home, "/model\nbeta\nHej.\n")
        direct = run_client(home, "/model beta\nHej.\n")
    assert invalid.returncode == 0
    assert "Invalid selection '99'" in invalid.stdout
    assert server.requests[0].json_body["model"] == "alpha"
    assert by_name.returncode == 0
    assert server.requests[1].json_body["model"] == "beta"
    assert direct.returncode == 0
    assert server.requests[2].json_body["model"] == "beta"


def test_quit_and_eof_from_menu_exit_cleanly(tmp_path: Path) -> None:
    with owned_server() as server:
        home = write_home(tmp_path, config_for(server), models=json.dumps(CATALOG_2))
        quit_run = run_client(home, "/model\n/quit\n")
        eof_run = run_client(home, "/model\n")
    assert quit_run.returncode == 0
    assert eof_run.returncode == 0
    assert server.requests == []


def test_thinking_menu_selects_on_next_line(tmp_path: Path) -> None:
    with owned_server(
        [json_spec(response_obj(output=[message_output("Odgovor.")]))]
    ) as server:
        home = write_home(tmp_path, config_for(server), models=json.dumps(CATALOG_2))
        proc = run_client(home, "/thinking\n2\nHej.\n")
    assert proc.returncode == 0
    assert "Next request will use thinking effort: medium" in proc.stdout
    assert server.requests[0].json_body["reasoning"] == {"effort": "medium"}


def test_thinking_menu_invalid_and_direct_invalid_unchanged(tmp_path: Path) -> None:
    with owned_server(
        [
            json_spec(response_obj(output=[message_output("A")])),
            json_spec(response_obj(output=[message_output("B")])),
        ]
    ) as server:
        home = write_home(tmp_path, config_for(server), models=json.dumps(CATALOG_2))
        menu_invalid = run_client(home, "/thinking\nbogus\nHej.\n")
        direct_invalid = run_client(home, "/thinking xhigh\nHej.\n")
    assert menu_invalid.returncode == 0
    assert "Invalid selection 'bogus'" in menu_invalid.stdout
    assert server.requests[0].json_body["reasoning"] == {"effort": "low"}
    assert direct_invalid.returncode == 0
    assert "Level 'xhigh' is not available for alpha" in direct_invalid.stdout
    assert "allowed: low, medium" in direct_invalid.stdout
    assert server.requests[1].json_body["reasoning"] == {"effort": "low"}


def test_model_switch_preserves_supported_effort(tmp_path: Path) -> None:
    catalog = {
        "models": [
            {"slug": "alpha", "default_reasoning_level": "medium",
             "supported_reasoning_levels": [{"effort": "low"}, {"effort": "medium"}]},
            {"slug": "beta", "default_reasoning_level": "low",
             "supported_reasoning_levels": [{"effort": "low"}, {"effort": "medium"}]},
        ]
    }
    with owned_server(
        [json_spec(response_obj(output=[message_output("Odgovor.")]))]
    ) as server:
        home = write_home(tmp_path, config_for(server, effort="medium"),
                          models=json.dumps(catalog))
        proc = run_client(home, "/model\n2\nHej.\n")
    assert proc.returncode == 0
    assert "Effort reset" not in proc.stdout
    assert server.requests[0].json_body["model"] == "beta"
    assert server.requests[0].json_body["reasoning"] == {"effort": "medium"}


def test_model_switch_resets_unsupported_effort(tmp_path: Path) -> None:
    catalog = {
        "models": [
            {"slug": "alpha", "default_reasoning_level": "medium",
             "supported_reasoning_levels": [{"effort": "low"}, {"effort": "medium"}]},
            {"slug": "beta", "default_reasoning_level": "low",
             "supported_reasoning_levels": [{"effort": "low"}, {"effort": "high"}]},
        ]
    }
    with owned_server(
        [json_spec(response_obj(output=[message_output("Odgovor.")]))]
    ) as server:
        home = write_home(tmp_path, config_for(server, effort="medium"),
                          models=json.dumps(catalog))
        proc = run_client(home, "/model\n2\nHej.\n")
    assert proc.returncode == 0
    assert "Effort reset to 'low'" in proc.stdout
    assert server.requests[0].json_body["reasoning"] == {"effort": "low"}


def test_slash_only_session_makes_zero_requests(tmp_path: Path) -> None:
    with owned_server() as server:
        home = write_home(tmp_path, config_for(server), models=json.dumps(CATALOG_2))
        proc = run_client(home, "/help\n/model\n2\n/thinking\n1\n/quit\n")
    assert proc.returncode == 0
    assert "usage" not in proc.stdout and "Commands (one per line)" in proc.stdout
    assert server.requests == []


def test_unknown_slash_shows_help_and_blank_lines_ignored(tmp_path: Path) -> None:
    with owned_server(
        [json_spec(response_obj(output=[message_output("Odgovor.")]))]
    ) as server:
        home = write_home(tmp_path, config_for(server))
        proc = run_client(home, "/what\n\n\nHej.\n")
    assert proc.returncode == 0
    assert "Commands (one per line)" in proc.stdout
    assert len(server.requests) == 1


# ---------------------------------------------------------------------------
# Interactive behaviour: held-final barrier, Ctrl+C, unsafe control chars
# ---------------------------------------------------------------------------


class Pump:
    """Interactive child with a background stdout reader."""

    def __init__(self, home: Path, args: tuple[str, ...] = ()) -> None:
        self.proc = subprocess.Popen(
            [sys.executable, "-B", str(CLIENT), "--codex-home", str(home), *args],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=str(REPO_ROOT),
            env=env_for(home),
        )
        self.buf = bytearray()
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()

    def _read(self) -> None:
        assert self.proc.stdout is not None
        fd = self.proc.stdout.fileno()
        while True:
            # os.read returns as soon as data is available; buffered
            # read(n) on a pipe would block until n bytes or EOF.
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            self.buf.extend(chunk)

    def wait_for(self, needle: bytes, timeout: float) -> bool:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if needle in self.buf:
                return True
            time.sleep(0.02)
        return False

    def write(self, data: str) -> None:
        assert self.proc.stdin is not None
        self.proc.stdin.write(data.encode("utf-8"))
        self.proc.stdin.flush()

    def finish(self, timeout: float = 10) -> tuple[int, bytes, bytes]:
        try:
            returncode = self.proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            returncode = self.proc.wait()
        self.reader.join(5)
        stderr_stream = self.proc.stderr
        stderr = stderr_stream.read() if stderr_stream is not None else b""
        return returncode, bytes(self.buf), stderr



def test_held_final_barrier_thinking_flushed_then_original(tmp_path: Path) -> None:
    thinking = "Preverjam slovenski stavek."
    original = "Lep sončn dan 😀."
    delivered = "Lep sončen dan 😀."
    final = response_obj(
        output=[
            reasoning_output(
                "rs_1",
                content=[{"type": "reasoning.text", "text": thinking}],
                summary=[],
            ),
            message_output(delivered),
        ],
        extension={
            "version": 1,
            "status": "complete",
            "output_index": 1,
            "content_index": 0,
            "original_text": original,
            "edits": [
                {"original_start": 4, "original_end": 9,
                 "repaired_start": 4, "repaired_end": 10, "replacement": "sončen"}
            ],
        },
    )
    release = threading.Event()

    chunks: list[object] = [
        sse({"type": "response.reasoning_text.delta", "item_id": "rs_1",
             "output_index": 0, "content_index": 0, "delta": thinking[:10]}),
        sse({"type": "response.reasoning_text.delta", "item_id": "rs_1",
             "output_index": 0, "content_index": 0, "delta": thinking[10:]}),
        ("wait", release),
        sse({"type": "response.completed", "response": final}),
        b"data: [DONE]\r\n\r\n",
    ]
    with owned_server([sse_spec(chunks)]) as server:
        home = write_home(tmp_path, config_for(server), models=json.dumps(CATALOG_2))
        pump = Pump(home, args=STREAM_ARGS)
        try:
            pump.write("/model\n2\n/thinking\n1\nPopravi opis vremena.\n")
            assert pump.wait_for(thinking.encode("utf-8"), 8), bytes(pump.buf)
            assert delivered.encode("utf-8") not in pump.buf
            release.set()
            pump.write("/quit\n")
            returncode, out, err = pump.finish()
        finally:
            release.set()
            if pump.proc.poll() is None:
                pump.proc.terminate()
                with contextlib.suppress(subprocess.TimeoutExpired):
                    pump.proc.wait(3)
    assert returncode == 0, err
    assert out.count(thinking.encode("utf-8")) == 1
    assert delivered.encode("utf-8") in out
    assert original.encode("utf-8") in out
    assert b"\x1b" not in out
    assert len(server.requests) == 1
    body = server.requests[0].json_body
    assert body["model"] == "beta"
    assert body["reasoning"] == {"effort": "low"}


def test_sigint_during_request_returns_prompt_and_quits(tmp_path: Path) -> None:
    hold = threading.Event()
    with owned_server([sse_spec([("wait", hold)])]) as server:
        home = write_home(tmp_path, config_for(server))
        pump = Pump(home, args=STREAM_ARGS)
        try:
            pump.write("Hej.\n")
            assert pump.wait_for(b"you> ", 5)
            deadline = time.monotonic() + 5
            while not server.requests and time.monotonic() < deadline:
                time.sleep(0.02)
            assert server.requests, "client never reached the owned upstream"
            time.sleep(0.2)
            os.kill(pump.proc.pid, signal.SIGINT)
            assert pump.wait_for(b"Request interrupted; nothing was committed.", 5), \
                bytes(pump.buf)
            pump.write("/quit\n")
            returncode, out, err = pump.finish()
        finally:
            hold.set()
            if pump.proc.poll() is None:
                pump.proc.terminate()
                with contextlib.suppress(subprocess.TimeoutExpired):
                    pump.proc.wait(3)
    assert returncode == 0, err
    assert b"Delivered response" not in out
    assert len(server.requests) == 1


def test_control_chars_in_slug_rendered_visibly(tmp_path: Path) -> None:
    slug = "evil\u001b[2Jx"
    catalog = {"models": [{"slug": slug, "default_reasoning_level": "low"}]}
    with owned_server(
        [json_spec(response_obj(output=[message_output("Odgovor.")]))]
    ) as server:
        # TOML basic strings need the escape for the raw ESC control char.
        config = (
            'model = "evil\\u001b[2Jx"\n'
            'model_provider = "prov"\n'
            'model_reasoning_effort = "low"\n'
            '\n'
            '[model_providers.prov]\n'
            'name = "Synthetic"\n'
            f'base_url = "{server.base_url()}"\n'
            'wire_api = "responses"\n'
            'requires_openai_auth = false\n'
            f'env_key = "{KEY_ENV}"\n'
        )
        home = write_home(tmp_path, config, models=json.dumps(catalog, ensure_ascii=True))
        proc = run_client(home, "/model\n0\nHej.\n")
    assert proc.returncode == 0
    assert "evil\\u001b[2Jx" in proc.stdout
    assert "\u001b" not in proc.stdout
    assert server.requests[0].json_body["model"] == slug


# ---------------------------------------------------------------------------
# Order 044-a R6: permanent actual CLI + official SDK + real transparent
# proxy E2E.  The fake endpoints live ONLY behind the real proxy (scripted
# main upstream and owned fake reviewer endpoint); nothing fabricates the
# extension - the proxy attaches llm_language_repair automatically.
# ---------------------------------------------------------------------------


def _load_concept_details_harness() -> Any:
    import importlib.util

    path = REPO_ROOT / "concept-verification" / "tests" / "test_repair_details_integration.py"
    spec = importlib.util.spec_from_file_location(
        "oap044_concept_details_integration", path
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _client_json_body(answer: str) -> bytes:
    # The SDK-compatible completed plain-answer envelope the scripted
    # main upstream serves behind the real proxy (the proxy, never the
    # fake, supplies the repair extension).
    return json.dumps(
        response_obj(output=[message_output(answer)]), ensure_ascii=False
    ).encode("utf-8")


def _main_request_has_details_header(headers: dict[str, str]) -> bool:
    return any(key.lower() == "x-llm-language-repair-details" for key in headers)


def test_repair_details_automatic_end_to_end_behind_real_proxy(
    tmp_path: Path,
) -> None:
    """Order 044-a R6: real client (official SDK, buffered mode) -> real
    transparent ConceptProxy (real RepairEngine, pinned Pandoc, real
    tiny corpus, real reviewer child) -> scripted main upstream.  The
    extension is AUTOMATIC on both outcomes - zero-edit exact original
    and accepted edit with code-point ranges - and the retired
    control header is absent from every main forward."""
    concept = _load_concept_details_harness()
    records: list[dict[str, object]] = []
    observed = threading.Event()
    harness = concept._SseDetailsHarness(
        records, observed, review_usage=[dict(concept._U1)]
    )
    try:
        config = config_for(
        None, base_url=f"http://127.0.0.1:{harness.proxy_port}/v1"
    )
        models = json.dumps(CATALOG_2, ensure_ascii=True)
        home = write_home(tmp_path / "home1", config, models=models)
        # Turn 1: zero-edit.  The scripted answer carries no suspicion:
        # zero review, exact original == delivered, "no edits".
        clean = concept._CLEAN
        harness.upstream(
            before=_client_json_body(clean),
            after=b"",
            content_type="application/json",
        )
        proc = run_client(home, "Ponovi besedo.\n", timeout=120)
        assert proc.returncode == 0, proc.stderr
        out = proc.stdout
        assert "request mode: buffered (completed response)" in out
        assert f"Delivered response\n{clean}" in out
        assert f"Original response\n{clean}" in out
        assert "Applied edits: no edits" in out
        assert "Original response was not provided." not in out
        # Exactly one main forward, no retired control header on it.
        mains = harness.main_requests()
        assert len(mains) == 1
        assert mains[0]["path"] == "/v1/responses"
        assert not _main_request_has_details_header(mains[0]["headers"])
        forward = json.loads(mains[0]["body"].decode("utf-8"))
        assert forward["reasoning"] == {"effort": "low"}
        assert forward["store"] is False and forward["stream"] is False
        # Zero review with honest unknown usage for the clean turn.
        assert harness.review_calls() == 0
        assert records == [{"review_calls": 0, "reviewer_usage": "unknown"}]
        # Turn 2: accepted edit.  One target occurrence is reviewed by
        # the real reviewer child against the owned fake endpoint; the
        # proxy delivers the repaired answer with the exact automatic
        # edit mapping, which the client renders as ranges.
        edited_source = "To je presenetliv zapisano."
        edited_delivered = "To je presenetljiv zapisano."
        assert edited_source.count("presenetliv") == 1
        harness.upstream(
            before=_client_json_body(edited_source),
            after=b"",
            content_type="application/json",
        )
        home2 = write_home(tmp_path / "home2", config, models=models)
        proc = run_client(home2, "Ispravi besedo.\n", timeout=120)
        assert proc.returncode == 0, proc.stderr
        out = proc.stdout
        assert f"Delivered response\n{edited_delivered}" in out
        assert f"Original response\n{edited_source}" in out
        assert "Applied edits: 1 edit(s), code-point ranges: 6-17 -> 6-18" in out
        assert "Original response was not provided." not in out
        # Exactly one more main forward (still no control header) and
        # exactly one review call with the known usage.
        mains = harness.main_requests()
        assert len(mains) == 2
        assert mains[1]["path"] == "/v1/responses"
        assert not _main_request_has_details_header(mains[1]["headers"])
        assert harness.review_calls() == 1
        assert records == [
            {"review_calls": 0, "reviewer_usage": "unknown"},
            {"review_calls": 1, "reviewer_usage": dict(concept._U1)},
        ]
        assert observed.wait(15.0), "no usage observation"
    finally:
        harness.close()

"""Fake OpenAI-compatible streaming chat server for unit tests.

Serves `POST /v1/chat/completions` with `stream: true` as Server-Sent Events over a real
localhost socket, so client-side timing code sees real streaming behaviour.
"""

from __future__ import annotations

import json
import re
import threading
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest


@dataclass
class FakeServerConfig:
    """What the fake server streams back.

    If `content` is set it is split into tokens on whitespace boundaries (each token keeps its
    trailing whitespace, so joining them gives `content` back) and `n_tokens` is ignored.
    Otherwise `n_tokens` tokens `"tok0 "`, `"tok1 "`, ... are generated.
    """

    content: str | None = None
    n_tokens: int = 8
    token_delay_s: float = 0.0
    model: str = "fake-model"

    def tokens(self) -> list[str]:
        """Return the token strings to stream, one per content chunk."""
        if self.content is not None:
            return re.findall(r"\S+\s*|\s+", self.content)
        return [f"tok{i} " for i in range(self.n_tokens)]


@dataclass
class FakeOpenAIServer:
    """Handle returned by the `fake_openai_server` fixture."""

    base_url: str
    config: FakeServerConfig = field(default_factory=FakeServerConfig)
    requests: list[dict[str, Any]] = field(default_factory=list)


def _chunk(model: str, delta: dict[str, Any], finish_reason: str | None = None) -> dict[str, Any]:
    return {
        "id": "chatcmpl-fake",
        "object": "chat.completion.chunk",
        "created": int(time.time()),
        "model": model,
        "choices": [{"index": 0, "delta": delta, "finish_reason": finish_reason}],
    }


def _make_handler(server: FakeOpenAIServer) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            pass  # keep test output quiet

        def _send_json(self, status: int, body: dict[str, Any]) -> None:
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _send_event(self, payload: str) -> None:
            data = f"data: {payload}\n\n".encode()
            # chunked transfer encoding: one HTTP chunk per SSE event
            self.wfile.write(f"{len(data):X}\r\n".encode() + data + b"\r\n")
            self.wfile.flush()

        def do_POST(self) -> None:  # noqa: N802
            if self.path != "/v1/chat/completions":
                self._send_json(404, {"error": {"message": "not found"}})
                return
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length) or b"{}")
            server.requests.append(body)
            if body.get("stream") is not True:
                self._send_json(
                    400, {"error": {"message": "fake server supports stream=true only"}}
                )
                return

            cfg = server.config
            tokens = cfg.tokens()
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()

            self._send_event(json.dumps(_chunk(cfg.model, {"role": "assistant"})))
            for token in tokens:
                if cfg.token_delay_s > 0:
                    time.sleep(cfg.token_delay_s)
                self._send_event(json.dumps(_chunk(cfg.model, {"content": token})))
            self._send_event(json.dumps(_chunk(cfg.model, {}, finish_reason="stop")))
            if (body.get("stream_options") or {}).get("include_usage"):
                usage_chunk = _chunk(cfg.model, {})
                usage_chunk["choices"] = []
                usage_chunk["usage"] = {
                    "prompt_tokens": 0,
                    "completion_tokens": len(tokens),
                    "total_tokens": len(tokens),
                }
                self._send_event(json.dumps(usage_chunk))
            self._send_event("[DONE]")
            self.wfile.write(b"0\r\n\r\n")
            self.wfile.flush()

    return Handler


@pytest.fixture
def fake_openai_server() -> Iterator[FakeOpenAIServer]:
    """Start a fake OpenAI-compatible server on a free localhost port.

    Change `server.config` inside the test to control the streamed response.
    """
    handle = FakeOpenAIServer(base_url="")
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(handle))
    httpd.daemon_threads = True
    host, port = httpd.server_address[:2]
    handle.base_url = f"http://{host}:{port}/v1"
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield handle
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)

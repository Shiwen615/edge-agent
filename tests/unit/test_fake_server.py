"""Tests for the fake OpenAI-compatible streaming server."""

import json
import time
from typing import Any

import httpx

from tests.fakes.openai_server import FakeOpenAIServer, FakeServerConfig


def _stream(server: FakeOpenAIServer, **extra: Any) -> list[str]:
    """POST a streaming chat request and return the SSE `data:` payloads in order."""
    body = {"model": "x", "messages": [{"role": "user", "content": "hi"}], "stream": True, **extra}
    payloads: list[str] = []
    with (
        httpx.Client(base_url=server.base_url, timeout=10, trust_env=False) as client,
        client.stream("POST", "/chat/completions", json=body) as resp,
    ):
        assert resp.status_code == 200
        assert resp.headers["content-type"].startswith("text/event-stream")
        for line in resp.iter_lines():
            if line.startswith("data: "):
                payloads.append(line.removeprefix("data: "))
    return payloads


def _content_deltas(payloads: list[str]) -> list[str]:
    out = []
    for p in payloads:
        if p == "[DONE]":
            continue
        for choice in json.loads(p)["choices"]:
            if "content" in choice["delta"]:
                out.append(choice["delta"]["content"])
    return out


def test_streams_configured_number_of_chunks(fake_openai_server: FakeOpenAIServer) -> None:
    fake_openai_server.config = FakeServerConfig(n_tokens=5)

    payloads = _stream(fake_openai_server)

    assert len(_content_deltas(payloads)) == 5
    assert payloads[-1] == "[DONE]"
    assert json.loads(payloads[-2])["choices"][0]["finish_reason"] == "stop"


def test_content_round_trips(fake_openai_server: FakeOpenAIServer) -> None:
    text = "The quick brown fox jumps."
    fake_openai_server.config = FakeServerConfig(content=text)

    deltas = _content_deltas(_stream(fake_openai_server))

    assert deltas == ["The ", "quick ", "brown ", "fox ", "jumps."]
    assert "".join(deltas) == text


def test_token_delay_is_applied(fake_openai_server: FakeOpenAIServer) -> None:
    fake_openai_server.config = FakeServerConfig(n_tokens=4, token_delay_s=0.05)

    start = time.perf_counter()
    _stream(fake_openai_server)
    elapsed = time.perf_counter() - start

    assert elapsed >= 0.2  # lower bound only, so CI jitter cannot fail it


def test_usage_chunk_when_requested(fake_openai_server: FakeOpenAIServer) -> None:
    fake_openai_server.config = FakeServerConfig(n_tokens=3)

    payloads = _stream(fake_openai_server, stream_options={"include_usage": True})

    usage = json.loads(payloads[-2])
    assert usage["choices"] == []
    assert usage["usage"]["completion_tokens"] == 3


def test_records_requests_and_rejects_non_stream(fake_openai_server: FakeOpenAIServer) -> None:
    _stream(fake_openai_server, temperature=0.0)
    with httpx.Client(base_url=fake_openai_server.base_url, trust_env=False) as client:
        resp = client.post(
            "/chat/completions", json={"model": "x", "messages": [], "stream": False}
        )

    assert resp.status_code == 400
    assert len(fake_openai_server.requests) == 2
    assert fake_openai_server.requests[0]["temperature"] == 0.0

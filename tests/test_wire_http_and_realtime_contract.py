from __future__ import annotations

import asyncio
import json
import logging
import socket
import threading
import time
from email.utils import formatdate
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import httpx
import pytest
from websockets.sync.server import serve as ws_serve

from melara import Melara
from melara.errors import (
    BadRequestResponseError,
    ForbiddenResponseError,
    MelaraDefaultError,
    MelaraError,
    NotFoundResponseError,
    PaymentRequiredResponseError,
    ServiceUnavailableResponseError,
    TooManyRequestsResponseError,
    UnauthorizedResponseError,
)
from melara.realtime import RealtimeError
from melara.utils import BackoffStrategy, RetryConfig


class _WireState:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.requests: list[dict[str, Any]] = []
        self.counts: dict[str, int] = {}

    def record(self, method: str, path: str, headers: dict[str, str], body: bytes) -> int:
        with self.lock:
            self.requests.append(
                {
                    "method": method,
                    "path": path,
                    "headers": {k.lower(): v for k, v in headers.items()},
                    "body": body,
                }
            )
            self.counts[path] = self.counts.get(path, 0) + 1
            return self.counts[path]


def _make_handler(state: _WireState):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _read_body(self) -> bytes:
            raw_len = self.headers.get("Content-Length")
            if raw_len:
                return self.rfile.read(int(raw_len))
            return b""

        def _send_json(
            self,
            status: int,
            payload: Any,
            extra_headers: dict[str, str] | None = None,
        ) -> None:
            encoded = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            if extra_headers:
                for k, v in extra_headers.items():
                    self.send_header(k, v)
            self.end_headers()
            self.wfile.write(encoded)

        def _send_one_byte_sse(self, raw_payload: bytes) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            for idx in range(len(raw_payload)):
                b = raw_payload[idx : idx + 1]
                self.wfile.write(b"1\r\n" + b + b"\r\n")
                self.wfile.flush()
            self.wfile.write(b"0\r\n\r\n")
            self.wfile.flush()

        def do_GET(self) -> None:
            state.record("GET", self.path, dict(self.headers.items()), b"")
            if self.path == "/v1/models":
                self._send_json(
                    200,
                    {
                        "object": "list",
                        "data": [
                            {
                                "id": "melara/test-model",
                                "object": "model",
                                "owned_by": "melara",
                                "canonical_slug": "melara/test-model",
                                "name": "Test Model",
                                "created": 1700000000,
                                "pricing": {"prompt": "0.001", "completion": "0.002"},
                                "context_length": 8192,
                                "architecture": {
                                    "modality": "text->text",
                                    "input_modalities": ["text"],
                                    "output_modalities": ["text"],
                                },
                                "top_provider": {"is_moderated": False},
                                "per_request_limits": None,
                            }
                        ],
                    },
                    {"Set-Cookie": "melara_sid=test-resp-cookie-7788"},
                )
                return
            self._send_json(404, {"error": {"code": "not_found", "message": "missing"}})

        def do_POST(self) -> None:
            body = self._read_body()
            count = state.record("POST", self.path, dict(self.headers.items()), body)
            if self.path == "/v1/chat/completions":
                data = json.loads(body.decode("utf-8"))
                model = data.get("model", "")
                if model == "sse-1byte-crlf-bom":
                    chunk1 = json.dumps(
                        {
                            "id": "chatcmpl-1",
                            "object": "chat.completion.chunk",
                            "created": 1700000000,
                            "model": model,
                            "choices": [{"index": 0, "delta": {"content": "Привет "}, "finish_reason": None}],
                        },
                        ensure_ascii=False,
                    )
                    chunk2 = json.dumps(
                        {
                            "id": "chatcmpl-1",
                            "object": "chat.completion.chunk",
                            "created": 1700000000,
                            "model": model,
                            "choices": [{"index": 0, "delta": {"content": "мир"}, "finish_reason": "stop"}],
                        },
                        ensure_ascii=False,
                    )
                    raw = (
                        b"\xef\xbb\xbf"
                        + f"data: {chunk1}\r\n\r\n".encode("utf-8")
                        + f"data: {chunk2}\r\n\r\n".encode("utf-8")
                        + b"data: [DONE]\r\n\r\n"
                    )
                    self._send_one_byte_sse(raw)
                    return
                if model == "sse-inline-429-rate-limit":
                    err_frame = json.dumps(
                        {"error": {"code": "rate_limit_exceeded", "message": "slow down"}}
                    )
                    self._send_one_byte_sse(f"data: {err_frame}\r\n\r\n".encode("utf-8"))
                    return
                if model == "sse-inline-detail-403":
                    err_frame = json.dumps(
                        {"detail": {"error": {"code": "route_not_allowed", "message": "denied"}}}
                    )
                    self._send_one_byte_sse(f"data: {err_frame}\r\n\r\n".encode("utf-8"))
                    return
                if model == "sse-eof-unterminated":
                    chunk = json.dumps(
                        {
                            "id": "chatcmpl-eof",
                            "object": "chat.completion.chunk",
                            "created": 1700000000,
                            "model": model,
                            "choices": [{"index": 0, "delta": {"content": "tail"}, "finish_reason": "stop"}],
                        }
                    )
                    self._send_one_byte_sse(f"data: {chunk}".encode("utf-8"))
                    return
                if model == "sse-inline-400":
                    err_frame = json.dumps({"error": {"code": "invalid_request", "message": "bad"}})
                    self._send_one_byte_sse(f"data: {err_frame}\r\n\r\n".encode("utf-8"))
                    return
                if model == "sse-inline-401":
                    err_frame = json.dumps({"error": {"code": "unauthorized", "message": "denied"}})
                    self._send_one_byte_sse(f"data: {err_frame}\r\n\r\n".encode("utf-8"))
                    return
                if model == "sse-inline-503":
                    err_frame = json.dumps({"error": {"code": "service_unavailable", "message": "down"}})
                    self._send_one_byte_sse(f"data: {err_frame}\r\n\r\n".encode("utf-8"))
                    return
                if model == "sse-inline-402":
                    err_frame = json.dumps(
                        {"error": {"code": "no_credits", "message": "empty balance"}}
                    )
                    self._send_one_byte_sse(f"data: {err_frame}\r\n\r\n".encode("utf-8"))
                    return
                if model in ("retry-after-inf", "retry-after-nan", "retry-after-neg"):
                    header_val = (
                        "inf"
                        if model == "retry-after-inf"
                        else "NaN"
                        if model == "retry-after-nan"
                        else "-5"
                    )
                    if count == 1:
                        self._send_json(
                            429,
                            {"error": {"code": 429, "message": "busy"}},
                            {"Retry-After": header_val},
                        )
                        return
                    self._send_json(
                        200,
                        {
                            "id": "chatcmpl-retry-inf",
                            "object": "chat.completion",
                            "created": 1700000000,
                            "model": model,
                            "system_fingerprint": None,
                            "choices": [
                                {
                                    "index": 0,
                                    "message": {"role": "assistant", "content": "recovered"},
                                    "finish_reason": "stop",
                                }
                            ],
                        },
                    )
                    return
                if model == "retry-after-date-and-ms":
                    if count == 1:
                        self._send_json(
                            503,
                            {"error": {"code": 503, "message": "transient"}},
                            {"Retry-After-Ms": "25"},
                        )
                        return
                    if count == 2:
                        self._send_json(
                            429,
                            {"error": {"code": 429, "message": "transient"}},
                            {"Retry-After": formatdate(time.time(), usegmt=True)},
                        )
                        return
                    self._send_json(
                        200,
                        {
                            "id": "chatcmpl-retry-ok",
                            "object": "chat.completion",
                            "created": 1700000000,
                            "model": model,
                            "system_fingerprint": None,
                            "choices": [
                                {
                                    "index": 0,
                                    "message": {"role": "assistant", "content": "ok-after-retries"},
                                    "finish_reason": "stop",
                                }
                            ],
                        },
                    )
                    return
                if model == "final-invalid-response":
                    self._send_json(
                        502,
                        {"error": {"code": "invalid_response", "message": "bad upstream"}},
                    )
                    return
                if model == "slow-timeout":
                    time.sleep(0.5)
                    self._send_json(200, {"id": "late"})
                    return
                if model.startswith("err-"):
                    status = int(model.split("-", 1)[1])
                    self._send_json(
                        status,
                        {"error": {"code": status, "message": f"status {status}"}},
                    )
                    return
                if model == "large-echo":
                    content = data["messages"][0]["content"]
                    self._send_json(
                        200,
                        {
                            "id": "chatcmpl-large",
                            "object": "chat.completion",
                            "created": 1700000000,
                            "model": model,
                            "system_fingerprint": None,
                            "choices": [
                                {
                                    "index": 0,
                                    "message": {"role": "assistant", "content": f"len={len(content)}"},
                                    "finish_reason": "stop",
                                }
                            ],
                        },
                    )
                    return
            if self.path == "/v1/search":
                data = json.loads(body.decode("utf-8"))
                self._send_json(
                    200,
                    {
                        "id": "srch_wire_1",
                        "object": "search",
                        "results": [
                            {
                                "title": f"Результат {data['query']}",
                                "url": "https://пример.рф/doc",
                                "snippet": "Кириллица и punycode",
                            }
                        ],
                        "usage": {"queries": 1, "content_pages": 0, "cost": 0.01},
                    },
                )
                return
            if self.path == "/v1/realtime/client_secrets":
                self._send_json(200, {"value": "ek_wire_secret_1", "expires_at": 1800000000})
                return
            self._send_json(404, {"error": {"code": "not_found", "message": "unknown"}})

    return Handler


@pytest.fixture()
def wire_servers():
    primary_state = _WireState()
    primary = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(primary_state))
    primary_port = primary.server_address[1]
    primary_thread = threading.Thread(target=primary.serve_forever, daemon=True)
    primary_thread.start()
    try:
        yield (
            f"http://127.0.0.1:{primary_port}/v1",
            primary_state,
        )
    finally:
        primary.shutdown()
        primary.server_close()


def test_python_wire_sse_one_byte_crlf_bom_inline_errors_and_retries(wire_servers) -> None:
    base_url, state = wire_servers
    debug_records: list[str] = []

    class CaptureHandler(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            debug_records.append(self.format(record))

    logger = logging.getLogger("melara.wire.test")
    logger.setLevel(logging.DEBUG)
    handler = CaptureHandler()
    logger.addHandler(handler)
    auth_token = "test-bearer-998877"
    fast_retry = RetryConfig("backoff", BackoffStrategy(10, 50, 2, 2000), True)

    try:
        with Melara(
            api_key=auth_token,
            server_url=base_url,
            debug_logger=logger,
            retry_config=fast_retry,
        ) as client:
            stream = client.chat.send(
                model="sse-1byte-crlf-bom",
                messages=[{"role": "user", "content": "hi"}],
                stream=True,
            )
            pieces: list[str] = []
            with stream as events:
                for ev in events:
                    if ev.choices and ev.choices[0].delta.content:
                        pieces.append(ev.choices[0].delta.content)
            assert "".join(pieces) == "Привет мир"

            with pytest.raises(TooManyRequestsResponseError):
                with client.chat.send(
                    model="sse-inline-429-rate-limit",
                    messages=[{"role": "user", "content": "hi"}],
                    stream=True,
                ) as events:
                    list(events)

            with pytest.raises(ForbiddenResponseError):
                with client.chat.send(
                    model="sse-inline-detail-403",
                    messages=[{"role": "user", "content": "hi"}],
                    stream=True,
                ) as events:
                    list(events)

            with client.chat.send(
                model="sse-eof-unterminated",
                messages=[{"role": "user", "content": "hi"}],
                stream=True,
            ) as events:
                eof_pieces = [
                    ev.choices[0].delta.content
                    for ev in events
                    if ev.choices and ev.choices[0].delta.content
                ]
            assert "".join(eof_pieces) == "tail"

            for err_model, err_cls in [
                ("sse-inline-400", BadRequestResponseError),
                ("sse-inline-401", UnauthorizedResponseError),
                ("sse-inline-402", PaymentRequiredResponseError),
                ("sse-inline-503", ServiceUnavailableResponseError),
            ]:
                with pytest.raises(err_cls):
                    with client.chat.send(
                        model=err_model,
                        messages=[{"role": "user", "content": "hi"}],
                        stream=True,
                    ) as events:
                        list(events)

            for bad_retry_model in ("retry-after-inf", "retry-after-nan", "retry-after-neg"):
                state.counts.clear()
                res_bad = client.chat.send(
                    model=bad_retry_model,
                    messages=[{"role": "user", "content": "hi"}],
                )
                assert res_bad.choices[0].message.content == "recovered"
                assert state.counts["/v1/chat/completions"] == 2

            state.counts.clear()
            res_retry = client.chat.send(
                model="retry-after-date-and-ms",
                messages=[{"role": "user", "content": "hi"}],
            )
            assert res_retry.choices[0].message.content == "ok-after-retries"
            assert state.counts["/v1/chat/completions"] == 3

            state.counts.clear()
            with pytest.raises(MelaraError):
                client.chat.send(
                    model="final-invalid-response",
                    messages=[{"role": "user", "content": "hi"}],
                )
            assert state.counts["/v1/chat/completions"] == 1

            for status, exc_type in [
                (400, BadRequestResponseError),
                (401, UnauthorizedResponseError),
                (402, PaymentRequiredResponseError),
                (403, ForbiddenResponseError),
                (404, NotFoundResponseError),
                (429, TooManyRequestsResponseError),
                (503, ServiceUnavailableResponseError),
            ]:
                with pytest.raises(exc_type):
                    client.chat.send(
                        model=f"err-{status}",
                        messages=[{"role": "user", "content": "hi"}],
                        retries=RetryConfig("none", BackoffStrategy(1, 1, 1, 1), False),
                    )

            large_text = "A" * (1_500_000)
            large_res = client.chat.send(
                model="large-echo",
                messages=[{"role": "user", "content": large_text}],
            )
            assert large_res.choices[0].message.content == f"len={len(large_text)}"

            search_res = client.search.create(
                query="поиск документа",
                include_domains=["пример.рф"],
            )
            assert search_res["results"][0]["url"] == "https://пример.рф/doc"
            assert search_res["usage"]["cost"] == pytest.approx(0.01)

            with pytest.raises(httpx.ReadTimeout):
                client.chat.send(
                    model="slow-timeout",
                    messages=[{"role": "user", "content": "slow"}],
                    timeout_ms=100,
                    retries=RetryConfig("none", BackoffStrategy(1, 1, 1, 1), False),
                )

            models = client.models.list(
                http_headers={"Cookie": "session=test-cookie-1234", "X-Api-Key": "test-xkey-5678"}
            )
            assert models.result.data[0].id == "melara/test-model"

        joined_logs = "\n".join(debug_records)
        assert auth_token not in joined_logs
        assert "test-cookie-1234" not in joined_logs
        assert "test-xkey-5678" not in joined_logs
        assert "test-resp-cookie-7788" not in joined_logs
        assert "[secure]" in joined_logs
    finally:
        logger.removeHandler(handler)


@pytest.mark.asyncio
async def test_python_async_wire_one_byte_sse_and_cancellation(wire_servers) -> None:
    base_url, _ = wire_servers
    async_logs: list[str] = []

    class AsyncCapture(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            async_logs.append(self.format(record))

    logger = logging.getLogger("melara.wire.async")
    logger.setLevel(logging.DEBUG)
    handler = AsyncCapture()
    logger.addHandler(handler)
    try:
        async with Melara(
            api_key="test-async-key",
            server_url=base_url,
            debug_logger=logger,
        ) as client:
            stream = await client.chat.send_async(
                model="sse-1byte-crlf-bom",
                messages=[{"role": "user", "content": "hi"}],
                stream=True,
            )
            pieces: list[str] = []
            async with stream as events:
                async for ev in events:
                    if ev.choices and ev.choices[0].delta.content:
                        pieces.append(ev.choices[0].delta.content)
            assert "".join(pieces) == "Привет мир"

            await client.models.list_async(
                http_headers={"Cookie": "async-cookie-9911", "X-Api-Key": "async-xkey-9922"}
            )
            joined_async = "\n".join(async_logs)
            assert "test-async-key" not in joined_async
            assert "async-cookie-9911" not in joined_async
            assert "async-xkey-9922" not in joined_async
            assert "test-resp-cookie-7788" not in joined_async

            task = asyncio.create_task(
                client.chat.send_async(
                    model="slow-timeout",
                    messages=[{"role": "user", "content": "cancel"}],
                    retries=RetryConfig("none", BackoffStrategy(1, 1, 1, 1), False),
                )
            )
            await asyncio.sleep(0.05)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
    finally:
        logger.removeHandler(handler)


def test_python_wire_realtime_utf8_large_frame_abrupt_drop_and_timeout(wire_servers) -> None:
    base_url, _ = wire_servers

    def ws_handler(ws) -> None:
        raw = ws.recv()
        parsed = json.loads(raw)
        if parsed.get("type") == "drop_abrupt":
            ws.socket.close()
            return
        ws.send(json.dumps({"type": "echo", "text": parsed.get("text", "")}, ensure_ascii=False))

    with ws_serve(ws_handler, "127.0.0.1", 0, subprotocols=["realtime"]) as server:
        ws_port = server.socket.getsockname()[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with Melara(api_key="test-rt-key", server_url=base_url) as secret_client:
                secret = secret_client.realtime.client_secrets.create(model="melara/live")
                assert secret["value"] == "ek_wire_secret_1"

            ws_base = f"http://127.0.0.1:{ws_port}/v1"
            with Melara(api_key=secret["value"], server_url=ws_base) as rt_client:
                with rt_client.realtime.connect(model="melara/live") as session:
                    large_cyrillic = "Привет-" * 4000
                    session.send({"type": "msg", "text": large_cyrillic})
                    reply = next(iter(session))
                    assert reply["text"] == large_cyrillic

                with rt_client.realtime.connect(model="melara/live") as session:
                    session.send({"type": "drop_abrupt"})
                    with pytest.raises(RealtimeError):
                        next(iter(session))
        finally:
            server.shutdown()

    stall_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    stall_sock.bind(("127.0.0.1", 0))
    stall_sock.listen(1)
    stall_port = stall_sock.getsockname()[1]
    try:
        with Melara(api_key="test-stall", server_url=f"http://127.0.0.1:{stall_port}/v1") as client:
            with pytest.raises((TimeoutError, OSError, MelaraDefaultError)):
                with client.realtime.connect(model="melara/live", open_timeout=0.15):
                    pass
    finally:
        stall_sock.close()

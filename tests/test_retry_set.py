import asyncio

import httpx
import pytest

from melara.utils import BackoffStrategy, RetryConfig
from melara.utils import retries as retry_module
from test_default_timeout_and_retries import (
    CHAT, OPERATIONS, PACKAGE, Clock, async_client_answering, client_answering,
)

CHAT_REPLY = {
    "id": "c", "object": "chat.completion", "created": 0, "model": "maker/model", "system_fingerprint": None,
    "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": "hi"}}],
    "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
}


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Clock:
    fake = Clock()
    monkeypatch.setattr(retry_module.time, "time", fake.time)
    monkeypatch.setattr(retry_module.time, "sleep", fake.sleep)
    monkeypatch.setattr(retry_module.random, "uniform", fake.uniform)

    async def sleep(seconds: float) -> None:
        fake.sleep(seconds)

    monkeypatch.setattr(retry_module.asyncio, "sleep", sleep)
    return fake


def answering(status: int, body: dict | None = None, headers: dict | None = None, log: list | None = None):
    def handler(request: httpx.Request) -> httpx.Response:
        if log is not None:
            log.append(request.url.path)
        return httpx.Response(status, headers=headers or {}, json=body or {"error": {"message": "no", "code": status}})

    return handler


@pytest.mark.parametrize("operation", sorted(OPERATIONS))
def test_a_model_that_is_not_found_is_asked_for_exactly_once(operation: str, clock: Clock) -> None:
    calls: list[str] = []
    with pytest.raises(Exception) as raised:
        OPERATIONS[operation](client_answering(answering(
            404, {"error": {"message": "not found", "code": "model_not_found"}}, log=calls)))
    assert not isinstance(raised.value, (httpx.TransportError, AssertionError))
    assert len(calls) == 1 and clock.slept == []


@pytest.mark.parametrize("status", [400, 401, 402, 403, 408, 409, 413, 422, 501, 504, 524])
def test_a_status_outside_the_set_is_sent_once(status: int, clock: Clock) -> None:
    calls: list[str] = []
    with pytest.raises(Exception):
        client_answering(answering(status, log=calls)).models.list()
    assert len(calls) == 1 and clock.slept == []


@pytest.mark.parametrize("status", [429, 500, 502, 503])
def test_a_status_in_the_set_is_retried_inside_ten_seconds(status: int, clock: Clock) -> None:
    sent_at: list[float] = []
    started = clock.now

    def handler(request: httpx.Request) -> httpx.Response:
        sent_at.append(clock.now - started)
        return httpx.Response(status, json={"error": {"message": "busy", "code": status}})

    with pytest.raises(Exception):
        client_answering(handler).models.list()
    assert len(sent_at) > 1 and sent_at[-1] <= 10.0


@pytest.mark.parametrize("header, value", [("retry-after", "6"), ("retry-after-ms", "6000")])
def test_a_rate_limit_is_retried_after_the_wait_it_asks_for_and_not_sooner(
        header: str, value: str, clock: Clock) -> None:
    sent_at: list[float] = []
    started = clock.now

    def handler(request: httpx.Request) -> httpx.Response:
        sent_at.append(clock.now - started)
        if len(sent_at) == 1:
            return httpx.Response(429, headers={header: value},
                                  json={"error": {"message": "slow down", "code": "rate_limit_exceeded"}})
        return httpx.Response(200, json={"object": "list", "data": []})

    client_answering(handler).models.list()
    assert sent_at == pytest.approx([0.0, 6.0])


@pytest.mark.parametrize("status", [429, 503])
def test_a_wait_that_does_not_fit_in_the_window_sends_nothing_more(status: int, clock: Clock) -> None:
    calls: list[str] = []
    with pytest.raises(Exception) as raised:
        client_answering(answering(status, {"error": {"message": "come back tomorrow", "code": "daily_limit_exceeded"}},
                                   {"retry-after": "3600"}, calls)).models.list()
    assert not isinstance(raised.value, (httpx.TransportError, AssertionError))
    assert len(calls) == 1 and clock.slept == []


@pytest.mark.parametrize("body", [{"detail": {"error": {"code": "invalid_response"}}},
                                  {"error": {"message": "bad image", "code": "invalid_response"}},
                                  {"error": {"message": "502: {'error': {'code': 'invalid_response'}}",
                                             "type": "internal_server_error", "param": None, "code": "502"}}])
def test_an_image_answer_that_was_already_billed_is_not_asked_for_again(body: dict, clock: Clock) -> None:
    calls: list[str] = []
    with pytest.raises(Exception):
        OPERATIONS["images.generate"](client_answering(answering(502, body, log=calls)))
    assert len(calls) == 1 and clock.slept == []


def test_another_bad_gateway_is_still_retried(clock: Clock) -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if len(calls) == 1:
            return httpx.Response(502, json={"error": {"message": "upstream", "code": "provider_unavailable"}})
        return httpx.Response(200, json={"object": "list", "data": []})

    client_answering(handler).models.list()
    assert len(calls) == 2


@pytest.mark.parametrize("failure", [httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout])
@pytest.mark.parametrize("operation", ["chat.send", "models.list"])
def test_a_connect_that_never_got_through_is_tried_again(failure: type, operation: str, clock: Clock) -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if len(calls) == 1:
            raise failure("could not connect", request=request)
        if operation == "chat.send":
            return httpx.Response(200, json=CHAT_REPLY)
        return httpx.Response(200, json={"object": "list", "data": []})

    assert OPERATIONS[operation](client_answering(handler)) is not None
    assert len(calls) == 2


def test_a_connect_that_keeps_failing_gives_up_inside_ten_seconds(clock: Clock) -> None:
    sent_at: list[float] = []
    started = clock.now

    def handler(request: httpx.Request) -> httpx.Response:
        sent_at.append(clock.now - started)
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(httpx.ConnectError):
        client_answering(handler).models.list()
    assert len(sent_at) > 1 and sent_at[-1] <= 10.0 and clock.now - started <= 10.0


@pytest.mark.parametrize("failure", [httpx.ReadTimeout, httpx.WriteTimeout, httpx.ReadError, httpx.WriteError,
                                     httpx.RemoteProtocolError])
@pytest.mark.parametrize("retry_connection_errors", [False, True])
def test_a_request_that_may_have_been_sent_is_never_sent_again(
        failure: type, retry_connection_errors: bool, clock: Clock) -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        raise failure("lost after sending", request=request)

    own = RetryConfig("backoff", BackoffStrategy(100, 100, 1, 1000), retry_connection_errors)
    with pytest.raises(failure):
        client_answering(handler).models.list(retries=own)
    assert len(calls) == 1 and clock.slept == []


def test_the_async_calls_follow_the_same_set(clock: Clock) -> None:
    missing: list[str] = []
    refused: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        refused.append(request.url.path)
        if len(refused) == 1:
            raise httpx.ConnectError("refused", request=request)
        return httpx.Response(200, json=CHAT_REPLY)

    with pytest.raises(Exception):
        asyncio.run(async_client_answering(answering(
            404, {"error": {"message": "not found", "code": "model_not_found"}}, log=missing)).chat.send_async(**CHAT))
    assert len(missing) == 1
    assert asyncio.run(async_client_answering(handler).chat.send_async(**CHAT)) is not None
    assert len(refused) == 2


def test_a_caller_list_of_statuses_still_wins(clock: Clock) -> None:
    calls: list[str] = []
    own = RetryConfig("backoff", BackoffStrategy(100, 100, 1, 1000), False, ["404"])
    with pytest.raises(Exception):
        client_answering(answering(404, log=calls)).models.list(retries=own)
    assert len(calls) > 1


def test_no_operation_keeps_a_retry_list_of_its_own() -> None:
    offenders = sorted(path.name for path in PACKAGE.glob("*.py") if 'retry_config = (retries, ["5XX"])' in path.read_text())
    assert offenders == []

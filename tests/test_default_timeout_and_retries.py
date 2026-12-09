import asyncio
import pathlib

import httpx
import pytest

from melara import Melara
from melara.utils import BackoffStrategy, RetryConfig
from melara.utils import retries as retry_module

PACKAGE = pathlib.Path(retry_module.__file__).resolve().parent.parent
CHAT = {"model": "maker/model", "messages": [{"role": "user", "content": "hello"}]}
OPERATIONS = {
    "chat.send": lambda client: client.chat.send(**CHAT),
    "responses.send": lambda client: client.responses.send(model="maker/model", input="hello"),
    "embeddings.generate": lambda client: client.embeddings.generate(model="maker/model", input="hello"),
    "images.generate": lambda client: client.images.generate(model="maker/model", prompt="a red circle"),
    "tts.create_speech": lambda client: client.tts.create_speech(model="maker/model", input="hello", voice="voice"),
    "stt.create_transcription_multipart": lambda client: client.stt.create_transcription_multipart(
        model="maker/model", file={"file_name": "say.mp3", "content": b"audio", "content_type": "audio/mpeg"}),
    "models.list": lambda client: client.models.list(),
    "search.create": lambda client: client.search.create(query="hello"),
}


class Clock:
    def __init__(self) -> None:
        self.now = 1_000_000.0
        self.slept: list[float] = []
        self.late = 0.0
        self.jitter: list[float] = []

    def time(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds + self.late

    def uniform(self, low: float, high: float) -> float:
        return self.jitter.pop(0) if self.jitter else high


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Clock:
    fake = Clock()
    monkeypatch.setattr(retry_module.time, "time", fake.time)
    monkeypatch.setattr(retry_module.time, "sleep", fake.sleep)
    monkeypatch.setattr(retry_module.random, "uniform", fake.uniform)
    return fake


def client_answering(handler, **options) -> Melara:
    transport = httpx.MockTransport(handler)
    return Melara(api_key="test", server_url="https://gateway.invalid/v1",
                  client=httpx.Client(transport=transport, follow_redirects=True), **options)


def test_the_default_clients_wait_for_a_slow_reply_and_still_give_up_on_a_dead_address() -> None:
    client = Melara(api_key="test")
    for http in (client.sdk_configuration.client, client.sdk_configuration.async_client):
        assert http.timeout.read is None and http.timeout.write is None and http.timeout.pool is None
        assert http.timeout.connect == 10.0


def test_a_timeout_the_caller_asks_for_still_applies() -> None:
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(dict(request.extensions["timeout"]))
        return httpx.Response(200, json={"object": "list", "data": []})

    client_answering(handler, timeout_ms=1500).models.list()
    assert seen[0]["read"] == 1.5 and seen[0]["connect"] == 1.5


@pytest.mark.parametrize("operation", sorted(OPERATIONS))
def test_a_request_that_times_out_is_not_sent_again(operation: str, clock: Clock) -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        raise httpx.ReadTimeout("no reply yet", request=request)

    with pytest.raises(httpx.ReadTimeout):
        OPERATIONS[operation](client_answering(handler))
    assert len(calls) == 1 and clock.slept == []


@pytest.mark.parametrize("operation", sorted(OPERATIONS))
def test_a_server_error_is_retried_for_ten_seconds_at_most(operation: str, clock: Clock) -> None:
    clock.jitter = [1.0, 1.0, 0.5004]
    sent_at: list[float] = []
    started = clock.now

    def handler(request: httpx.Request) -> httpx.Response:
        sent_at.append(clock.now - started)
        return httpx.Response(503, json={"error": {"message": "unavailable", "code": 503}})

    with pytest.raises(Exception) as raised:
        OPERATIONS[operation](client_answering(handler))
    assert not isinstance(raised.value, (httpx.TransportError, AssertionError))
    assert len(sent_at) == 4
    assert max(clock.slept) <= 4.0 and sent_at[-1] <= 10.0 and clock.now - started <= 10.0


@pytest.mark.parametrize("header", ["retry-after", "retry-after-ms"])
def test_a_long_wait_the_server_asks_for_does_not_stretch_the_window(header: str, clock: Clock) -> None:
    sent_at: list[float] = []
    started = clock.now
    asked = "3600" if header == "retry-after" else "3600000"

    def handler(request: httpx.Request) -> httpx.Response:
        sent_at.append(clock.now - started)
        return httpx.Response(503, headers={header: asked}, json={"error": {"message": "unavailable", "code": 503}})

    with pytest.raises(Exception):
        client_answering(handler).models.list()
    assert sent_at == [0.0] and clock.slept == []


def async_client_answering(handler) -> Melara:
    return Melara(api_key="test", server_url="https://gateway.invalid/v1",
                  async_client=httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=True))


def test_the_async_calls_follow_the_same_two_rules(clock: Clock, monkeypatch: pytest.MonkeyPatch) -> None:
    async def sleep(seconds: float) -> None:
        clock.sleep(seconds)

    monkeypatch.setattr(retry_module.asyncio, "sleep", sleep)
    timed_out: list[int] = []
    sent_at: list[float] = []
    started = clock.now

    def no_reply(request: httpx.Request) -> httpx.Response:
        timed_out.append(1)
        raise httpx.ReadTimeout("no reply yet", request=request)

    def unavailable(request: httpx.Request) -> httpx.Response:
        sent_at.append(clock.now - started)
        return httpx.Response(503, headers={"retry-after": "3600"}, json={"error": {"message": "unavailable", "code": 503}})

    with pytest.raises(httpx.ReadTimeout):
        asyncio.run(async_client_answering(no_reply).chat.send_async(**CHAT))
    assert len(timed_out) == 1 and clock.slept == []
    with pytest.raises(Exception):
        asyncio.run(async_client_answering(unavailable).chat.send_async(**CHAT))
    assert sent_at == [0.0] and clock.slept == []


def test_a_server_error_that_clears_is_answered_on_the_retry(clock: Clock) -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        if len(calls) == 1:
            return httpx.Response(502, json={"error": {"message": "bad gateway", "code": 502}})
        return httpx.Response(200, json={"object": "list", "data": []})

    assert client_answering(handler).models.list() is not None
    assert len(calls) == 2 and len(clock.slept) == 1


def test_a_caller_can_turn_retries_off(clock: Clock) -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(503, json={"error": {"message": "unavailable", "code": 503}})

    with pytest.raises(Exception):
        client_answering(handler, retry_config=RetryConfig("none", None, False)).models.list()
    assert len(calls) == 1 and clock.slept == []


def test_a_caller_config_does_not_make_a_timed_out_request_be_sent_again(clock: Clock) -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        raise httpx.ReadTimeout("no reply yet", request=request)

    patient = RetryConfig("backoff", BackoffStrategy(100, 100, 1, 1000), True)
    with pytest.raises(httpx.ReadTimeout):
        client_answering(handler).models.list(retries=patient)
    assert len(calls) == 1


@pytest.mark.parametrize("last_jitter, sent", [(0.5, [0.0, 1.5, 3.5, 6.0, 10.0]), (0.5004, [0.0, 1.5, 3.5, 6.0004])])
def test_the_last_retry_may_start_at_ten_seconds_and_never_after(last_jitter: float, sent: list, clock: Clock) -> None:
    clock.jitter = [1.0, 1.0, last_jitter]
    sent_at: list[float] = []
    started = clock.now

    def handler(request: httpx.Request) -> httpx.Response:
        sent_at.append(clock.now - started)
        return httpx.Response(503, json={"error": {"message": "unavailable", "code": 503}})

    with pytest.raises(Exception):
        client_answering(handler).models.list()
    assert sent_at == pytest.approx(sent)


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_wait_that_ends_late_is_not_followed_by_a_request_after_ten_seconds(
        mode: str, clock: Clock, monkeypatch: pytest.MonkeyPatch) -> None:
    async def sleep(seconds: float) -> None:
        clock.sleep(seconds)

    monkeypatch.setattr(retry_module.asyncio, "sleep", sleep)
    clock.late = 1.2
    sent_at: list[float] = []
    started = clock.now

    def handler(request: httpx.Request) -> httpx.Response:
        sent_at.append(clock.now - started)
        return httpx.Response(503, headers={"retry-after": "4"}, json={"error": {"message": "unavailable", "code": 503}})

    with pytest.raises(Exception) as raised:
        if mode == "sync":
            client_answering(handler).models.list()
        else:
            asyncio.run(async_client_answering(handler).chat.send_async(**CHAT))
    assert not isinstance(raised.value, (httpx.TransportError, AssertionError))
    assert sent_at == pytest.approx([0.0, 5.2])


def test_a_retried_connect_is_raised_when_a_late_wait_passes_the_limit_the_caller_set(clock: Clock) -> None:
    clock.late = 0.5
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        raise httpx.ConnectError("refused", request=request)

    patient = RetryConfig("backoff", BackoffStrategy(100, 100, 1, 1000), True)
    with pytest.raises(httpx.ConnectError):
        client_answering(handler).models.list(retries=patient)
    assert len(calls) == 2


def test_no_operation_carries_its_own_hour_long_retry_default() -> None:
    offenders = sorted(
        path.name for path in PACKAGE.glob("*.py")
        if "BackoffStrategy(500, 60000, 1.5, 3600000)" in path.read_text()
    )
    assert offenders == []

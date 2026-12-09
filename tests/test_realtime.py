import asyncio
import json
import threading
from contextlib import contextmanager
from importlib.resources import files

import httpx
import pytest
from websockets.sync.server import serve

from melara import Melara, errors
from melara.realtime import RealtimeError, realtime_url

KEY = "-".join(["test", "realtime", "key"])


@contextmanager
def realtime_server(script, refuse=None):
    seen = {}

    def handler(socket):
        seen["path"] = socket.request.path
        seen["headers"] = dict(socket.request.headers.raw_items())
        seen["subprotocol"] = socket.subprotocol
        script(socket, seen)

    def process_request(connection, request):
        return connection.respond(refuse, "refused\n") if refuse else None

    with serve(handler, "127.0.0.1", 0, subprotocols=["realtime"], process_request=process_request) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.socket.getsockname()[1]}/v1", seen
        finally:
            server.shutdown()
            thread.join(5)


def client(base_url, **kwargs):
    kwargs.setdefault("api_key", KEY)
    return Melara(server_url=base_url, app_name="Example", app_url="https://example.com", retry_config=None, **kwargs)


def chat_turn(socket, seen):
    socket.send("not json")
    socket.send(json.dumps({"no": "type"}))
    socket.send(json.dumps({"type": "session.created"}))
    seen["received"] = json.loads(socket.recv())
    socket.send(json.dumps({"type": "response.done"}))
    socket.close(1000)


def test_default_address_is_the_api_host_with_the_model():
    endpoint = json.loads(files("melara").joinpath("endpoints.json").read_text(encoding="utf-8"))["baseUrl"]
    url = realtime_url(endpoint, "voice model")
    assert url.startswith("wss://") and url.endswith("/v1/realtime?model=voice+model")
    assert realtime_url("http://127.0.0.1:4300/v1/", "m") == "ws://127.0.0.1:4300/v1/realtime?model=m"


def test_connect_sends_the_key_header_and_streams_events():
    with realtime_server(chat_turn) as (base_url, seen):
        with client(base_url).realtime.connect(model="voice-model") as session:
            events = []
            for event in session:
                events.append(event["type"])
                if event["type"] == "session.created":
                    session.send({"type": "response.create"})
    assert events == ["session.created", "response.done"]
    assert seen["path"] == "/v1/realtime?model=voice-model"
    headers = {name.lower(): value for name, value in seen["headers"].items()}
    assert headers["authorization"] == f"Bearer {KEY}"
    assert headers["x-melara-app-name"] == "Example"
    assert headers["x-melara-app-url"] == "https://example.com"
    assert headers["user-agent"].startswith("melara-python/")
    assert KEY not in seen["path"]
    assert seen["subprotocol"] == "realtime"
    assert seen["received"] == {"type": "response.create"}


def test_policy_close_raises_with_code_and_reason():
    def withdraw(socket, seen):
        socket.close(1008, "credential_withdrawn")

    with realtime_server(withdraw) as (base_url, _):
        session = client(base_url).realtime.connect(model="voice-model")
        with pytest.raises(RealtimeError) as raised:
            session.recv()
    assert (raised.value.code, raised.value.reason) == (1008, "credential_withdrawn")


def test_refused_upgrade_raises_with_the_status():
    with realtime_server(chat_turn, refuse=403) as (base_url, _):
        with pytest.raises(RealtimeError) as raised:
            client(base_url).realtime.connect(model="voice-model")
    assert raised.value.code == 403


def test_connect_needs_an_api_key(monkeypatch):
    monkeypatch.delenv("MELARA_API_KEY", raising=False)
    with pytest.raises(RealtimeError):
        Melara(server_url="http://127.0.0.1:9/v1").realtime.connect(model="voice-model")


def test_async_connect_streams_events():
    async def run(base_url):
        session = await client(base_url).realtime.connect_async(model="voice-model")
        events = []
        async with session:
            async for event in session:
                events.append(event["type"])
                if event["type"] == "session.created":
                    await session.send({"type": "response.create"})
        return events

    with realtime_server(chat_turn) as (base_url, seen):
        assert asyncio.run(run(base_url)) == ["session.created", "response.done"]
    assert seen["received"] == {"type": "response.create"}


def test_client_secret_uses_the_sdk_transport():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json={"value": "short-lived", "expires_at": 1_900_000_000})

    transport = httpx.MockTransport(handler)
    melara = client("https://gateway.example/v1", client=httpx.Client(transport=transport),
                    async_client=httpx.AsyncClient(transport=transport))
    secret = melara.realtime.client_secrets.create(model="voice-model", expires_after_seconds=120)
    assert secret == {"value": "short-lived", "expires_at": 1_900_000_000,
                      "url": "wss://gateway.example/v1/realtime?model=voice-model"}
    assert asyncio.run(melara.realtime.client_secrets.create_async(model="voice-model"))["value"] == "short-lived"
    first = requests[0]
    assert str(first.url) == "https://gateway.example/v1/realtime/client_secrets"
    assert first.headers["authorization"] == f"Bearer {KEY}"
    assert first.headers["x-melara-app-name"] == "Example"
    assert json.loads(first.content) == {
        "session": {"type": "realtime", "model": "voice-model"},
        "expires_after": {"anchor": "created_at", "seconds": 120},
    }
    assert json.loads(requests[1].content) == {"session": {"type": "realtime", "model": "voice-model"}}


def test_refused_client_secret_raises_the_sdk_error():
    transport = httpx.MockTransport(lambda request: httpx.Response(403, json={"error": {"code": "plan_key"}}))
    melara = client("https://gateway.example/v1", client=httpx.Client(transport=transport))
    with pytest.raises(errors.ForbiddenResponseError) as raised:
        melara.realtime.client_secrets.create(model="voice-model")
    assert raised.value.status_code == 403

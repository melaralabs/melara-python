import asyncio
import json
import threading
from typing import Any, Dict, List

import httpx
import pytest
from pydantic import BaseModel

from melara import (
    AgentTool,
    CallModelEvent,
    ConversationState,
    Melara,
    ToolOutputInput,
    has_tool_call,
    step_count_is,
)
from melara import errors
from melara.realtime import browser_subprotocols, realtime_url
from melara.testing import (
    ScriptedMelara,
    error_step,
    no_credits_step,
    responses_text_step,
    responses_tool_calls_step,
)
from melara.utils import eventstreaming


def test_lazy_httpx_client_lifecycle_and_explicit_close() -> None:
    m = Melara(api_key="test-key", server_url="https://melara.test/v1")
    assert m.sdk_configuration.__dict__["_client"] is None
    assert m.sdk_configuration.__dict__["_async_client"] is None

    sync_client = m.sdk_configuration.client
    assert sync_client is not None
    assert m.sdk_configuration.__dict__["_async_client"] is None
    m.close()
    assert sync_client.is_closed
    assert m.sdk_configuration.__dict__["_client"] is None

    async def _run_async() -> None:
        async with Melara(api_key="test-key", server_url="https://melara.test/v1") as am:
            assert am.sdk_configuration.__dict__["_client"] is None
            ac = am.sdk_configuration.async_client
            assert ac is not None
            assert am.sdk_configuration.__dict__["_client"] is None
        assert ac.is_closed

    asyncio.run(_run_async())


def test_sse_inline_partial_error_validation_and_sentinel_check() -> None:
    bad_err_response = httpx.Response(
        200,
        headers={"content-type": "text/event-stream"},
        content=b'data: {"error":{"code":402}}\n\n',
    )
    stream = eventstreaming.EventStream(bad_err_response, json.loads, sentinel="[DONE]")
    with pytest.raises(errors.MelaraError):
        list(stream)

    no_done = httpx.Response(
        200,
        headers={"content-type": "text/event-stream"},
        content=b'data: {"type":"delta","text":"hi"}\n\n',
    )
    strict = eventstreaming.EventStream(
        no_done, json.loads, sentinel="[DONE]", require_sentinel=True
    )
    with pytest.raises(errors.MelaraError):
        list(strict)
    assert not strict.sentinel_received

    with_done = httpx.Response(
        200,
        headers={"content-type": "text/event-stream"},
        content=b'data: {"type":"delta","text":"hi"}\n\ndata: [DONE]\n\n',
    )
    ok_stream = eventstreaming.EventStream(
        with_done, json.loads, sentinel="[DONE]", require_sentinel=True
    )
    assert len(list(ok_stream)) == 1
    assert ok_stream.sentinel_received


def test_guardrails_204_non_json_and_attribution_and_typed_errors() -> None:
    seen_headers: List[Dict[str, str]] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen_headers.append(dict(req.headers.items()))
        if req.method == "DELETE":
            return httpx.Response(204, content=b"")
        if req.url.path.endswith("/catalog"):
            return httpx.Response(200, content=b"not-json")
        return httpx.Response(
            403,
            json={"error": {"code": 403, "message": "Forbidden by policy"}},
        )

    client = Melara(
        api_key="mgmt-key",
        server_url="https://melara.test/v1",
        app_name="MyApp",
        app_url="https://myapp.example",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    assert client.guardrails.delete(workspace_id="ws_1", guardrail_id="g_1") is None
    assert seen_headers[0]["x-melara-app-name"] == "MyApp"
    assert seen_headers[0]["x-melara-app-url"] == "https://myapp.example"

    with pytest.raises(errors.ResponseValidationError):
        client.guardrails.catalog(workspace_id="ws_1")

    with pytest.raises(errors.ForbiddenResponseError):
        client.guardrails.list(workspace_id="ws_1")


def test_models_include_metadata_and_realtime_hardening() -> None:
    seen_urls: List[str] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen_urls.append(str(req.url))
        if req.url.path.endswith("/realtime/client_secrets"):
            return httpx.Response(200, headers={"content-type": "application/json"}, content=b"{bad")
        return httpx.Response(200, json={"object": "list", "data": []})

    client = Melara(
        api_key="test-key",
        server_url="https://melara.test/v1",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    client.models.list(include_metadata=True)
    assert "include_metadata=true" in seen_urls[0]

    with pytest.raises(errors.ResponseValidationError):
        client.realtime.client_secrets.create(model="voice-1")

    assert browser_subprotocols("ek_live_123") == ["realtime", "openai-insecure-api-key.ek_live_123"]
    with pytest.raises(ValueError):
        browser_subprotocols("bad secret")

    captured: Dict[str, Any] = {}

    class FakeSocket:
        def send(self, _data: str) -> None:
            pass

        def recv(self) -> str:
            return json.dumps({"type": "session.created"})

        def close(self, _code: int = 1000, _reason: str = "") -> None:
            pass

    def fake_connect(url: str, **kwargs: Any) -> FakeSocket:
        captured["url"] = url
        captured["kwargs"] = kwargs
        return FakeSocket()

    conn = client.realtime.connect(
        model="voice-1",
        http_headers={"X-Custom": "1"},
        connect_fn=fake_connect,
    )
    assert captured["kwargs"]["max_size"] == 1 << 20
    assert captured["kwargs"]["additional_headers"]["x-custom"] == "1"
    assert conn.recv()["type"] == "session.created"


class WeatherArgs(BaseModel):
    city: str


def test_call_model_sync_streaming_hitl_partial_approval_and_manual_tools() -> None:
    scripted = ScriptedMelara(
        [
            responses_tool_calls_step(
                response_id="resp_1",
                calls=[
                    {"call_id": "c_auto", "name": "weather", "arguments": '{"city":"Almaty"}'},
                    {"call_id": "c_ap1", "name": "deploy", "arguments": '{"env":"staging"}'},
                    {"call_id": "c_ap2", "name": "drop_db", "arguments": '{"env":"prod"}'},
                    {"call_id": "c_man", "name": "ask_questions", "arguments": '{"q":"region?"}'},
                ],
                stream=True,
            ),
            responses_text_step(response_id="resp_2", text="All done safely.", stream=True),
        ]
    )
    client = scripted.client()

    def weather_gen(args: WeatherArgs):
        yield {"status": "fetching", "city": args.city}
        yield {"tempC": 22}

    events: List[CallModelEvent] = []
    tools = [
        AgentTool(name="weather", input_model=WeatherArgs, execute=weather_gen),
        AgentTool(name="deploy", require_approval=True, execute=lambda args: {"deployed": args["env"]}),
        AgentTool(name="drop_db", require_approval=True, execute=lambda _args: pytest.fail("must not run")),
        AgentTool(name="ask_questions", execute=None),
    ]

    r1 = client.call_model(
        model="test-model",
        prompt="Ship release",
        tools=tools,
        stream=True,
        on_event=events.append,
    )
    assert r1.requires_approval()
    assert len(r1.pending_approvals) == 2
    assert len(r1.pending_tool_outputs) == 1
    assert any(e.type == "tool.preliminary_result" for e in events)

    roundtripped = ConversationState.from_dict(r1.state.to_dict())
    assert len(roundtripped.pending_approvals) == 2

    with pytest.raises(ValueError):
        r1.resume(approve_tool_calls=["c_ap1"], reject_tool_calls={"c_ap1": "conflict"})

    r2 = r1.resume(approve_tool_calls=["c_ap1"])
    assert r2.requires_approval()
    assert [p.call_id for p in r2.pending_approvals] == ["c_ap2"]

    r3 = r2.resume(reject_tool_calls={"c_ap2": "Prod drop forbidden"})
    assert r3.requires_tool_outputs()
    assert [p.call_id for p in r3.pending_tool_outputs] == ["c_man"]

    r4 = r3.resume(tool_outputs=[ToolOutputInput(call_id="c_man", output={"region": "eu"})])
    assert r4.status == "completed"
    assert r4.text == "All done safely."
    assert len(scripted.requests) == 2
    second_body = scripted.requests[1].json()
    assert second_body["store"] is False
    raw_second = json.dumps(second_body)
    for expected in ("c_auto", "c_ap1", "c_ap2", "Prod drop forbidden", "c_man", "eu"):
        assert expected in raw_second


def test_call_model_async_malformed_args_stop_cancel_and_no_credits() -> None:
    async def _run() -> None:
        scripted = ScriptedMelara(
            [
                responses_tool_calls_step(
                    calls=[{"call_id": "c_bad", "name": "weather", "arguments": "{broken"}],
                    stream=False,
                ),
                responses_text_step(text="Recovered.", stream=False),
            ]
        )
        client = scripted.client()

        async def _weather(args: WeatherArgs) -> Dict[str, Any]:
            raise AssertionError("must not run on bad json")

        res = await client.call_model_async(
            model="test-model",
            prompt="Hi",
            tools=[AgentTool(name="weather", input_model=WeatherArgs, execute=_weather)],
            stop_when=[step_count_is(5), has_tool_call("never")],
        )
        assert res.status == "completed"
        assert res.text == "Recovered."
        assert res.tool_results[0].error is not None

        err_client = ScriptedMelara([no_credits_step()]).client()
        with pytest.raises(errors.PaymentRequiredResponseError):
            await err_client.call_model_async(model="test-model", prompt="Paywall")

        cancel = threading.Event()
        cancel.set()
        with pytest.raises(asyncio.CancelledError):
            await err_client.call_model_async(model="test-model", prompt="Stop", cancel_event=cancel)

        typed_502 = ScriptedMelara([error_step(502, "bad_gateway", "Upstream down")]).client()
        with pytest.raises(errors.BadGatewayResponseError):
            await typed_502.call_model_async(model="test-model", prompt="Fail", retries=None)

    asyncio.run(_run())


def test_call_model_string_input_pydantic_state_json_and_followup_prompt() -> None:
    scripted = ScriptedMelara(
        [
            responses_tool_calls_step(
                calls=[{"call_id": "c_pyd", "name": "weather", "arguments": '{"city": "London"}'}],
                stream=False,
            ),
            responses_text_step(text="It is rainy.", stream=False),
            responses_text_step(text="Take an umbrella.", stream=False),
        ]
    )
    tool = AgentTool(
        name="weather",
        input_model=WeatherArgs,
        require_approval=True,
        execute=lambda args: {"city": args.city, "rain": True},
    )
    with scripted.client() as client:
        paused = client.call_model(model="test-model", input="Weather in London?", tools=[tool])
        assert paused.requires_approval()
        dumped = json.dumps(paused.state.to_dict())
        restored = ConversationState.from_dict(json.loads(dumped))
        assert restored.pending_approvals[0].parsed == {"city": "London"}

        done = paused.resume(approve_tool_calls=["c_pyd"])
        assert done.status == "completed"
        assert done.text == "It is rainy."

        follow = client.call_model(
            model="test-model",
            state=done.state,
            prompt="Should I carry an umbrella?",
        )
        assert follow.text == "Take an umbrella."
        last_input = scripted.requests[2].json()["input"]
        assert last_input[-1] == {"role": "user", "content": "Should I carry an umbrella?"}


def test_call_model_stream_non_sse_json_truncated_sse_and_bare_error_events() -> None:
    payload = json.dumps(
        {
            "id": "resp_json_fallback",
            "object": "response",
            "status": "completed",
            "model": "test-model",
            "output": [
                {
                    "type": "message",
                    "id": "m1",
                    "role": "assistant",
                    "status": "completed",
                    "content": [{"type": "output_text", "text": "Fallback JSON ok", "annotations": []}],
                }
            ],
            "usage": {"input_tokens": 2, "output_tokens": 2, "total_tokens": 4},
        }
    ).encode("utf-8")

    class UnreadSyncStream(httpx.SyncByteStream):
        def __iter__(self):
            yield payload

    class UnreadAsyncStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield payload

    sync_client = Melara(
        api_key="k",
        server_url="https://melara.test/v1",
        client=httpx.Client(
            transport=httpx.MockTransport(
                lambda _req: httpx.Response(
                    200,
                    headers={"content-type": "application/json"},
                    stream=UnreadSyncStream(),
                )
            )
        ),
    )
    res = sync_client.call_model(model="test-model", input="hi", stream=True)
    assert res.text == "Fallback JSON ok"
    sync_client.close()

    async def _check_async() -> None:
        async_client = Melara(
            api_key="k",
            server_url="https://melara.test/v1",
            async_client=httpx.AsyncClient(
                transport=httpx.MockTransport(
                    lambda _req: httpx.Response(
                        200,
                        headers={"content-type": "application/json"},
                        stream=UnreadAsyncStream(),
                    )
                )
            ),
        )
        async_res = await async_client.call_model_async(model="test-model", input="hi", stream=True)
        assert async_res.text == "Fallback JSON ok"
        await async_client.aclose()

    asyncio.run(_check_async())

    truncated = ScriptedMelara(
        [
            lambda _req: httpx.Response(
                200,
                headers={"content-type": "text/event-stream"},
                content=b'data: {"type":"response.output_text.delta","delta":"half"}\n\n',
            )
        ]
    ).client()
    with pytest.raises(errors.MelaraError):
        truncated.call_model(model="test-model", input="hi", stream=True)

    bare_err = ScriptedMelara(
        [
            lambda _req: httpx.Response(
                200,
                headers={"content-type": "text/event-stream"},
                content=b'data: {"type":"error","code":"guardrail_blocked","message":"Blocked"}\n\n',
            )
        ]
    ).client()
    with pytest.raises(errors.ForbiddenResponseError):
        bare_err.call_model(model="test-model", input="hi", stream=True)


def test_realtime_ws_scheme_and_client_secrets_default_retry() -> None:
    assert realtime_url("ws://127.0.0.1:8080/v1", "voice") == "ws://127.0.0.1:8080/v1/realtime?model=voice"
    assert realtime_url("wss://api.melara.example/v1", "voice") == "wss://api.melara.example/v1/realtime?model=voice"

    attempts = 0

    def _handler(_req: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(503, json={"error": {"code": "service_unavailable", "message": "retry"}})
        return httpx.Response(200, json={"value": "ek_retry_ok", "expires_at": 1700000100})

    with Melara(
        api_key="k",
        server_url="https://melara.test/v1",
        client=httpx.Client(transport=httpx.MockTransport(_handler)),
    ) as client:
        secret = client.realtime.client_secrets.create(model="voice")
        assert secret["value"] == "ek_retry_ok"
        assert attempts == 2

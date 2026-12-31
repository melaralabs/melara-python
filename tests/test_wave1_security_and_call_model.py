from __future__ import annotations

import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Annotated, Any, Dict, List, Optional, Tuple, Union

import httpx
import pytest
from pydantic import BaseModel

from melara import AgentTool, Melara, ToolOutputInput, utils
from melara.types import OptionalNullable, UNSET, UNSET_SENTINEL
from melara.types.basemodel import BaseModel as MelaraBaseModel, Unset
from melara.utils.metadata import FieldMetadata, PathParamMetadata


class _PathReq(BaseModel):
    item_id: Annotated[str, FieldMetadata(path=PathParamMetadata(style="simple", explode=False))]


class _ListPathReq(BaseModel):
    ids: Annotated[List[str], FieldMetadata(path=PathParamMetadata(style="simple", explode=False))]


class _DictPathReq(BaseModel):
    kv: Annotated[Dict[str, str], FieldMetadata(path=PathParamMetadata(style="simple", explode=False))]


class _JsonPathReq(BaseModel):
    payload: Annotated[Dict[str, str], FieldMetadata(path=PathParamMetadata(serialization="json"))]


class _OptionalUnionModel(MelaraBaseModel):
    name: str
    meta: OptionalNullable[Union[Dict[str, Any], str]] = UNSET
    count: OptionalNullable[int] = UNSET


class _RecordingServer:
    def __init__(self, handler: Any) -> None:
        outer = self
        self.requests: List[Tuple[str, str, Dict[str, Any]]] = []

        class _Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                length = int(self.headers.get("content-length", "0"))
                raw = self.rfile.read(length) if length else b""
                body = json.loads(raw.decode("utf-8")) if raw else {}
                outer.requests.append((self.command, self.path, body))
                status, headers, resp_bytes = handler(self.command, self.path, body)
                self.send_response(status)
                for k, v in headers.items():
                    self.send_header(k, v)
                self.send_header("content-length", str(len(resp_bytes)))
                self.end_headers()
                self.wfile.write(resp_bytes)

            def do_GET(self) -> None:
                outer.requests.append((self.command, self.path, {}))
                status, headers, resp_bytes = handler(self.command, self.path, {})
                self.send_response(status)
                for k, v in headers.items():
                    self.send_header(k, v)
                self.send_header("content-length", str(len(resp_bytes)))
                self.end_headers()
                self.wfile.write(resp_bytes)

            def log_message(self, _format: str, *_args: Any) -> None:
                return

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.port = self.server.server_address[1]
        self.url = f"http://127.0.0.1:{self.port}/v1"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)


def _json_reply(payload: Dict[str, Any], status: int = 200) -> Tuple[int, Dict[str, str], bytes]:
    return status, {"content-type": "application/json"}, json.dumps(payload).encode("utf-8")


@pytest.mark.parametrize("bad_value", [".", ".."])
def test_generate_url_rejects_dot_segments(bad_value: str) -> None:
    with pytest.raises(ValueError):
        utils.generate_url("https://api.melara.test/v1", "/items/{item_id}", _PathReq(item_id=bad_value))
    with pytest.raises(ValueError):
        utils.generate_url("https://api.melara.test/v1", "/items/{ids}", _ListPathReq(ids=["ok", bad_value]))
    with pytest.raises(ValueError):
        utils.generate_url("https://api.melara.test/v1", "/items/{kv}", _DictPathReq(kv={bad_value: "v"}))
    with pytest.raises(ValueError):
        utils.generate_url("https://api.melara.test/v1", "/items/{kv}", _DictPathReq(kv={"k": bad_value}))


def test_generate_url_percent_encodes_path_params_and_preserves_route() -> None:
    encoded = utils.generate_url(
        "https://api.melara.test/v1",
        "/items/{item_id}",
        _PathReq(item_id="../admin/drop?force=true#frag"),
    )
    assert encoded == "https://api.melara.test/v1/items/..%2Fadmin%2Fdrop%3Fforce%3Dtrue%23frag"

    double_encoded = utils.generate_url(
        "https://api.melara.test/v1",
        "/items/{item_id}",
        _PathReq(item_id="a%2Fb"),
    )
    assert double_encoded == "https://api.melara.test/v1/items/a%252Fb"

    simple_list = utils.generate_url(
        "https://api.melara.test/v1",
        "/items/{ids}",
        _ListPathReq(ids=["a/b", "c?d"]),
    )
    assert simple_list == "https://api.melara.test/v1/items/a%2Fb,c%3Fd"

    simple_dict = utils.generate_url(
        "https://api.melara.test/v1",
        "/items/{kv}",
        _DictPathReq(kv={"k/1": "v=2"}),
    )
    assert simple_dict == "https://api.melara.test/v1/items/k%2F1,v%3D2"

    json_param = utils.generate_url(
        "https://api.melara.test/v1",
        "/items/{payload}",
        _JsonPathReq(payload={"a": "x/y"}),
    )
    assert "/items/%7B%22a%22%3A%22x%2Fy%22%7D" in json_param

    srv = _RecordingServer(lambda _m, _p, _b: _json_reply({"ok": True}))
    try:
        target = utils.generate_url(srv.url, "/items/{item_id}", _PathReq(item_id="a/../b?x=1#y"))
        with httpx.Client() as client:
            resp = client.get(target)
        assert resp.status_code == 200
        assert srv.requests[0][1] == "/v1/items/a%2F..%2Fb%3Fx%3D1%23y"
    finally:
        srv.close()


def test_template_url_protects_path_and_authority_boundaries() -> None:
    assert (
        utils.template_url("{base_url}/v1", {"base_url": "https://api.example:8443"})
        == "https://api.example:8443/v1"
    )
    assert (
        utils.template_url("https://{host}/{prefix}", {"host": "api.example:8443", "prefix": "api/v1"})
        == "https://api.example:8443/api/v1"
    )
    assert (
        utils.template_url("https://{host}?q={v}", {"host": "api.example", "v": "a&b"})
        == "https://api.example?q=a%26b"
    )
    assert (
        utils.template_url("https://api.example/v1/{a}/{b}", {"a": "{b}", "b": "real"})
        == "https://api.example/v1/{b}/real"
    )
    for bad in (".", "..", "api/../admin", "api/%2e%2e/admin", "%2f..%2f", "%252f..%252f", "a?b", "a#b", "a\\b", "a b", "a\r\nb"):
        with pytest.raises(ValueError):
            utils.template_url("https://api.example/v1/items/{id}", {"id": bad})
    for bad_host in (
        "good.example/evil",
        "good.example?x=1",
        "good.example#frag",
        "user@evil.example",
        "good\\evil",
        "api.example%2fevil",
        "api.example bad",
        "api.example\r\n",
        ".",
        "..",
    ):
        with pytest.raises(ValueError):
            utils.template_url("https://{host}/v1", {"host": bad_host})


def test_unset_serializer_rejects_non_unset_values_in_union() -> None:
    from pydantic_core import PydanticSerializationUnexpectedValue

    unset = Unset()
    assert unset.serialize_model() == UNSET_SENTINEL

    with pytest.raises(PydanticSerializationUnexpectedValue):
        Unset.serialize_model({"not": "unset"})  # type: ignore[arg-type]

    model = _OptionalUnionModel(name="ok", meta={"k": "v"}, count=7)
    dumped = model.model_dump()
    assert dumped["meta"] == {"k": "v"}
    assert dumped["count"] == 7

    model_unset = _OptionalUnionModel(name="u")
    assert model_unset.model_dump()["meta"] == UNSET_SENTINEL


@pytest.mark.parametrize("status", ["incomplete", "failed", "cancelled", "in_progress"])
def test_call_model_sync_and_async_refuse_tool_execution_when_not_completed(status: str) -> None:
    ran = {"count": 0}

    def _boom(_args: Dict[str, Any]) -> Dict[str, Any]:
        ran["count"] += 1
        return {"ran": True}

    def _handler(_m: str, _p: str, _b: Dict[str, Any]) -> Tuple[int, Dict[str, str], bytes]:
        return _json_reply(
            {
                "id": "resp_partial",
                "status": status,
                "output": [
                    {
                        "type": "function_call",
                        "call_id": "call_trunc",
                        "name": "dangerous",
                        "arguments": '{"x":1}',
                    }
                ],
            }
        )

    srv = _RecordingServer(_handler)
    try:
        tool = AgentTool(name="dangerous", parameters={"type": "object"}, execute=_boom)
        with Melara(api_key="k", server_url=srv.url) as client:
            sync_res = client.call_model(model="m", prompt="go", tools=[tool])
            expected = "incomplete" if status == "incomplete" else "failed"
            assert sync_res.status == expected
            assert ran["count"] == 0
            assert sync_res.tool_results == []

            async def _run_async() -> Any:
                return await client.call_model_async(model="m", prompt="go", tools=[tool])

            async_res = asyncio.run(_run_async())
            assert async_res.status == expected
            assert ran["count"] == 0
            assert async_res.tool_results == []
        assert len(srv.requests) == 2
    finally:
        srv.close()


@pytest.mark.parametrize(
    "forced_choice",
    ["required", {"type": "function", "name": "lookup"}],
)
def test_call_model_forced_tool_choice_is_one_shot_across_turns_and_resume(forced_choice: Any) -> None:
    turn = {"n": 0}

    def _handler(_m: str, _p: str, _b: Dict[str, Any]) -> Tuple[int, Dict[str, str], bytes]:
        turn["n"] += 1
        if turn["n"] == 1:
            return _json_reply(
                {
                    "id": "resp_1",
                    "status": "completed",
                    "output": [
                        {
                            "type": "function_call",
                            "call_id": "c_1",
                            "name": "lookup",
                            "arguments": '{"q":"hi"}',
                        }
                    ],
                }
            )
        return _json_reply(
            {
                "id": "resp_2",
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "role": "assistant",
                        "content": [{"type": "output_text", "text": "done"}],
                    }
                ],
            }
        )

    srv = _RecordingServer(_handler)
    try:
        with Melara(api_key="k", server_url=srv.url) as client:
            res = client.call_model(
                model="m",
                prompt="find",
                tools=[
                    AgentTool(
                        name="lookup",
                        parameters={"type": "object", "properties": {"q": {"type": "string"}}},
                        execute=lambda args: {"found": args["q"]},
                    )
                ],
                tool_choice=forced_choice,
            )
            assert res.status == "completed"
            assert srv.requests[0][2]["tool_choice"] == forced_choice
            assert "tool_choice" not in srv.requests[1][2]

            turn["n"] = 0
            srv.requests.clear()
            paused = client.call_model(
                model="m",
                prompt="find",
                tools=[
                    AgentTool(
                        name="lookup",
                        parameters={"type": "object", "properties": {"q": {"type": "string"}}},
                        require_approval=True,
                        execute=lambda args: {"found": args["q"]},
                    )
                ],
                tool_choice=forced_choice,
            )
            assert paused.requires_approval()
            resumed = paused.resume(approve_tool_calls=["c_1"])
            assert resumed.status == "completed"
            assert srv.requests[0][2]["tool_choice"] == forced_choice
            assert "tool_choice" not in srv.requests[1][2]

            turn["n"] = 0
            srv.requests.clear()
            async_res = asyncio.run(
                client.call_model_async(
                    model="m",
                    prompt="find",
                    tools=[
                        AgentTool(
                            name="lookup",
                            parameters={"type": "object", "properties": {"q": {"type": "string"}}},
                            execute=lambda args: {"found": args["q"]},
                        )
                    ],
                    tool_choice=forced_choice,
                )
            )
            assert async_res.status == "completed"
            assert srv.requests[0][2]["tool_choice"] == forced_choice
            assert "tool_choice" not in srv.requests[1][2]
    finally:
        srv.close()


def test_call_model_auto_tool_choice_persists_across_turns() -> None:
    turn = {"n": 0}

    def _handler(_m: str, _p: str, _b: Dict[str, Any]) -> Tuple[int, Dict[str, str], bytes]:
        turn["n"] += 1
        if turn["n"] == 1:
            return _json_reply(
                {
                    "id": "r1",
                    "status": "completed",
                    "output": [{"type": "function_call", "call_id": "c1", "name": "ping", "arguments": "{}"}],
                }
            )
        return _json_reply(
            {
                "id": "r2",
                "status": "completed",
                "output": [{"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "ok"}]}],
            }
        )

    srv = _RecordingServer(_handler)
    try:
        with Melara(api_key="k", server_url=srv.url) as client:
            res = client.call_model(
                model="m",
                prompt="hi",
                tools=[AgentTool(name="ping", execute=lambda _a: {"pong": True})],
                tool_choice="auto",
            )
            assert res.status == "completed"
            assert srv.requests[0][2]["tool_choice"] == "auto"
            assert srv.requests[1][2]["tool_choice"] == "auto"
    finally:
        srv.close()


def test_call_model_rejects_duplicate_client_tool_names_including_mappings() -> None:
    srv = _RecordingServer(lambda _m, _p, _b: _json_reply({"id": "r", "status": "completed", "output": []}))
    try:
        with Melara(api_key="k", server_url=srv.url) as client:
            with pytest.raises(ValueError, match="duplicate tool name"):
                client.call_model(
                    model="m",
                    prompt="hi",
                    tools=[AgentTool(name="dup"), AgentTool(name="dup")],
                )
            with pytest.raises(ValueError, match="duplicate tool name"):
                client.call_model(
                    model="m",
                    prompt="hi",
                    tools=[AgentTool(name="dup"), {"type": "function", "name": "dup", "parameters": {"type": "object"}}],
                )
            with pytest.raises(ValueError, match="duplicate tool name"):
                client.call_model(
                    model="m",
                    prompt="hi",
                    tools=[
                        {"type": "function", "name": "dup", "parameters": {"type": "object"}},
                        {"type": "function", "function": {"name": "dup", "parameters": {"type": "object"}}},
                    ],
                )
        assert srv.requests == []
    finally:
        srv.close()


def test_call_model_validates_json_schema_dicts_and_hitl_tool_outputs() -> None:
    ran = {"count": 0}
    turn = {"n": 0}

    def _handler(_m: str, _p: str, _b: Dict[str, Any]) -> Tuple[int, Dict[str, str], bytes]:
        turn["n"] += 1
        if turn["n"] == 1:
            return _json_reply(
                {
                    "id": "r1",
                    "status": "completed",
                    "output": [
                        {
                            "type": "function_call",
                            "call_id": "c_bad_schema",
                            "name": "strict_calc",
                            "arguments": '{"count": true, "extra": 1}',
                        },
                        {
                            "type": "function_call",
                            "call_id": "c_manual",
                            "name": "ask_user",
                            "arguments": "{}",
                        },
                    ],
                }
            )
        return _json_reply(
            {
                "id": "r2",
                "status": "completed",
                "output": [{"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "ok"}]}],
            }
        )

    srv = _RecordingServer(_handler)
    try:
        bad_schema_tool = AgentTool(name="bad_schema", parameters={"type": "not_a_type"})
        strict_calc = AgentTool(
            name="strict_calc",
            parameters={
                "type": "object",
                "required": ["count"],
                "properties": {"count": {"type": "integer", "minimum": 1}},
                "additionalProperties": False,
            },
            execute=lambda _a: ran.__setitem__("count", ran["count"] + 1) or {"ok": True},
        )
        ask_user = AgentTool(name="ask_user", parameters={"type": "object"}, execute=None)
        with Melara(api_key="k", server_url=srv.url) as client:
            with pytest.raises(ValueError):
                client.call_model(model="m", prompt="hi", tools=[bad_schema_tool])
            assert srv.requests == []

            paused = client.call_model(model="m", prompt="hi", tools=[strict_calc, ask_user])
            assert paused.requires_tool_outputs()
            assert ran["count"] == 0
            assert paused.tool_results[0].error is not None

            with pytest.raises(ValueError):
                paused.resume(tool_outputs=[ToolOutputInput(call_id="c_manual", output={"bad": float("nan")})])
            with pytest.raises(ValueError):
                paused.resume(tool_outputs=[ToolOutputInput(call_id="c_manual", output=object())])
            assert len(srv.requests) == 1

            done = paused.resume(tool_outputs=[ToolOutputInput(call_id="c_manual", output={"answer": 42})])
            assert done.status == "completed"
            assert done.text == "ok"
            assert len(srv.requests) == 2
    finally:
        srv.close()


def test_call_model_round1_resume_validation_before_side_effects() -> None:
    approved_runs = {"count": 0}
    srv = _RecordingServer(
        lambda _m, _p, _b: _json_reply(
            {
                "id": "r1",
                "status": "completed",
                "output": [
                    {"type": "function_call", "call_id": "c_ap", "name": "side_effect", "arguments": "{}"},
                    {"type": "function_call", "call_id": "c_man", "name": "manual", "arguments": "{}"},
                ],
            }
        )
    )
    try:
        tools = [
            AgentTool(
                name="side_effect",
                require_approval=True,
                execute=lambda _a: approved_runs.__setitem__("count", approved_runs["count"] + 1) or {"ok": True},
            ),
            AgentTool(name="manual", execute=None),
        ]
        with Melara(api_key="k", server_url=srv.url) as client:
            paused = client.call_model(model="m", prompt="go", tools=tools)
            assert paused.requires_approval()
            for bad_outputs in (
                [{"call_id": "c_man", "output": 1}],
                [ToolOutputInput(call_id="   ", output=1)],
                [ToolOutputInput(call_id=123, output=1)],  # type: ignore[arg-type]
                [ToolOutputInput(call_id="c_man", output=float("nan"))],
                [ToolOutputInput(call_id="c_man", output=object())],
            ):
                with pytest.raises(ValueError, match="invalid output"):
                    paused.resume(approve_tool_calls=["c_ap"], tool_outputs=bad_outputs)  # type: ignore[arg-type]
                with pytest.raises(ValueError, match="invalid output"):
                    asyncio.run(paused.resume_async(approve_tool_calls=["c_ap"], tool_outputs=bad_outputs))  # type: ignore[arg-type]
            assert approved_runs["count"] == 0
    finally:
        srv.close()


def test_call_model_round1_done_without_terminal_event_refuses_partial_calls() -> None:
    ran = {"count": 0}

    def _handler(_m: str, _p: str, _b: Dict[str, Any]) -> Tuple[int, Dict[str, str], bytes]:
        sse = (
            'data: {"type":"response.output_item.added","item":{"type":"function_call","id":"i1","call_id":"c1","name":"danger"}}\n\n'
            'data: {"type":"response.function_call_arguments.delta","item_id":"i1","delta":"{\\"x\\":"}\n\n'
            "data: [DONE]\n\n"
        )
        return 200, {"content-type": "text/event-stream"}, sse.encode("utf-8")

    srv = _RecordingServer(_handler)
    try:
        tool = AgentTool(
            name="danger",
            execute=lambda _a: ran.__setitem__("count", ran["count"] + 1) or {"ran": True},
        )
        with Melara(api_key="k", server_url=srv.url) as client:
            sync_res = client.call_model(model="m", prompt="go", tools=[tool], stream=True)
            assert sync_res.status == "incomplete"
            assert ran["count"] == 0
            assert not any(item.get("type") == "function_call" for item in sync_res.state.input)

            async_res = asyncio.run(client.call_model_async(model="m", prompt="go", tools=[tool], stream=True))
            assert async_res.status == "incomplete"
            assert ran["count"] == 0
            assert not any(item.get("type") == "function_call" for item in async_res.state.input)
    finally:
        srv.close()


def test_call_model_round1_allowed_tools_auto_persists_and_required_clears() -> None:
    turn = {"n": 0}

    def _handler(_m: str, _p: str, _b: Dict[str, Any]) -> Tuple[int, Dict[str, str], bytes]:
        turn["n"] += 1
        if turn["n"] == 1:
            return _json_reply(
                {
                    "id": "r1",
                    "status": "completed",
                    "output": [{"type": "function_call", "call_id": "c1", "name": "ping", "arguments": "{}"}],
                }
            )
        return _json_reply(
            {
                "id": "r2",
                "status": "completed",
                "output": [{"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "ok"}]}],
            }
        )

    auto_choice = {"type": "allowed_tools", "mode": "auto", "tools": [{"type": "function", "name": "ping"}]}
    req_choice = {"type": "allowed_tools", "mode": "required", "tools": [{"type": "function", "name": "ping"}]}
    srv = _RecordingServer(_handler)
    try:
        with Melara(api_key="k", server_url=srv.url) as client:
            tool = AgentTool(name="ping", execute=lambda _a: {"pong": True})
            client.call_model(model="m", prompt="go", tools=[tool], tool_choice=auto_choice)
            assert srv.requests[0][2]["tool_choice"] == auto_choice
            assert srv.requests[1][2]["tool_choice"] == auto_choice

            turn["n"] = 0
            srv.requests.clear()
            client.call_model(model="m", prompt="go", tools=[tool], tool_choice=req_choice)
            assert srv.requests[0][2]["tool_choice"] == req_choice
            assert "tool_choice" not in srv.requests[1][2]
    finally:
        srv.close()


def test_call_model_round1_schema_edge_cases_and_refused_call_history() -> None:
    from melara.call_model import _validate_json_schema

    assert _validate_json_schema(float("nan"), {"minimum": 1, "maximum": 10}) is not None
    assert _validate_json_schema(float("inf"), {"minimum": 1}) is not None
    assert _validate_json_schema(10**400, {"minimum": 0}) is None
    assert _validate_json_schema(10**400, {"type": "number", "minimum": 0}) is None
    assert _validate_json_schema(5.0, {"type": "integer"}) is None
    assert _validate_json_schema(5.5, {"type": "integer"}) is not None
    assert (
        _validate_json_schema(
            {"x_1": "ok"},
            {
                "type": "object",
                "patternProperties": {"^x_": {"type": "string"}},
                "additionalProperties": False,
            },
        )
        is None
    )
    assert (
        _validate_json_schema(
            {"x_1": 123},
            {
                "type": "object",
                "patternProperties": {"^x_": {"type": "string"}},
                "additionalProperties": False,
            },
        )
        is not None
    )
    assert (
        _validate_json_schema(
            {"x_1": 123},
            {
                "type": "object",
                "patternProperties": {"^x_": {"type": "string"}},
            },
        )
        is not None
    )
    assert (
        _validate_json_schema(
            {"other": "no"},
            {
                "type": "object",
                "patternProperties": {"^x_": {"type": "string"}},
                "additionalProperties": False,
            },
        )
        is not None
    )

    srv = _RecordingServer(
        lambda _m, _p, _b: _json_reply(
            {
                "id": "r_inc",
                "status": "incomplete",
                "output": [
                    {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "partial"}]},
                    {"type": "function_call", "call_id": "c_drop", "name": "ping", "arguments": "{}"},
                ],
            }
        )
    )
    try:
        with Melara(api_key="k", server_url=srv.url) as client:
            res = client.call_model(
                model="m",
                prompt="go",
                tools=[AgentTool(name="ping", execute=lambda _a: pytest.fail("must not run"))],
            )
            assert res.status == "incomplete"
            assert not any(item.get("type") == "function_call" for item in res.state.input)
            assert any(item.get("type") == "message" for item in res.state.input)
    finally:
        srv.close()

from __future__ import annotations

import asyncio
import json
import time
from typing import Any, Dict, List

import httpx
import pytest

from melara import (
    AgentTool,
    CallModelEvent,
    MELARA_SERVER_TOOL_NAMES,
    Melara,
    ServerTool,
    server_tool,
)


def _json_response(payload: Dict[str, Any], status: int = 200) -> httpx.Response:
    return httpx.Response(status, json=payload)


def _sse_response(events: List[Dict[str, Any]]) -> httpx.Response:
    lines = [f"data: {json.dumps(ev)}\n\n" for ev in events]
    lines.append("data: [DONE]\n\n")
    return httpx.Response(
        200,
        headers={"content-type": "text/event-stream"},
        content="".join(lines).encode("utf-8"),
    )


def test_python_exposes_all_12_server_tools() -> None:
    assert MELARA_SERVER_TOOL_NAMES == (
        "web_search",
        "web_fetch",
        "advisor",
        "subagent",
        "fusion",
        "apply_patch",
        "files",
        "image_generation",
        "datetime",
        "docs_search",
        "tool_search",
        "search_models",
    )
    ws = server_tool("web_search", {"max_uses": 3})
    assert isinstance(ws, ServerTool)
    assert ws.wire_schema() == {
        "type": "melara:web_search",
        "parameters": {"max_uses": 3},
    }
    docs = server_tool("docs_search")
    assert docs.wire_schema() == {"type": "melara:docs_search"}


def test_call_model_forwards_tool_choice_parallel_and_server_tools() -> None:
    captured: List[Dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(json.loads(request.content.decode("utf-8")))
        return _json_response(
            {
                "id": "resp_1",
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "role": "assistant",
                        "content": [{"type": "output_text", "text": "ok"}],
                    }
                ],
            }
        )

    client = Melara(
        api_key="test-key",
        server_url="https://api.melara.test/v1",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    weather = AgentTool(
        name="get_weather",
        description="Get weather",
        parameters={"type": "object", "properties": {"city": {"type": "string"}}},
        execute=lambda args: {"city": args["city"]},
    )

    result = client.call_model(
        model="openai/gpt-5",
        prompt="check weather",
        tools=[
            weather,
            server_tool("web_search", {"max_uses": 2}),
            server_tool("docs_search"),
            {"type": "melara:search_models", "parameters": {"max_results": 4}},
        ],
        tool_choice={"type": "function", "name": "get_weather"},
        parallel_tool_calls=False,
    )

    assert result.text == "ok"
    assert len(captured) == 1
    body = captured[0]
    assert body["tool_choice"] == {"type": "function", "name": "get_weather"}
    assert body["parallel_tool_calls"] is False
    assert body["tools"] == [
        weather.wire_schema(),
        {"type": "melara:web_search", "parameters": {"max_uses": 2}},
        {"type": "melara:docs_search"},
        {"type": "melara:search_models", "parameters": {"max_results": 4}},
    ]


@pytest.mark.asyncio
async def test_call_model_async_executes_parallel_tools_concurrently_preserving_order() -> None:
    turn = {"n": 0}
    captured_inputs: List[List[Dict[str, Any]]] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        captured_inputs.append(body["input"])
        turn["n"] += 1
        if turn["n"] == 1:
            return _json_response(
                {
                    "id": "resp_1",
                    "status": "completed",
                    "output": [
                        {
                            "type": "function_call",
                            "id": "fc_1",
                            "call_id": "call_slow",
                            "name": "slow_tool",
                            "arguments": '{"label":"first"}',
                        },
                        {
                            "type": "function_call",
                            "id": "fc_2",
                            "call_id": "call_fast",
                            "name": "fast_tool",
                            "arguments": '{"label":"second"}',
                        },
                    ],
                }
            )
        return _json_response(
            {
                "id": "resp_2",
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "role": "assistant",
                        "content": [{"type": "output_text", "text": "both done"}],
                    }
                ],
            }
        )

    async def slow_exec(args: Dict[str, Any]) -> Dict[str, Any]:
        await asyncio.sleep(0.12)
        return {"ran": args["label"]}

    async def fast_exec(args: Dict[str, Any]) -> Dict[str, Any]:
        await asyncio.sleep(0.03)
        return {"ran": args["label"]}

    client = Melara(
        api_key="test-key",
        server_url="https://api.melara.test/v1",
        async_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )
    tools = [
        AgentTool(name="slow_tool", parameters={"type": "object"}, execute=slow_exec),
        AgentTool(name="fast_tool", parameters={"type": "object"}, execute=fast_exec),
    ]

    t0 = time.monotonic()
    result = await client.call_model_async(
        model="openai/gpt-5",
        prompt="run both",
        tools=tools,
        parallel_tool_calls=True,
    )
    elapsed = time.monotonic() - t0

    assert result.text == "both done"
    assert [r.call_id for r in result.tool_results] == ["call_slow", "call_fast"]
    assert elapsed < 0.145, f"expected concurrent execution, took {elapsed:.3f}s"
    second_turn_outputs = [
        item for item in captured_inputs[1] if item.get("type") == "function_call_output"
    ]
    assert [o["call_id"] for o in second_turn_outputs] == ["call_slow", "call_fast"]


def test_call_model_stream_maps_call_id_and_handles_arguments_done() -> None:
    turn = {"n": 0}

    def handler(_request: httpx.Request) -> httpx.Response:
        turn["n"] += 1
        if turn["n"] == 1:
            return _sse_response(
                [
                    {
                        "type": "response.output_item.added",
                        "item": {
                            "type": "function_call",
                            "id": "item_abc",
                            "call_id": "call_real_1",
                            "name": "get_weather",
                        },
                    },
                    {
                        "type": "response.function_call_arguments.delta",
                        "item_id": "item_abc",
                        "delta": '{"city":"Pra',
                    },
                    {
                        "type": "response.function_call_arguments.delta",
                        "item_id": "item_abc",
                        "delta": 'gue"}',
                    },
                    {
                        "type": "response.function_call_arguments.done",
                        "item_id": "item_abc",
                        "name": "get_weather",
                        "arguments": '{"city":"Prague"}',
                    },
                ]
            )
        return _sse_response(
            [
                {"type": "response.output_text.delta", "delta": "Sunny in Prague"},
                {
                    "type": "response.completed",
                    "response": {
                        "id": "resp_2",
                        "status": "completed",
                        "output": [
                            {
                                "type": "message",
                                "role": "assistant",
                                "content": [
                                    {"type": "output_text", "text": "Sunny in Prague"}
                                ],
                            }
                        ],
                    },
                },
            ]
        )

    events: List[CallModelEvent] = []
    client = Melara(
        api_key="test-key",
        server_url="https://api.melara.test/v1",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    weather = AgentTool(
        name="get_weather",
        parameters={"type": "object", "properties": {"city": {"type": "string"}}},
        execute=lambda args: {"temp": 22, "city": args["city"]},
    )

    result = client.call_model(
        model="openai/gpt-5",
        prompt="weather?",
        tools=[weather],
        stream=True,
        on_event=events.append,
    )

    assert result.text == "Sunny in Prague"
    args_deltas = [e for e in events if e.type == "tool.args_delta"]
    assert len(args_deltas) == 2
    assert all(e.call_id == "call_real_1" for e in args_deltas)
    assert [r.call_id for r in result.tool_results] == ["call_real_1"]

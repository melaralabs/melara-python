from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Union

import httpx

from melara.locales import en as messages
from melara.sdk import Melara

StepHandler = Callable[[httpx.Request], httpx.Response]


@dataclass
class RecordedRequest:
    method: str
    url: str
    headers: Dict[str, str]
    body: bytes

    def json(self) -> Any:
        return json.loads(self.body.decode("utf-8"))


def json_step(status_code: int, payload: Any, headers: Optional[Mapping[str, str]] = None) -> StepHandler:
    def _handle(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, json=payload, headers=headers)

    return _handle


def error_step(status_code: int, code: Union[int, str], message: str) -> StepHandler:
    return json_step(status_code, {"error": {"code": code, "message": message}})


def no_credits_step() -> StepHandler:
    return error_step(402, "no_credits", messages.TESTING_NO_CREDITS)


def guardrail_blocked_step(guardrail: str) -> StepHandler:
    return error_step(
        403,
        "guardrail_blocked",
        messages.TESTING_GUARDRAIL_BLOCKED.format(guardrail=guardrail),
    )


def responses_text_step(
    *,
    response_id: str = "resp_test_1",
    model: str = "test-model",
    text: str,
    reasoning: Optional[str] = None,
    stream: bool = False,
) -> StepHandler:
    output: List[Dict[str, Any]] = []
    if reasoning:
        output.append({"type": "reasoning", "id": f"rs_{response_id}", "summary": [{"type": "summary_text", "text": reasoning}]})
    output.append(
        {
            "type": "message",
            "id": f"msg_{response_id}",
            "role": "assistant",
            "status": "completed",
            "content": [{"type": "output_text", "text": text, "annotations": []}],
        }
    )
    resp = {
        "id": response_id,
        "object": "response",
        "status": "completed",
        "model": model,
        "output": output,
        "usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
    }
    if not stream:
        return json_step(200, resp)

    def _handle(_request: httpx.Request) -> httpx.Response:
        frames: List[str] = []
        if reasoning:
            frames.append(f"data: {json.dumps({'type': 'response.reasoning_summary_text.delta', 'delta': reasoning})}\n\n")
        frames.append(f"data: {json.dumps({'type': 'response.output_text.delta', 'delta': text})}\n\n")
        frames.append(f"data: {json.dumps({'type': 'response.completed', 'response': resp})}\n\n")
        frames.append("data: [DONE]\n\n")
        return httpx.Response(200, headers={"content-type": "text/event-stream"}, content="".join(frames).encode("utf-8"))

    return _handle


def responses_tool_calls_step(
    *,
    response_id: str = "resp_tools_1",
    model: str = "test-model",
    calls: Sequence[Mapping[str, str]],
    stream: bool = False,
) -> StepHandler:
    output = [
        {
            "type": "function_call",
            "id": f"fc_{c['call_id']}",
            "call_id": c["call_id"],
            "name": c["name"],
            "arguments": c["arguments"],
            "status": "completed",
        }
        for c in calls
    ]
    resp = {
        "id": response_id,
        "object": "response",
        "status": "completed",
        "model": model,
        "output": output,
        "usage": {"input_tokens": 12, "output_tokens": 8, "total_tokens": 20},
    }
    if not stream:
        return json_step(200, resp)

    def _handle(_request: httpx.Request) -> httpx.Response:
        frames = [
            f"data: {json.dumps({'type': 'response.function_call_arguments.delta', 'item_id': c['call_id'], 'delta': c['arguments']})}\n\n"
            for c in calls
        ]
        frames.append(f"data: {json.dumps({'type': 'response.completed', 'response': resp})}\n\n")
        frames.append("data: [DONE]\n\n")
        return httpx.Response(200, headers={"content-type": "text/event-stream"}, content="".join(frames).encode("utf-8"))

    return _handle


class ScriptedMelara:
    def __init__(self, steps: Sequence[StepHandler], *, base_url: str = "https://melara.test/v1", api_key: str = "melara-test-key"):
        self._steps = list(steps)
        self._index = 0
        self.requests: List[RecordedRequest] = []
        self.base_url = base_url
        self.api_key = api_key

    def _dispatch(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(
            RecordedRequest(
                method=request.method,
                url=str(request.url),
                headers=dict(request.headers.items()),
                body=request.content,
            )
        )
        if self._index >= len(self._steps):
            return httpx.Response(500, json={"error": {"code": 500, "message": messages.TESTING_UNEXPECTED_REQUEST}})
        handler = self._steps[self._index]
        self._index += 1
        return handler(request)

    def client(self, **kwargs: Any) -> Melara:
        transport = httpx.MockTransport(self._dispatch)
        return Melara(
            api_key=kwargs.pop("api_key", self.api_key),
            server_url=kwargs.pop("server_url", self.base_url),
            client=httpx.Client(transport=transport),
            async_client=httpx.AsyncClient(transport=transport),
            **kwargs,
        )

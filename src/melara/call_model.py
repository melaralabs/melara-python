from __future__ import annotations

import asyncio
import copy
import inspect
import json
from dataclasses import dataclass, field, fields as dataclass_fields, is_dataclass
from typing import (
    Any,
    AsyncGenerator,
    Callable,
    Dict,
    Generator,
    List,
    Literal,
    Mapping,
    Optional,
    Sequence,
    Union,
)

from pydantic import BaseModel as PydanticBaseModel, ValidationError

from melara import components, errors, utils
from melara._hooks import HookContext
from melara.locales import en as messages
from melara.types import OptionalNullable, UNSET
from melara.utils import eventstreaming, get_security_from_env
from melara.utils.error_mapping import build_http_status_error, build_inline_stream_error

ConversationStatus = Literal[
    "completed",
    "awaiting_approval",
    "awaiting_tool_output",
    "stopped",
    "incomplete",
    "failed",
]


@dataclass
class PendingToolCall:
    call_id: str
    name: str
    arguments: str
    parsed: Any = None


@dataclass
class ToolOutputInput:
    call_id: str
    output: Any = None
    error: Optional[str] = None


@dataclass
class ExecutedToolResult:
    call_id: str
    name: str
    output: str
    preliminary_events: List[Any] = field(default_factory=list)
    rejected: bool = False
    error: Optional[str] = None


def _json_safe_value(value: Any) -> Any:
    if isinstance(value, PydanticBaseModel):
        return value.model_dump(mode="json")
    if is_dataclass(value) and not isinstance(value, type):
        return {f.name: _json_safe_value(getattr(value, f.name)) for f in dataclass_fields(value)}
    if isinstance(value, Mapping):
        return {str(k): _json_safe_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe_value(item) for item in value]
    return value


@dataclass
class ConversationState:
    model: str
    input: List[Dict[str, Any]] = field(default_factory=list)
    pending_approvals: List[PendingToolCall] = field(default_factory=list)
    pending_tool_outputs: List[PendingToolCall] = field(default_factory=list)
    unsent_outputs: List[ExecutedToolResult] = field(default_factory=list)
    turn_count: int = 0
    status: ConversationStatus = "completed"

    def to_dict(self) -> Dict[str, Any]:
        return _json_safe_value(self)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ConversationState":
        return cls(
            model=str(data.get("model", "")),
            input=[dict(item) for item in data.get("input", [])],
            pending_approvals=[
                PendingToolCall(**item) if isinstance(item, Mapping) else item
                for item in data.get("pending_approvals", [])
            ],
            pending_tool_outputs=[
                PendingToolCall(**item) if isinstance(item, Mapping) else item
                for item in data.get("pending_tool_outputs", [])
            ],
            unsent_outputs=[
                ExecutedToolResult(**item) if isinstance(item, Mapping) else item
                for item in data.get("unsent_outputs", [])
            ],
            turn_count=int(data.get("turn_count", 0)),
            status=data.get("status", "completed"),
        )


@dataclass
class CallModelEvent:
    type: str
    turn: int
    delta: Optional[str] = None
    call_id: Optional[str] = None
    tool_name: Optional[str] = None
    payload: Any = None
    pending: Optional[PendingToolCall] = None


@dataclass
class StopContext:
    turns: int
    total_tokens: int
    last_status: str
    tool_results: List[ExecutedToolResult]


StopCondition = Callable[[StopContext], bool]


def step_count_is(max_steps: int) -> StopCondition:
    return lambda sc: max_steps > 0 and sc.turns >= max_steps


def has_tool_call(tool_name: str) -> StopCondition:
    return lambda sc: any(r.name == tool_name for r in sc.tool_results)


def max_tokens_used(limit: int) -> StopCondition:
    return lambda sc: limit > 0 and sc.total_tokens >= limit


def finish_reason_is(status: str) -> StopCondition:
    return lambda sc: sc.last_status == status


@dataclass
class AgentTool:
    name: str
    description: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    input_model: Optional[type[PydanticBaseModel]] = None
    strict: Optional[bool] = None
    require_approval: Union[bool, Callable[[PendingToolCall], Any]] = False
    execute: Optional[Callable[..., Any]] = None

    def wire_schema(self) -> Dict[str, Any]:
        params = self.parameters
        if params is None and self.input_model is not None:
            params = self.input_model.model_json_schema()
        if params is None:
            params = {"type": "object", "properties": {}}
        definition: Dict[str, Any] = {
            "type": "function",
            "name": self.name,
            "parameters": params,
        }
        if self.description:
            definition["description"] = self.description
        if self.strict is not None:
            definition["strict"] = self.strict
        return definition


@dataclass
class CallModelResult:
    status: ConversationStatus
    text: str
    reasoning: str
    response: Optional[Dict[str, Any]]
    pending_approvals: List[PendingToolCall]
    pending_tool_outputs: List[PendingToolCall]
    tool_results: List[ExecutedToolResult]
    turns: int
    total_tokens: int
    state: ConversationState
    _sdk: Any = field(default=None, repr=False)
    _kwargs: Dict[str, Any] = field(default_factory=dict, repr=False)

    def requires_approval(self) -> bool:
        return self.status == "awaiting_approval" and len(self.pending_approvals) > 0

    def requires_tool_outputs(self) -> bool:
        return self.status == "awaiting_tool_output" and len(self.pending_tool_outputs) > 0

    def resume(
        self,
        *,
        approve_tool_calls: Optional[Sequence[str]] = None,
        reject_tool_calls: Optional[Union[Sequence[str], Mapping[str, str]]] = None,
        tool_outputs: Optional[Sequence[ToolOutputInput]] = None,
    ) -> "CallModelResult":
        if self._sdk is None:
            raise RuntimeError(messages.CALL_MODEL_NO_SDK)
        kwargs = dict(self._kwargs)
        kwargs["prompt"] = None
        kwargs["input"] = None
        kwargs["state"] = copy.deepcopy(self.state)
        kwargs["approve_tool_calls"] = approve_tool_calls
        kwargs["reject_tool_calls"] = reject_tool_calls
        kwargs["tool_outputs"] = tool_outputs
        return run_call_model(self._sdk, **kwargs)

    async def resume_async(
        self,
        *,
        approve_tool_calls: Optional[Sequence[str]] = None,
        reject_tool_calls: Optional[Union[Sequence[str], Mapping[str, str]]] = None,
        tool_outputs: Optional[Sequence[ToolOutputInput]] = None,
    ) -> "CallModelResult":
        if self._sdk is None:
            raise RuntimeError(messages.CALL_MODEL_NO_SDK)
        kwargs = dict(self._kwargs)
        kwargs["prompt"] = None
        kwargs["input"] = None
        kwargs["state"] = copy.deepcopy(self.state)
        kwargs["approve_tool_calls"] = approve_tool_calls
        kwargs["reject_tool_calls"] = reject_tool_calls
        kwargs["tool_outputs"] = tool_outputs
        return await run_call_model_async(self._sdk, **kwargs)


def _encode_value(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, str):
        return value
    if isinstance(value, PydanticBaseModel):
        return value.model_dump_json()
    return json.dumps(value)


def _output_item(result: ExecutedToolResult) -> Dict[str, Any]:
    return {
        "type": "function_call_output",
        "call_id": result.call_id,
        "output": result.output,
    }


def _normalize_rejections(
    reject_tool_calls: Optional[Union[Sequence[str], Mapping[str, str]]]
) -> Dict[str, str]:
    if not reject_tool_calls:
        return {}
    if isinstance(reject_tool_calls, Mapping):
        return {str(k): str(v) for k, v in reject_tool_calls.items()}
    return {str(call_id): "" for call_id in reject_tool_calls}


def _extract_output_items(resp: Mapping[str, Any]) -> List[Dict[str, Any]]:
    raw = resp.get("output")
    if not isinstance(raw, list):
        return []
    return [dict(item) for item in raw if isinstance(item, Mapping)]


def _extract_function_calls(items: Sequence[Mapping[str, Any]]) -> List[PendingToolCall]:
    calls: List[PendingToolCall] = []
    for item in items:
        if item.get("type") != "function_call":
            continue
        call_id = str(item.get("call_id") or item.get("id") or "")
        name = str(item.get("name") or "")
        raw_args = item.get("arguments")
        args_str = raw_args if isinstance(raw_args, str) else json.dumps(raw_args or {})
        calls.append(PendingToolCall(call_id=call_id, name=name, arguments=args_str))
    return calls


def _extract_text_and_reasoning(resp: Mapping[str, Any]) -> tuple[str, str]:
    text_parts: List[str] = []
    reasoning_parts: List[str] = []
    for item in _extract_output_items(resp):
        item_type = item.get("type")
        if item_type == "message":
            content = item.get("content")
            if isinstance(content, list):
                for part in content:
                    if isinstance(part, Mapping) and part.get("type") in ("output_text", "text"):
                        txt = part.get("text")
                        if isinstance(txt, str):
                            text_parts.append(txt)
        elif item_type == "reasoning":
            for key in ("summary", "content"):
                entries = item.get(key)
                if isinstance(entries, list):
                    for part in entries:
                        if isinstance(part, Mapping) and isinstance(part.get("text"), str):
                            reasoning_parts.append(part["text"])
    if not text_parts and isinstance(resp.get("output_text"), str):
        text_parts.append(resp["output_text"])
    return "".join(text_parts), "".join(reasoning_parts)


def _extract_total_tokens(resp: Mapping[str, Any]) -> int:
    usage = resp.get("usage")
    if not isinstance(usage, Mapping):
        return 0
    total = usage.get("total_tokens")
    if isinstance(total, int) and not isinstance(total, bool):
        return total
    in_tok = usage.get("input_tokens")
    out_tok = usage.get("output_tokens")
    acc = 0
    if isinstance(in_tok, int) and not isinstance(in_tok, bool):
        acc += in_tok
    if isinstance(out_tok, int) and not isinstance(out_tok, bool):
        acc += out_tok
    return acc


def _parse_and_validate_args(tool: AgentTool, raw: str) -> tuple[Any, Optional[str]]:
    trimmed = raw.strip()
    if not trimmed:
        parsed: Any = {}
    else:
        try:
            parsed = json.loads(trimmed)
        except ValueError:
            return None, messages.CALL_MODEL_TOOL_INVALID_ARGS.format(
                name=tool.name, reason=messages.CALL_MODEL_MALFORMED_JSON
            )
    if tool.input_model is not None:
        try:
            validated = tool.input_model.model_validate(parsed)
            return validated, None
        except ValidationError as exc:
            return None, messages.CALL_MODEL_TOOL_INVALID_ARGS.format(name=tool.name, reason=str(exc))
    return parsed, None


def _check_cancelled(cancel_event: Any) -> None:
    if cancel_event is not None and callable(getattr(cancel_event, "is_set", None)):
        if cancel_event.is_set():
            raise asyncio.CancelledError(messages.CALL_MODEL_CANCELLED)


def _prepare_request(
    sdk: Any,
    wire_body: Dict[str, Any],
    *,
    is_async: bool,
    use_stream: bool,
    retries: OptionalNullable[utils.RetryConfig],
    server_url: Optional[str],
    timeout_ms: Optional[int],
    http_headers: Optional[Mapping[str, str]],
) -> Dict[str, Any]:
    base_url = server_url if server_url is not None else sdk._get_url(None, None)
    effective_timeout = timeout_ms if timeout_ms is not None else sdk.sdk_configuration.timeout_ms
    merged_headers: Dict[str, str] = {}
    caller = http_headers or {}
    lower_caller = {k.lower() for k in caller}
    if sdk.sdk_configuration.globals.app_name and not ({"x-melara-app-name", "x-title"} & lower_caller):
        merged_headers["X-Melara-App-Name"] = sdk.sdk_configuration.globals.app_name
    if sdk.sdk_configuration.globals.app_url and not ({"x-melara-app-url", "http-referer"} & lower_caller):
        merged_headers["X-Melara-App-Url"] = sdk.sdk_configuration.globals.app_url
    merged_headers.update(caller)

    serialized = utils.SerializedRequestBody(
        "application/json", content=json.dumps(wire_body, allow_nan=False)
    )
    build = sdk._build_request_async if is_async else sdk._build_request
    req = build(
        method="POST",
        path="/responses",
        base_url=base_url,
        url_variables=None,
        request=None,
        request_body_required=True,
        request_has_path_params=False,
        request_has_query_params=False,
        user_agent_header="user-agent",
        accept_header_value="text/event-stream, application/json" if use_stream else "application/json",
        http_headers=merged_headers or None,
        security=sdk.sdk_configuration.security,
        get_serialized_body=lambda: serialized,
        timeout_ms=effective_timeout,
    )
    eff_retries = retries
    if eff_retries == UNSET:
        if sdk.sdk_configuration.retry_config is not UNSET:
            eff_retries = sdk.sdk_configuration.retry_config
        else:
            eff_retries = utils.DEFAULT_RETRY_CONFIG
    retry_config = (
        (eff_retries, utils.RETRY_STATUS_CODES)
        if isinstance(eff_retries, utils.RetryConfig)
        else None
    )
    return {
        "hook_ctx": HookContext(
            config=sdk.sdk_configuration,
            base_url=base_url or "",
            operation_id="callModel",
            oauth2_scopes=None,
            security_source=get_security_from_env(
                sdk.sdk_configuration.security, components.Security
            ),
            tags=["Responses"],
            extensions=None,
        ),
        "request": req,
        "is_error_status_code": lambda c: utils.match_status_codes(["4XX", "5XX"], c),
        "stream": use_stream,
        "retry_config": retry_config,
    }


def _decode_sse_frame(raw: str) -> Dict[str, Any]:
    wrapper = json.loads(raw)
    data = wrapper.get("data")
    return data if isinstance(data, dict) else {}


def _execute_tool_sync(
    tool: AgentTool,
    call: PendingToolCall,
    parsed_arg: Any,
    turn: int,
    emit: Callable[[CallModelEvent], None],
) -> ExecutedToolResult:
    assert tool.execute is not None
    prelim: List[Any] = []
    try:
        out = tool.execute(parsed_arg)
        if inspect.isgenerator(out):
            gen: Generator[Any, None, None] = out
            final_val: Any = None
            has_final = False
            for chunk in gen:
                if has_final:
                    prelim.append(final_val)
                    emit(
                        CallModelEvent(
                            type="tool.preliminary_result",
                            turn=turn,
                            call_id=call.call_id,
                            tool_name=call.name,
                            payload=final_val,
                        )
                    )
                final_val = chunk
                has_final = True
            result_val = final_val if has_final else None
        else:
            result_val = out
        res = ExecutedToolResult(
            call_id=call.call_id,
            name=call.name,
            output=_encode_value(result_val),
            preliminary_events=prelim,
        )
    except Exception as exc:
        res = ExecutedToolResult(
            call_id=call.call_id,
            name=call.name,
            output=_encode_value({"error": str(exc)}),
            preliminary_events=prelim,
            error=str(exc),
        )
    emit(
        CallModelEvent(
            type="tool.result",
            turn=turn,
            call_id=call.call_id,
            tool_name=call.name,
            payload=res,
        )
    )
    return res


async def _execute_tool_async(
    tool: AgentTool,
    call: PendingToolCall,
    parsed_arg: Any,
    turn: int,
    emit: Callable[[CallModelEvent], Any],
) -> ExecutedToolResult:
    assert tool.execute is not None
    prelim: List[Any] = []
    try:
        out = tool.execute(parsed_arg)
        if inspect.isasyncgen(out):
            agen: AsyncGenerator[Any, None] = out
            final_val: Any = None
            has_final = False
            async for chunk in agen:
                if has_final:
                    prelim.append(final_val)
                    ev = emit(
                        CallModelEvent(
                            type="tool.preliminary_result",
                            turn=turn,
                            call_id=call.call_id,
                            tool_name=call.name,
                            payload=final_val,
                        )
                    )
                    if inspect.isawaitable(ev):
                        await ev
                final_val = chunk
                has_final = True
            result_val = final_val if has_final else None
        elif inspect.isgenerator(out):
            final_val = None
            has_final = False
            for chunk in out:
                if has_final:
                    prelim.append(final_val)
                    ev = emit(
                        CallModelEvent(
                            type="tool.preliminary_result",
                            turn=turn,
                            call_id=call.call_id,
                            tool_name=call.name,
                            payload=final_val,
                        )
                    )
                    if inspect.isawaitable(ev):
                        await ev
                final_val = chunk
                has_final = True
            result_val = final_val if has_final else None
        elif inspect.isawaitable(out):
            result_val = await out
        else:
            result_val = out
        res = ExecutedToolResult(
            call_id=call.call_id,
            name=call.name,
            output=_encode_value(result_val),
            preliminary_events=prelim,
        )
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        res = ExecutedToolResult(
            call_id=call.call_id,
            name=call.name,
            output=_encode_value({"error": str(exc)}),
            preliminary_events=prelim,
            error=str(exc),
        )
    ev = emit(
        CallModelEvent(
            type="tool.result",
            turn=turn,
            call_id=call.call_id,
            tool_name=call.name,
            payload=res,
        )
    )
    if inspect.isawaitable(ev):
        await ev
    return res


def _init_tools_and_state(
    *,
    model: Optional[str],
    prompt: Optional[str],
    input_items: Optional[Union[str, Sequence[Mapping[str, Any]]]],
    tools: Optional[Sequence[AgentTool]],
    state: Optional[ConversationState],
) -> tuple[Dict[str, AgentTool], List[Dict[str, Any]], ConversationState]:
    resolved_model = (model or (state.model if state is not None else "") or "").strip()
    if not resolved_model:
        raise ValueError(messages.CALL_MODEL_MISSING_MODEL)

    tool_map: Dict[str, AgentTool] = {}
    wire_tools: List[Dict[str, Any]] = []
    for tool in tools or ():
        if tool.name in tool_map:
            raise ValueError(messages.CALL_MODEL_DUPLICATE_TOOL.format(name=tool.name))
        tool_map[tool.name] = tool
        wire_tools.append(tool.wire_schema())

    new_items: List[Dict[str, Any]] = []
    if isinstance(input_items, str):
        if input_items:
            new_items.append({"role": "user", "content": input_items})
    elif input_items is not None:
        new_items.extend(dict(item) for item in input_items)
    if prompt:
        new_items.append({"role": "user", "content": prompt})

    if state is None:
        working = ConversationState(model=resolved_model, input=new_items, status="completed")
    else:
        working = copy.deepcopy(state)
        if not working.model:
            working.model = resolved_model
        if not working.pending_approvals and not working.pending_tool_outputs and new_items:
            working.input.extend(new_items)
    return tool_map, wire_tools, working


def _build_wire_body(
    working: ConversationState,
    *,
    instructions: Optional[str],
    max_output_tokens: Optional[int],
    temperature: Optional[float],
    top_p: Optional[float],
    reasoning: Optional[Mapping[str, Any]],
    guardrails: Optional[Sequence[str]],
    wire_tools: List[Dict[str, Any]],
    use_stream: bool,
) -> Dict[str, Any]:
    body: Dict[str, Any] = {
        "model": working.model,
        "input": working.input,
        "store": False,
        "stream": use_stream,
    }
    if instructions:
        body["instructions"] = instructions
    if max_output_tokens is not None:
        body["max_output_tokens"] = max_output_tokens
    if temperature is not None:
        body["temperature"] = temperature
    if top_p is not None:
        body["top_p"] = top_p
    if reasoning is not None:
        body["reasoning"] = dict(reasoning)
    if guardrails:
        body["guardrails"] = list(guardrails)
    if wire_tools:
        body["tools"] = wire_tools
    return body


def run_call_model(
    sdk: Any,
    *,
    model: Optional[str] = None,
    prompt: Optional[str] = None,
    input: Optional[Union[str, Sequence[Mapping[str, Any]]]] = None,
    instructions: Optional[str] = None,
    max_output_tokens: Optional[int] = None,
    temperature: Optional[float] = None,
    top_p: Optional[float] = None,
    reasoning: Optional[Mapping[str, Any]] = None,
    guardrails: Optional[Sequence[str]] = None,
    tools: Optional[Sequence[AgentTool]] = None,
    max_turns: int = 10,
    stop_when: Optional[Sequence[StopCondition]] = None,
    stream: bool = False,
    on_event: Optional[Callable[[CallModelEvent], None]] = None,
    state: Optional[ConversationState] = None,
    approve_tool_calls: Optional[Sequence[str]] = None,
    reject_tool_calls: Optional[Union[Sequence[str], Mapping[str, str]]] = None,
    tool_outputs: Optional[Sequence[ToolOutputInput]] = None,
    cancel_event: Optional[Any] = None,
    retries: OptionalNullable[utils.RetryConfig] = UNSET,
    server_url: Optional[str] = None,
    timeout_ms: Optional[int] = None,
    http_headers: Optional[Mapping[str, str]] = None,
) -> CallModelResult:
    saved_kwargs: Dict[str, Any] = {
        "model": model,
        "prompt": prompt,
        "input": input,
        "instructions": instructions,
        "max_output_tokens": max_output_tokens,
        "temperature": temperature,
        "top_p": top_p,
        "reasoning": reasoning,
        "guardrails": guardrails,
        "tools": tools,
        "max_turns": max_turns,
        "stop_when": stop_when,
        "stream": stream,
        "on_event": on_event,
        "cancel_event": cancel_event,
        "retries": retries,
        "server_url": server_url,
        "timeout_ms": timeout_ms,
        "http_headers": http_headers,
    }
    tool_map, wire_tools, working = _init_tools_and_state(
        model=model, prompt=prompt, input_items=input, tools=tools, state=state
    )
    emit: Callable[[CallModelEvent], None] = on_event if on_event is not None else (lambda _ev: None)
    all_tool_results: List[ExecutedToolResult] = []

    if working.pending_approvals or working.pending_tool_outputs:
        approve_set = set(approve_tool_calls or ())
        reject_map = _normalize_rejections(reject_tool_calls)
        overlap = approve_set & set(reject_map.keys())
        if overlap:
            raise ValueError(messages.CALL_MODEL_TOOL_CONFLICT.format(call_id=sorted(overlap)[0]))
        outputs_by_id = {item.call_id: item for item in (tool_outputs or ())}

        remaining_approvals: List[PendingToolCall] = []
        for pending in working.pending_approvals:
            _check_cancelled(cancel_event)
            if pending.call_id in approve_set:
                tool = tool_map.get(pending.name)
                if tool is None:
                    err_text = messages.CALL_MODEL_TOOL_NOT_FOUND.format(name=pending.name)
                    res = ExecutedToolResult(pending.call_id, pending.name, _encode_value({"error": err_text}), error=err_text)
                    working.unsent_outputs.append(res)
                    all_tool_results.append(res)
                elif tool.execute is None:
                    working.pending_tool_outputs.append(pending)
                else:
                    parsed_arg, arg_err = _parse_and_validate_args(tool, pending.arguments)
                    if arg_err is not None:
                        res = ExecutedToolResult(pending.call_id, pending.name, _encode_value({"error": arg_err}), error=arg_err)
                    else:
                        res = _execute_tool_sync(tool, pending, parsed_arg, working.turn_count, emit)
                    working.unsent_outputs.append(res)
                    all_tool_results.append(res)
            elif pending.call_id in reject_map:
                reason = reject_map[pending.call_id].strip() or messages.CALL_MODEL_TOOL_REJECTED
                res = ExecutedToolResult(
                    pending.call_id,
                    pending.name,
                    _encode_value({"error": reason, "rejected": True}),
                    rejected=True,
                    error=reason,
                )
                working.unsent_outputs.append(res)
                all_tool_results.append(res)
                emit(CallModelEvent("tool.rejected", working.turn_count, call_id=pending.call_id, tool_name=pending.name, payload=res))
            else:
                remaining_approvals.append(pending)
        working.pending_approvals = remaining_approvals

        remaining_outputs: List[PendingToolCall] = []
        for pending in working.pending_tool_outputs:
            provided = outputs_by_id.get(pending.call_id)
            if provided is not None:
                out_str = _encode_value({"error": provided.error}) if provided.error else _encode_value(provided.output)
                res = ExecutedToolResult(pending.call_id, pending.name, out_str, error=provided.error)
                working.unsent_outputs.append(res)
                all_tool_results.append(res)
                emit(CallModelEvent("tool.result", working.turn_count, call_id=pending.call_id, tool_name=pending.name, payload=res))
            else:
                remaining_outputs.append(pending)
        working.pending_tool_outputs = remaining_outputs

        if working.pending_approvals or working.pending_tool_outputs:
            working.status = "awaiting_approval" if working.pending_approvals else "awaiting_tool_output"
            return CallModelResult(
                status=working.status,
                text="",
                reasoning="",
                response=None,
                pending_approvals=list(working.pending_approvals),
                pending_tool_outputs=list(working.pending_tool_outputs),
                tool_results=all_tool_results,
                turns=working.turn_count,
                total_tokens=0,
                state=copy.deepcopy(working),
                _sdk=sdk,
                _kwargs=saved_kwargs,
            )

        for item in working.unsent_outputs:
            working.input.append(_output_item(item))
        working.unsent_outputs = []

    use_stream = stream or on_event is not None
    limit_turns = max_turns if max_turns > 0 else 10
    last_response: Optional[Dict[str, Any]] = None
    last_text = ""
    last_reasoning = ""
    total_tokens = 0

    while True:
        _check_cancelled(cancel_event)
        working.turn_count += 1
        emit(CallModelEvent("turn.start", working.turn_count))
        wire_body = _build_wire_body(
            working,
            instructions=instructions,
            max_output_tokens=max_output_tokens,
            temperature=temperature,
            top_p=top_p,
            reasoning=reasoning,
            guardrails=guardrails,
            wire_tools=wire_tools,
            use_stream=use_stream,
        )
        prepared = _prepare_request(
            sdk,
            wire_body,
            is_async=False,
            use_stream=use_stream,
            retries=retries,
            server_url=server_url,
            timeout_ms=timeout_ms,
            http_headers=http_headers,
        )
        response = sdk.do_request(**prepared)
        if response.status_code >= 400:
            raise build_http_status_error(response, utils.stream_to_text(response))

        if utils.match_response(response, "200", "text/event-stream"):
            text_chunks: List[str] = []
            reasoning_chunks: List[str] = []
            output_items: List[Dict[str, Any]] = []
            completed_resp: Optional[Dict[str, Any]] = None
            with eventstreaming.EventStream(
                response, _decode_sse_frame, sentinel="[DONE]", client_ref=sdk
            ) as ev_stream:
                for ev in ev_stream:
                    _check_cancelled(cancel_event)
                    ev_type = ev.get("type")
                    if ev_type == "response.output_text.delta":
                        delta = ev.get("delta")
                        if isinstance(delta, str) and delta:
                            text_chunks.append(delta)
                            emit(CallModelEvent("text.delta", working.turn_count, delta=delta))
                    elif ev_type in ("response.reasoning_text.delta", "response.reasoning_summary_text.delta"):
                        delta = ev.get("delta")
                        if isinstance(delta, str) and delta:
                            reasoning_chunks.append(delta)
                            emit(CallModelEvent("reasoning.delta", working.turn_count, delta=delta))
                    elif ev_type == "response.function_call_arguments.delta":
                        delta = ev.get("delta")
                        if isinstance(delta, str):
                            emit(CallModelEvent("tool.args_delta", working.turn_count, delta=delta, call_id=ev.get("item_id")))
                    elif ev_type == "response.output_item.done" and isinstance(ev.get("item"), dict):
                        output_items.append(ev["item"])
                    elif ev_type in ("response.completed", "response.incomplete", "response.failed") and isinstance(ev.get("response"), dict):
                        completed_resp = ev["response"]
                    elif ev_type == "error":
                        err_obj = ev.get("error") if isinstance(ev.get("error"), dict) else {
                            "code": ev.get("code"),
                            "message": ev.get("message") or messages.API_ERROR_OCCURRED,
                        }
                        raise build_inline_stream_error({"error": err_obj}, response, json.dumps(ev))
                sentinel_seen = ev_stream.sentinel_received
            if completed_resp is None:
                if not sentinel_seen:
                    raise errors.MelaraError(messages.CALL_MODEL_STREAM_TRUNCATED, response, body="")
                turn_resp = {"status": "completed", "output": output_items}
            else:
                turn_resp = completed_resp
            last_text = "".join(text_chunks)
            last_reasoning = "".join(reasoning_chunks)
            if not last_text and not last_reasoning:
                last_text, last_reasoning = _extract_text_and_reasoning(turn_resp)
        else:
            raw_text = utils.stream_to_text(response)
            try:
                turn_resp = json.loads(raw_text)
            except ValueError as exc:
                raise errors.ResponseValidationError(
                    messages.RESPONSE_VALIDATION_FAILED, response, exc, raw_text
                ) from exc
            if not isinstance(turn_resp, dict):
                raise errors.ResponseValidationError(
                    messages.RESPONSE_VALIDATION_FAILED,
                    response,
                    ValueError(messages.EXPECTED.format(value0="object")),
                    raw_text,
                )
            last_text, last_reasoning = _extract_text_and_reasoning(turn_resp)
            if last_text:
                emit(CallModelEvent("text.delta", working.turn_count, delta=last_text))
            if last_reasoning:
                emit(CallModelEvent("reasoning.delta", working.turn_count, delta=last_reasoning))

        last_response = turn_resp
        total_tokens += _extract_total_tokens(turn_resp)
        items = _extract_output_items(turn_resp)
        working.input.extend(items)
        calls = _extract_function_calls(items)
        resp_status = str(turn_resp.get("status") or "completed")

        if resp_status == "failed":
            working.status = "failed"
            emit(CallModelEvent("turn.end", working.turn_count, payload=resp_status))
            break
        if resp_status == "incomplete" and not calls:
            working.status = "incomplete"
            emit(CallModelEvent("turn.end", working.turn_count, payload=resp_status))
            break
        if not calls:
            working.status = "completed"
            emit(CallModelEvent("turn.end", working.turn_count, payload=resp_status))
            if any(cond(StopContext(working.turn_count, total_tokens, resp_status, all_tool_results)) for cond in (stop_when or ())):
                working.status = "stopped"
            break

        approvals: List[PendingToolCall] = []
        manual_outputs: List[PendingToolCall] = []
        auto_outputs: List[ExecutedToolResult] = []
        for call in calls:
            _check_cancelled(cancel_event)
            tool = tool_map.get(call.name)
            if tool is None:
                err_text = messages.CALL_MODEL_TOOL_NOT_FOUND.format(name=call.name)
                res = ExecutedToolResult(call.call_id, call.name, _encode_value({"error": err_text}), error=err_text)
                auto_outputs.append(res)
                all_tool_results.append(res)
                emit(CallModelEvent("tool.result", working.turn_count, call_id=call.call_id, tool_name=call.name, payload=res))
                continue
            parsed_arg, arg_err = _parse_and_validate_args(tool, call.arguments)
            if arg_err is not None:
                res = ExecutedToolResult(call.call_id, call.name, _encode_value({"error": arg_err}), error=arg_err)
                auto_outputs.append(res)
                all_tool_results.append(res)
                emit(CallModelEvent("tool.result", working.turn_count, call_id=call.call_id, tool_name=call.name, payload=res))
                continue
            call.parsed = parsed_arg
            needs_approval = bool(tool.require_approval(call)) if callable(tool.require_approval) else bool(tool.require_approval)
            if needs_approval:
                approvals.append(call)
                emit(CallModelEvent("tool.approval_required", working.turn_count, call_id=call.call_id, tool_name=call.name, pending=call))
                continue
            if tool.execute is None:
                manual_outputs.append(call)
                emit(CallModelEvent("tool.output_required", working.turn_count, call_id=call.call_id, tool_name=call.name, pending=call))
                continue
            res = _execute_tool_sync(tool, call, parsed_arg, working.turn_count, emit)
            auto_outputs.append(res)
            all_tool_results.append(res)

        if approvals or manual_outputs:
            working.pending_approvals = approvals
            working.pending_tool_outputs = manual_outputs
            working.unsent_outputs = auto_outputs
            working.status = "awaiting_approval" if approvals else "awaiting_tool_output"
            emit(CallModelEvent("turn.end", working.turn_count, payload=working.status))
            return CallModelResult(
                status=working.status,
                text=last_text,
                reasoning=last_reasoning,
                response=last_response,
                pending_approvals=list(approvals),
                pending_tool_outputs=list(manual_outputs),
                tool_results=all_tool_results,
                turns=working.turn_count,
                total_tokens=total_tokens,
                state=copy.deepcopy(working),
                _sdk=sdk,
                _kwargs=saved_kwargs,
            )

        for out in auto_outputs:
            working.input.append(_output_item(out))
        emit(CallModelEvent("turn.end", working.turn_count, payload=resp_status))
        if (
            any(cond(StopContext(working.turn_count, total_tokens, resp_status, all_tool_results)) for cond in (stop_when or ()))
            or working.turn_count >= limit_turns
        ):
            working.status = "stopped"
            break

    return CallModelResult(
        status=working.status,
        text=last_text,
        reasoning=last_reasoning,
        response=last_response,
        pending_approvals=[],
        pending_tool_outputs=[],
        tool_results=all_tool_results,
        turns=working.turn_count,
        total_tokens=total_tokens,
        state=copy.deepcopy(working),
        _sdk=sdk,
        _kwargs=saved_kwargs,
    )


async def run_call_model_async(
    sdk: Any,
    *,
    model: Optional[str] = None,
    prompt: Optional[str] = None,
    input: Optional[Union[str, Sequence[Mapping[str, Any]]]] = None,
    instructions: Optional[str] = None,
    max_output_tokens: Optional[int] = None,
    temperature: Optional[float] = None,
    top_p: Optional[float] = None,
    reasoning: Optional[Mapping[str, Any]] = None,
    guardrails: Optional[Sequence[str]] = None,
    tools: Optional[Sequence[AgentTool]] = None,
    max_turns: int = 10,
    stop_when: Optional[Sequence[StopCondition]] = None,
    stream: bool = False,
    on_event: Optional[Callable[[CallModelEvent], Any]] = None,
    state: Optional[ConversationState] = None,
    approve_tool_calls: Optional[Sequence[str]] = None,
    reject_tool_calls: Optional[Union[Sequence[str], Mapping[str, str]]] = None,
    tool_outputs: Optional[Sequence[ToolOutputInput]] = None,
    cancel_event: Optional[Any] = None,
    retries: OptionalNullable[utils.RetryConfig] = UNSET,
    server_url: Optional[str] = None,
    timeout_ms: Optional[int] = None,
    http_headers: Optional[Mapping[str, str]] = None,
) -> CallModelResult:
    saved_kwargs: Dict[str, Any] = {
        "model": model,
        "prompt": prompt,
        "input": input,
        "instructions": instructions,
        "max_output_tokens": max_output_tokens,
        "temperature": temperature,
        "top_p": top_p,
        "reasoning": reasoning,
        "guardrails": guardrails,
        "tools": tools,
        "max_turns": max_turns,
        "stop_when": stop_when,
        "stream": stream,
        "on_event": on_event,
        "cancel_event": cancel_event,
        "retries": retries,
        "server_url": server_url,
        "timeout_ms": timeout_ms,
        "http_headers": http_headers,
    }
    tool_map, wire_tools, working = _init_tools_and_state(
        model=model, prompt=prompt, input_items=input, tools=tools, state=state
    )

    async def emit(ev: CallModelEvent) -> None:
        if on_event is not None:
            res = on_event(ev)
            if inspect.isawaitable(res):
                await res

    all_tool_results: List[ExecutedToolResult] = []
    if working.pending_approvals or working.pending_tool_outputs:
        approve_set = set(approve_tool_calls or ())
        reject_map = _normalize_rejections(reject_tool_calls)
        overlap = approve_set & set(reject_map.keys())
        if overlap:
            raise ValueError(messages.CALL_MODEL_TOOL_CONFLICT.format(call_id=sorted(overlap)[0]))
        outputs_by_id = {item.call_id: item for item in (tool_outputs or ())}

        remaining_approvals: List[PendingToolCall] = []
        for pending in working.pending_approvals:
            _check_cancelled(cancel_event)
            if pending.call_id in approve_set:
                tool = tool_map.get(pending.name)
                if tool is None:
                    err_text = messages.CALL_MODEL_TOOL_NOT_FOUND.format(name=pending.name)
                    res = ExecutedToolResult(pending.call_id, pending.name, _encode_value({"error": err_text}), error=err_text)
                    working.unsent_outputs.append(res)
                    all_tool_results.append(res)
                elif tool.execute is None:
                    working.pending_tool_outputs.append(pending)
                else:
                    parsed_arg, arg_err = _parse_and_validate_args(tool, pending.arguments)
                    if arg_err is not None:
                        res = ExecutedToolResult(pending.call_id, pending.name, _encode_value({"error": arg_err}), error=arg_err)
                    else:
                        res = await _execute_tool_async(tool, pending, parsed_arg, working.turn_count, emit)
                    working.unsent_outputs.append(res)
                    all_tool_results.append(res)
            elif pending.call_id in reject_map:
                reason = reject_map[pending.call_id].strip() or messages.CALL_MODEL_TOOL_REJECTED
                res = ExecutedToolResult(
                    pending.call_id,
                    pending.name,
                    _encode_value({"error": reason, "rejected": True}),
                    rejected=True,
                    error=reason,
                )
                working.unsent_outputs.append(res)
                all_tool_results.append(res)
                await emit(CallModelEvent("tool.rejected", working.turn_count, call_id=pending.call_id, tool_name=pending.name, payload=res))
            else:
                remaining_approvals.append(pending)
        working.pending_approvals = remaining_approvals

        remaining_outputs: List[PendingToolCall] = []
        for pending in working.pending_tool_outputs:
            provided = outputs_by_id.get(pending.call_id)
            if provided is not None:
                out_str = _encode_value({"error": provided.error}) if provided.error else _encode_value(provided.output)
                res = ExecutedToolResult(pending.call_id, pending.name, out_str, error=provided.error)
                working.unsent_outputs.append(res)
                all_tool_results.append(res)
                await emit(CallModelEvent("tool.result", working.turn_count, call_id=pending.call_id, tool_name=pending.name, payload=res))
            else:
                remaining_outputs.append(pending)
        working.pending_tool_outputs = remaining_outputs

        if working.pending_approvals or working.pending_tool_outputs:
            working.status = "awaiting_approval" if working.pending_approvals else "awaiting_tool_output"
            return CallModelResult(
                status=working.status,
                text="",
                reasoning="",
                response=None,
                pending_approvals=list(working.pending_approvals),
                pending_tool_outputs=list(working.pending_tool_outputs),
                tool_results=all_tool_results,
                turns=working.turn_count,
                total_tokens=0,
                state=copy.deepcopy(working),
                _sdk=sdk,
                _kwargs=saved_kwargs,
            )

        for item in working.unsent_outputs:
            working.input.append(_output_item(item))
        working.unsent_outputs = []

    use_stream = stream or on_event is not None
    limit_turns = max_turns if max_turns > 0 else 10
    last_response: Optional[Dict[str, Any]] = None
    last_text = ""
    last_reasoning = ""
    total_tokens = 0

    while True:
        _check_cancelled(cancel_event)
        working.turn_count += 1
        await emit(CallModelEvent("turn.start", working.turn_count))
        wire_body = _build_wire_body(
            working,
            instructions=instructions,
            max_output_tokens=max_output_tokens,
            temperature=temperature,
            top_p=top_p,
            reasoning=reasoning,
            guardrails=guardrails,
            wire_tools=wire_tools,
            use_stream=use_stream,
        )
        prepared = _prepare_request(
            sdk,
            wire_body,
            is_async=True,
            use_stream=use_stream,
            retries=retries,
            server_url=server_url,
            timeout_ms=timeout_ms,
            http_headers=http_headers,
        )
        response = await sdk.do_request_async(**prepared)
        if response.status_code >= 400:
            raise build_http_status_error(response, await utils.stream_to_text_async(response))

        if utils.match_response(response, "200", "text/event-stream"):
            text_chunks: List[str] = []
            reasoning_chunks: List[str] = []
            output_items: List[Dict[str, Any]] = []
            completed_resp: Optional[Dict[str, Any]] = None
            async with eventstreaming.EventStreamAsync(
                response, _decode_sse_frame, sentinel="[DONE]", client_ref=sdk
            ) as ev_stream:
                async for ev in ev_stream:
                    _check_cancelled(cancel_event)
                    ev_type = ev.get("type")
                    if ev_type == "response.output_text.delta":
                        delta = ev.get("delta")
                        if isinstance(delta, str) and delta:
                            text_chunks.append(delta)
                            await emit(CallModelEvent("text.delta", working.turn_count, delta=delta))
                    elif ev_type in ("response.reasoning_text.delta", "response.reasoning_summary_text.delta"):
                        delta = ev.get("delta")
                        if isinstance(delta, str) and delta:
                            reasoning_chunks.append(delta)
                            await emit(CallModelEvent("reasoning.delta", working.turn_count, delta=delta))
                    elif ev_type == "response.function_call_arguments.delta":
                        delta = ev.get("delta")
                        if isinstance(delta, str):
                            await emit(CallModelEvent("tool.args_delta", working.turn_count, delta=delta, call_id=ev.get("item_id")))
                    elif ev_type == "response.output_item.done" and isinstance(ev.get("item"), dict):
                        output_items.append(ev["item"])
                    elif ev_type in ("response.completed", "response.incomplete", "response.failed") and isinstance(ev.get("response"), dict):
                        completed_resp = ev["response"]
                    elif ev_type == "error":
                        err_obj = ev.get("error") if isinstance(ev.get("error"), dict) else {
                            "code": ev.get("code"),
                            "message": ev.get("message") or messages.API_ERROR_OCCURRED,
                        }
                        raise build_inline_stream_error({"error": err_obj}, response, json.dumps(ev))
                sentinel_seen = ev_stream.sentinel_received
            if completed_resp is None:
                if not sentinel_seen:
                    raise errors.MelaraError(messages.CALL_MODEL_STREAM_TRUNCATED, response, body="")
                turn_resp = {"status": "completed", "output": output_items}
            else:
                turn_resp = completed_resp
            last_text = "".join(text_chunks)
            last_reasoning = "".join(reasoning_chunks)
            if not last_text and not last_reasoning:
                last_text, last_reasoning = _extract_text_and_reasoning(turn_resp)
        else:
            raw_text = await utils.stream_to_text_async(response)
            try:
                turn_resp = json.loads(raw_text)
            except ValueError as exc:
                raise errors.ResponseValidationError(
                    messages.RESPONSE_VALIDATION_FAILED, response, exc, raw_text
                ) from exc
            if not isinstance(turn_resp, dict):
                raise errors.ResponseValidationError(
                    messages.RESPONSE_VALIDATION_FAILED,
                    response,
                    ValueError(messages.EXPECTED.format(value0="object")),
                    raw_text,
                )
            last_text, last_reasoning = _extract_text_and_reasoning(turn_resp)
            if last_text:
                await emit(CallModelEvent("text.delta", working.turn_count, delta=last_text))
            if last_reasoning:
                await emit(CallModelEvent("reasoning.delta", working.turn_count, delta=last_reasoning))

        last_response = turn_resp
        total_tokens += _extract_total_tokens(turn_resp)
        items = _extract_output_items(turn_resp)
        working.input.extend(items)
        calls = _extract_function_calls(items)
        resp_status = str(turn_resp.get("status") or "completed")

        if resp_status == "failed":
            working.status = "failed"
            await emit(CallModelEvent("turn.end", working.turn_count, payload=resp_status))
            break
        if resp_status == "incomplete" and not calls:
            working.status = "incomplete"
            await emit(CallModelEvent("turn.end", working.turn_count, payload=resp_status))
            break
        if not calls:
            working.status = "completed"
            await emit(CallModelEvent("turn.end", working.turn_count, payload=resp_status))
            if any(cond(StopContext(working.turn_count, total_tokens, resp_status, all_tool_results)) for cond in (stop_when or ())):
                working.status = "stopped"
            break

        approvals: List[PendingToolCall] = []
        manual_outputs: List[PendingToolCall] = []
        auto_outputs: List[ExecutedToolResult] = []
        for call in calls:
            _check_cancelled(cancel_event)
            tool = tool_map.get(call.name)
            if tool is None:
                err_text = messages.CALL_MODEL_TOOL_NOT_FOUND.format(name=call.name)
                res = ExecutedToolResult(call.call_id, call.name, _encode_value({"error": err_text}), error=err_text)
                auto_outputs.append(res)
                all_tool_results.append(res)
                await emit(CallModelEvent("tool.result", working.turn_count, call_id=call.call_id, tool_name=call.name, payload=res))
                continue
            parsed_arg, arg_err = _parse_and_validate_args(tool, call.arguments)
            if arg_err is not None:
                res = ExecutedToolResult(call.call_id, call.name, _encode_value({"error": arg_err}), error=arg_err)
                auto_outputs.append(res)
                all_tool_results.append(res)
                await emit(CallModelEvent("tool.result", working.turn_count, call_id=call.call_id, tool_name=call.name, payload=res))
                continue
            call.parsed = parsed_arg
            if callable(tool.require_approval):
                check_res = tool.require_approval(call)
                needs_approval = bool(await check_res if inspect.isawaitable(check_res) else check_res)
            else:
                needs_approval = bool(tool.require_approval)
            if needs_approval:
                approvals.append(call)
                await emit(CallModelEvent("tool.approval_required", working.turn_count, call_id=call.call_id, tool_name=call.name, pending=call))
                continue
            if tool.execute is None:
                manual_outputs.append(call)
                await emit(CallModelEvent("tool.output_required", working.turn_count, call_id=call.call_id, tool_name=call.name, pending=call))
                continue
            res = await _execute_tool_async(tool, call, parsed_arg, working.turn_count, emit)
            auto_outputs.append(res)
            all_tool_results.append(res)

        if approvals or manual_outputs:
            working.pending_approvals = approvals
            working.pending_tool_outputs = manual_outputs
            working.unsent_outputs = auto_outputs
            working.status = "awaiting_approval" if approvals else "awaiting_tool_output"
            await emit(CallModelEvent("turn.end", working.turn_count, payload=working.status))
            return CallModelResult(
                status=working.status,
                text=last_text,
                reasoning=last_reasoning,
                response=last_response,
                pending_approvals=list(approvals),
                pending_tool_outputs=list(manual_outputs),
                tool_results=all_tool_results,
                turns=working.turn_count,
                total_tokens=total_tokens,
                state=copy.deepcopy(working),
                _sdk=sdk,
                _kwargs=saved_kwargs,
            )

        for out in auto_outputs:
            working.input.append(_output_item(out))
        await emit(CallModelEvent("turn.end", working.turn_count, payload=resp_status))
        if (
            any(cond(StopContext(working.turn_count, total_tokens, resp_status, all_tool_results)) for cond in (stop_when or ()))
            or working.turn_count >= limit_turns
        ):
            working.status = "stopped"
            break

    return CallModelResult(
        status=working.status,
        text=last_text,
        reasoning=last_reasoning,
        response=last_response,
        pending_approvals=[],
        pending_tool_outputs=[],
        tool_results=all_tool_results,
        turns=working.turn_count,
        total_tokens=total_tokens,
        state=copy.deepcopy(working),
        _sdk=sdk,
        _kwargs=saved_kwargs,
    )

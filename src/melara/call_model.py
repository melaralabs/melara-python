from __future__ import annotations

import asyncio
import copy
import inspect
import json
import math
import re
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

MELARA_SERVER_TOOL_NAMES: tuple[str, ...] = (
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

MelaraServerToolName = Literal[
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
]


@dataclass(frozen=True)
class ServerTool:
    type: str
    parameters: Optional[Mapping[str, Any]] = None

    def wire_schema(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"type": self.type}
        if self.parameters:
            payload["parameters"] = _json_safe_value(self.parameters)
        return payload


def server_tool(
    name: MelaraServerToolName,
    parameters: Optional[Mapping[str, Any]] = None,
) -> ServerTool:
    if name not in MELARA_SERVER_TOOL_NAMES:
        raise ValueError(f"Unsupported Melara server tool: {name}")
    return ServerTool(type=f"melara:{name}", parameters=parameters)


MELARA_SERVER_TOOLS: Dict[str, str] = {
    name: f"melara:{name}" for name in MELARA_SERVER_TOOL_NAMES
}

CallModelTool = Union["AgentTool", ServerTool, Mapping[str, Any]]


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


_VALID_JSON_TYPES = frozenset(
    {"object", "array", "string", "integer", "number", "boolean", "null"}
)
_MAX_SCHEMA_DEPTH = 32


def _is_forced_tool_choice(
    tool_choice: Optional[Union[str, Mapping[str, Any]]],
) -> bool:
    if isinstance(tool_choice, str):
        return tool_choice == "required"
    if isinstance(tool_choice, Mapping):
        choice_type = tool_choice.get("type")
        if choice_type == "allowed_tools":
            return tool_choice.get("mode") == "required"
        return choice_type not in ("auto", "none")
    return False


def _validate_schema_definition(
    schema: Any, *, depth: int = 0
) -> Optional[str]:
    if depth > _MAX_SCHEMA_DEPTH:
        return "schema nesting limit exceeded"
    if not isinstance(schema, Mapping):
        return "schema must be a JSON object"
    schema_type = schema.get("type")
    if schema_type is not None:
        if isinstance(schema_type, str):
            if schema_type not in _VALID_JSON_TYPES:
                return f"unsupported type {schema_type!r}"
        elif isinstance(schema_type, list) and schema_type:
            for entry in schema_type:
                if not isinstance(entry, str) or entry not in _VALID_JSON_TYPES:
                    return f"unsupported type {entry!r}"
        else:
            return "type must be a string or non-empty list of strings"
    properties = schema.get("properties")
    if properties is not None:
        if not isinstance(properties, Mapping):
            return "properties must be an object"
        for prop_schema in properties.values():
            err = _validate_schema_definition(prop_schema, depth=depth + 1)
            if err is not None:
                return err
    items = schema.get("items")
    if items is not None and isinstance(items, Mapping):
        err = _validate_schema_definition(items, depth=depth + 1)
        if err is not None:
            return err
    return None


def _matches_json_type(value: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, Mapping)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        if isinstance(value, bool):
            return False
        if isinstance(value, int):
            return True
        if isinstance(value, float):
            return math.isfinite(value) and value.is_integer()
        return False
    if expected == "number":
        if isinstance(value, bool):
            return False
        if isinstance(value, int):
            return True
        if isinstance(value, float):
            return math.isfinite(value)
        return False
    if expected == "null":
        return value is None
    return False


def _json_values_equal(left: Any, right: Any) -> bool:
    if isinstance(left, bool) != isinstance(right, bool):
        return False
    return bool(left == right)


def _validate_json_schema(
    value: Any,
    schema: Mapping[str, Any],
    *,
    path: str = "$",
    depth: int = 0,
) -> Optional[str]:
    if depth > _MAX_SCHEMA_DEPTH:
        return f"{path}: schema nesting limit exceeded"
    if "const" in schema and not _json_values_equal(value, schema["const"]):
        return f"{path}: expected constant value {schema['const']!r}"
    if "enum" in schema:
        enum_vals = schema["enum"]
        if not isinstance(enum_vals, list) or not any(
            _json_values_equal(value, entry) for entry in enum_vals
        ):
            return f"{path}: value not in allowed enum"
    schema_type = schema.get("type")
    if schema_type is not None:
        expected = [schema_type] if isinstance(schema_type, str) else list(schema_type)
        if not any(_matches_json_type(value, typ) for typ in expected):
            return f"{path}: expected type {'|'.join(expected)}"
    if isinstance(value, Mapping):
        required = schema.get("required")
        if isinstance(required, list):
            for key in required:
                if key not in value:
                    return f"{path}: missing required property {key!r}"
        properties = schema.get("properties")
        prop_map = properties if isinstance(properties, Mapping) else {}
        for key, prop_schema in prop_map.items():
            if key in value and isinstance(prop_schema, Mapping):
                err = _validate_json_schema(
                    value[key], prop_schema, path=f"{path}.{key}", depth=depth + 1
                )
                if err is not None:
                    return err
        pattern_props = schema.get("patternProperties")
        pattern_entries: List[tuple[re.Pattern[str], Mapping[str, Any]]] = []
        if isinstance(pattern_props, Mapping):
            for raw_pat, pat_schema in pattern_props.items():
                if isinstance(raw_pat, str) and isinstance(pat_schema, Mapping):
                    try:
                        pattern_entries.append((re.compile(raw_pat), pat_schema))
                    except re.error:
                        continue
        for key, entry_val in value.items():
            if not isinstance(key, str):
                continue
            for pat, pat_schema in pattern_entries:
                if pat.search(key):
                    err = _validate_json_schema(
                        entry_val, pat_schema, path=f"{path}.{key}", depth=depth + 1
                    )
                    if err is not None:
                        return err
        if schema.get("additionalProperties") is False:
            for key in value:
                if key not in prop_map and not any(
                    isinstance(key, str) and pat.search(key) for pat, _ in pattern_entries
                ):
                    return f"{path}: unexpected property {key!r}"
    elif isinstance(value, list):
        min_items = schema.get("minItems")
        if isinstance(min_items, int) and not isinstance(min_items, bool) and len(value) < min_items:
            return f"{path}: expected at least {min_items} items"
        max_items = schema.get("maxItems")
        if isinstance(max_items, int) and not isinstance(max_items, bool) and len(value) > max_items:
            return f"{path}: expected at most {max_items} items"
        items_schema = schema.get("items")
        if isinstance(items_schema, Mapping):
            for idx, entry in enumerate(value):
                err = _validate_json_schema(
                    entry, items_schema, path=f"{path}[{idx}]", depth=depth + 1
                )
                if err is not None:
                    return err
    elif isinstance(value, str):
        min_len = schema.get("minLength")
        if isinstance(min_len, int) and not isinstance(min_len, bool) and len(value) < min_len:
            return f"{path}: string length below {min_len}"
        max_len = schema.get("maxLength")
        if isinstance(max_len, int) and not isinstance(max_len, bool) and len(value) > max_len:
            return f"{path}: string length above {max_len}"
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        if isinstance(value, float) and not math.isfinite(value):
            return f"{path}: numeric value must be finite"
        minimum = schema.get("minimum")
        if isinstance(minimum, (int, float)) and not isinstance(minimum, bool) and value < minimum:
            return f"{path}: value below minimum {minimum}"
        maximum = schema.get("maximum")
        if isinstance(maximum, (int, float)) and not isinstance(maximum, bool) and value > maximum:
            return f"{path}: value above maximum {maximum}"
    return None


def _encode_value(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, str):
        return value
    if isinstance(value, PydanticBaseModel):
        return json.dumps(value.model_dump(mode="json"), allow_nan=False)
    return json.dumps(_json_safe_value(value), allow_nan=False)


def _validate_hitl_tool_output(provided: Any) -> tuple[str, Optional[str]]:
    if not isinstance(provided, ToolOutputInput):
        raise ValueError(
            messages.CALL_MODEL_INVALID_TOOL_OUTPUT.format(
                call_id="", reason="expected ToolOutputInput"
            )
        )
    if not isinstance(provided.call_id, str) or not provided.call_id.strip():
        raise ValueError(
            messages.CALL_MODEL_INVALID_TOOL_OUTPUT.format(
                call_id=str(provided.call_id), reason="call_id must be a non-empty string"
            )
        )
    if provided.error is not None and not isinstance(provided.error, str):
        raise ValueError(
            messages.CALL_MODEL_INVALID_TOOL_OUTPUT.format(
                call_id=provided.call_id, reason="error must be a string or None"
            )
        )
    if provided.error:
        return _encode_value({"error": provided.error}), provided.error
    try:
        return _encode_value(provided.output), None
    except (TypeError, ValueError) as exc:
        raise ValueError(
            messages.CALL_MODEL_INVALID_TOOL_OUTPUT.format(
                call_id=provided.call_id, reason=str(exc)
            )
        ) from exc


def _prepare_validated_tool_outputs(
    tool_outputs: Optional[Sequence[ToolOutputInput]],
) -> Dict[str, tuple[str, Optional[str]]]:
    validated: Dict[str, tuple[str, Optional[str]]] = {}
    for item in tool_outputs or ():
        out_str, out_err = _validate_hitl_tool_output(item)
        validated[item.call_id] = (out_str, out_err)
    return validated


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
    if tool.parameters is not None:
        schema_err = _validate_json_schema(parsed, tool.parameters)
        if schema_err is not None:
            return None, messages.CALL_MODEL_TOOL_INVALID_ARGS.format(name=tool.name, reason=schema_err)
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


def _revalidate_updated_args(tool: AgentTool, updated_args: Any) -> tuple[Any, Optional[str]]:
    if isinstance(updated_args, str):
        return _parse_and_validate_args(tool, updated_args)
    try:
        raw_value = (
            updated_args.model_dump(mode="json", by_alias=True)
            if hasattr(updated_args, "model_dump")
            else updated_args
        )
        encoded = json.dumps(raw_value, allow_nan=False)
    except (TypeError, ValueError) as exc:
        return None, messages.CALL_MODEL_TOOL_INVALID_ARGS.format(name=tool.name, reason=str(exc))
    return _parse_and_validate_args(tool, encoded)


def _decode_args_for_fingerprint(raw: str) -> Any:
    trimmed = raw.strip()
    if not trimmed:
        return {}
    try:
        return json.loads(trimmed)
    except ValueError:
        return trimmed


def _prompt_hook_payload(
    prompt: Optional[str],
    input_items: Optional[Union[str, Sequence[Mapping[str, Any]]]],
) -> Any:
    if prompt is not None and input_items is not None:
        normalized_input: Any = input_items if isinstance(input_items, str) else [dict(item) for item in input_items]
        return {"prompt": prompt, "input": normalized_input}
    if prompt is not None:
        return prompt
    if isinstance(input_items, str) or input_items is None:
        return input_items
    return [dict(item) for item in input_items]


def _finalize_pending_for_doom_loop(
    pending_approvals: Sequence[PendingToolCall],
    pending_tool_outputs: Sequence[PendingToolCall],
    doom_msg: str,
) -> List[ExecutedToolResult]:
    stopped: List[ExecutedToolResult] = []
    for pending in pending_approvals:
        stopped.append(
            ExecutedToolResult(
                pending.call_id,
                pending.name,
                _encode_value({"error": doom_msg, "rejected": True}),
                rejected=True,
                error=doom_msg,
            )
        )
    for pending in pending_tool_outputs:
        stopped.append(
            ExecutedToolResult(
                pending.call_id,
                pending.name,
                _encode_value({"error": doom_msg}),
                error=doom_msg,
            )
        )
    return stopped


def _init_tools_and_state(
    *,
    model: Optional[str],
    prompt: Optional[str],
    input_items: Optional[Union[str, Sequence[Mapping[str, Any]]]],
    tools: Optional[Sequence[Union[AgentTool, ServerTool, Mapping[str, Any]]]],
    state: Optional[ConversationState],
    append_input: bool = True,
) -> tuple[Dict[str, AgentTool], List[Dict[str, Any]], ConversationState, List[Dict[str, Any]]]:
    resolved_model = (model or (state.model if state is not None else "") or "").strip()
    if not resolved_model:
        raise ValueError(messages.CALL_MODEL_MISSING_MODEL)

    tool_map: Dict[str, AgentTool] = {}
    seen_client_names: set[str] = set()
    wire_tools: List[Dict[str, Any]] = []
    for tool in tools or ():
        if isinstance(tool, AgentTool):
            if tool.name in seen_client_names:
                raise ValueError(messages.CALL_MODEL_DUPLICATE_TOOL.format(name=tool.name))
            if tool.parameters is not None:
                schema_err = _validate_schema_definition(tool.parameters)
                if schema_err is not None:
                    raise ValueError(
                        messages.CALL_MODEL_INVALID_SCHEMA.format(
                            name=tool.name, reason=schema_err
                        )
                    )
                try:
                    json.dumps(_json_safe_value(tool.parameters), allow_nan=False)
                except (TypeError, ValueError) as exc:
                    raise ValueError(
                        messages.CALL_MODEL_INVALID_SCHEMA.format(
                            name=tool.name, reason=str(exc)
                        )
                    ) from exc
            seen_client_names.add(tool.name)
            tool_map[tool.name] = tool
            wire_tools.append(tool.wire_schema())
        elif isinstance(tool, ServerTool):
            wire_tools.append(tool.wire_schema())
        elif isinstance(tool, Mapping):
            raw_tool = _json_safe_value(tool)
            if raw_tool.get("type") == "function":
                fn_obj = raw_tool.get("function")
                fn_name = raw_tool.get("name") or (
                    fn_obj.get("name") if isinstance(fn_obj, Mapping) else None
                )
                if isinstance(fn_name, str) and fn_name:
                    if fn_name in seen_client_names:
                        raise ValueError(
                            messages.CALL_MODEL_DUPLICATE_TOOL.format(name=fn_name)
                        )
                    seen_client_names.add(fn_name)
            wire_tools.append(raw_tool)
        else:
            raise TypeError(f"Unsupported tool entry: {type(tool).__name__}")

    new_items: List[Dict[str, Any]] = []
    if isinstance(input_items, str):
        if input_items:
            new_items.append({"role": "user", "content": input_items})
    elif input_items is not None:
        new_items.extend(dict(item) for item in input_items)
    if prompt:
        new_items.append({"role": "user", "content": prompt})

    if state is None:
        working = ConversationState(model=resolved_model, input=list(new_items) if append_input else [], status="completed")
    else:
        working = copy.deepcopy(state)
        if not working.model:
            working.model = resolved_model
        if append_input and not working.pending_approvals and not working.pending_tool_outputs and new_items:
            working.input.extend(new_items)
    return tool_map, wire_tools, working, new_items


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
    tool_choice: Optional[Union[str, Mapping[str, Any]]] = None,
    parallel_tool_calls: Optional[bool] = None,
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
    if tool_choice is not None:
        body["tool_choice"] = dict(tool_choice) if isinstance(tool_choice, Mapping) else tool_choice
    if parallel_tool_calls is not None:
        body["parallel_tool_calls"] = parallel_tool_calls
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
    tools: Optional[Sequence[CallModelTool]] = None,
    tool_choice: Optional[Union[str, Mapping[str, Any]]] = None,
    parallel_tool_calls: Optional[bool] = None,
    max_turns: int = 10,
    stop_when: Optional[Sequence[StopCondition]] = None,
    stream: bool = False,
    on_event: Optional[Callable[[CallModelEvent], None]] = None,
    state: Optional[ConversationState] = None,
    approve_tool_calls: Optional[Sequence[str]] = None,
    reject_tool_calls: Optional[Union[Sequence[str], Mapping[str, str]]] = None,
    tool_outputs: Optional[Sequence[ToolOutputInput]] = None,
    cancel_event: Optional[Any] = None,
    hooks: Optional[Any] = None,
    doom_loop: Optional[Any] = None,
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
        "tool_choice": tool_choice,
        "parallel_tool_calls": parallel_tool_calls,
        "max_turns": max_turns,
        "stop_when": stop_when,
        "stream": stream,
        "on_event": on_event,
        "cancel_event": cancel_event,
        "hooks": hooks,
        "doom_loop": doom_loop,
        "retries": retries,
        "server_url": server_url,
        "timeout_ms": timeout_ms,
        "http_headers": http_headers,
    }
    tool_map, wire_tools, working, new_items = _init_tools_and_state(
        model=model, prompt=prompt, input_items=input, tools=tools, state=state, append_input=False
    )
    emit: Callable[[CallModelEvent], None] = on_event if on_event is not None else (lambda _ev: None)
    all_tool_results: List[ExecutedToolResult] = []
    if hooks is not None and not working.pending_approvals and not working.pending_tool_outputs:
        from melara.agent_hooks import HookContextData
        decision = hooks.run_sync(
            HookContextData("user_prompt_submit", working.turn_count, prompt=_prompt_hook_payload(prompt, input))
        )
        if not decision.allow:
            working.status = "stopped"
            emit(CallModelEvent("turn.end", working.turn_count, payload=decision.reason))
            return CallModelResult(
                status="stopped",
                text="",
                reasoning="",
                response=None,
                pending_approvals=[],
                pending_tool_outputs=[],
                tool_results=[],
                turns=working.turn_count,
                total_tokens=0,
                state=copy.deepcopy(working),
                _sdk=sdk,
                _kwargs=saved_kwargs,
            )
    if not working.pending_approvals and not working.pending_tool_outputs and new_items:
        working.input.extend(new_items)

    if working.pending_approvals or working.pending_tool_outputs:
        approve_set = set(approve_tool_calls or ())
        reject_map = _normalize_rejections(reject_tool_calls)
        overlap = approve_set & set(reject_map.keys())
        if overlap:
            raise ValueError(messages.CALL_MODEL_TOOL_CONFLICT.format(call_id=sorted(overlap)[0]))
        validated_outputs = _prepare_validated_tool_outputs(tool_outputs)

        doom_tripped_tool: Optional[str] = None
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
                    if doom_loop is not None and doom_loop.record(pending.name, _decode_args_for_fingerprint(pending.arguments), res.error) and doom_tripped_tool is None:
                        doom_tripped_tool = pending.name
                elif tool.execute is None:
                    working.pending_tool_outputs.append(pending)
                else:
                    parsed_arg, arg_err = _parse_and_validate_args(tool, pending.arguments)
                    exec_arg = parsed_arg
                    fp_arg: Any = exec_arg
                    if arg_err is not None:
                        res = ExecutedToolResult(pending.call_id, pending.name, _encode_value({"error": arg_err}), error=arg_err)
                        emit(CallModelEvent("tool.result", working.turn_count, call_id=pending.call_id, tool_name=pending.name, payload=res))
                        fp_arg = _decode_args_for_fingerprint(pending.arguments)
                    else:
                        blocked_res: Optional[ExecutedToolResult] = None
                        if hooks is not None:
                            from melara.agent_hooks import HookContextData
                            pre = hooks.run_sync(HookContextData("pre_tool_use", working.turn_count, tool_name=pending.name, call_id=pending.call_id, args=parsed_arg))
                            if not pre.allow:
                                reason = pre.reason or messages.CALL_MODEL_TOOL_REJECTED
                                blocked_res = ExecutedToolResult(pending.call_id, pending.name, _encode_value({"error": reason, "rejected": True}), rejected=True, error=reason)
                                emit(CallModelEvent("tool.rejected", working.turn_count, call_id=pending.call_id, tool_name=pending.name, payload=blocked_res))
                            elif pre.has_updated_args:
                                revalidated, val_err = _revalidate_updated_args(tool, pre.updated_args)
                                if val_err is not None:
                                    blocked_res = ExecutedToolResult(pending.call_id, pending.name, _encode_value({"error": val_err}), error=val_err)
                                    fp_arg = pre.updated_args
                                    emit(CallModelEvent("tool.result", working.turn_count, call_id=pending.call_id, tool_name=pending.name, payload=blocked_res))
                                else:
                                    exec_arg = revalidated
                        if blocked_res is not None:
                            res = blocked_res
                        else:
                            res = _execute_tool_sync(tool, pending, exec_arg, working.turn_count, emit)
                            if hooks is not None:
                                from melara.agent_hooks import HookContextData
                                hooks.run_sync(HookContextData("post_tool_use", working.turn_count, tool_name=pending.name, call_id=pending.call_id, args=exec_arg, result=res))
                            fp_arg = exec_arg
                    working.unsent_outputs.append(res)
                    all_tool_results.append(res)
                    if doom_loop is not None and doom_loop.record(pending.name, fp_arg, res.error) and doom_tripped_tool is None:
                        doom_tripped_tool = pending.name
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
            validated_pair = validated_outputs.get(pending.call_id)
            if validated_pair is not None:
                out_str, out_err = validated_pair
                res = ExecutedToolResult(pending.call_id, pending.name, out_str, error=out_err)
                working.unsent_outputs.append(res)
                all_tool_results.append(res)
                emit(CallModelEvent("tool.result", working.turn_count, call_id=pending.call_id, tool_name=pending.name, payload=res))
            else:
                remaining_outputs.append(pending)
        working.pending_tool_outputs = remaining_outputs

        if doom_tripped_tool is not None:
            doom_msg = messages.DOOM_LOOP_STOPPED.format(tool=doom_tripped_tool)
            stopped_pending = _finalize_pending_for_doom_loop(working.pending_approvals, working.pending_tool_outputs, doom_msg)
            for item in stopped_pending:
                working.unsent_outputs.append(item)
                all_tool_results.append(item)
                ev_type = "tool.rejected" if item.rejected else "tool.result"
                emit(CallModelEvent(ev_type, working.turn_count, call_id=item.call_id, tool_name=item.name, payload=item))
            working.pending_approvals = []
            working.pending_tool_outputs = []
            for item in working.unsent_outputs:
                working.input.append(_output_item(item))
            working.unsent_outputs = []
            working.status = "stopped"
            emit(CallModelEvent("turn.end", working.turn_count, payload=doom_msg))
            return CallModelResult(
                status="stopped",
                text="",
                reasoning="",
                response=None,
                pending_approvals=[],
                pending_tool_outputs=[],
                tool_results=all_tool_results,
                turns=working.turn_count,
                total_tokens=0,
                state=copy.deepcopy(working),
                _sdk=sdk,
                _kwargs=saved_kwargs,
            )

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
    active_tool_choice = tool_choice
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
            tool_choice=active_tool_choice,
            parallel_tool_calls=parallel_tool_calls,
            use_stream=use_stream,
        )
        if _is_forced_tool_choice(active_tool_choice):
            active_tool_choice = None
            saved_kwargs["tool_choice"] = None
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
            item_id_to_call_id: Dict[str, str] = {}
            pending_stream_calls: Dict[str, Dict[str, Any]] = {}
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
                    elif ev_type == "response.output_item.added" and isinstance(ev.get("item"), dict):
                        added = ev["item"]
                        if added.get("type") == "function_call":
                            item_id = added.get("id")
                            call_id = added.get("call_id") or item_id
                            if isinstance(item_id, str) and isinstance(call_id, str):
                                item_id_to_call_id[item_id] = call_id
                            key = item_id if isinstance(item_id, str) else (call_id if isinstance(call_id, str) else "")
                            if key:
                                pending_stream_calls[key] = {
                                    "type": "function_call",
                                    "id": key,
                                    "call_id": call_id or key,
                                    "name": str(added.get("name") or ""),
                                    "arguments": str(added.get("arguments") or ""),
                                }
                    elif ev_type == "response.function_call_arguments.delta":
                        delta = ev.get("delta")
                        if isinstance(delta, str):
                            raw_item_id = ev.get("item_id")
                            resolved_call_id = (
                                ev.get("call_id")
                                or (item_id_to_call_id.get(raw_item_id) if isinstance(raw_item_id, str) else None)
                                or raw_item_id
                            )
                            key = raw_item_id if isinstance(raw_item_id, str) else (resolved_call_id if isinstance(resolved_call_id, str) else "")
                            if key:
                                entry = pending_stream_calls.setdefault(
                                    key,
                                    {
                                        "type": "function_call",
                                        "id": key,
                                        "call_id": resolved_call_id or key,
                                        "name": str(ev.get("name") or ""),
                                        "arguments": "",
                                    },
                                )
                                entry["arguments"] = str(entry.get("arguments") or "") + delta
                            emit(CallModelEvent("tool.args_delta", working.turn_count, delta=delta, call_id=resolved_call_id))
                    elif ev_type == "response.function_call_arguments.done":
                        raw_item_id = ev.get("item_id")
                        resolved_call_id = (
                            ev.get("call_id")
                            or (item_id_to_call_id.get(raw_item_id) if isinstance(raw_item_id, str) else None)
                            or raw_item_id
                        )
                        key = raw_item_id if isinstance(raw_item_id, str) else (resolved_call_id if isinstance(resolved_call_id, str) else "")
                        if key:
                            entry = pending_stream_calls.setdefault(
                                key,
                                {
                                    "type": "function_call",
                                    "id": key,
                                    "call_id": resolved_call_id or key,
                                    "name": "",
                                    "arguments": "",
                                },
                            )
                            if isinstance(ev.get("name"), str) and ev["name"]:
                                entry["name"] = ev["name"]
                            if isinstance(ev.get("arguments"), str):
                                entry["arguments"] = ev["arguments"]
                            entry["_done"] = True
                    elif ev_type == "response.output_item.done" and isinstance(ev.get("item"), dict):
                        done_item = ev["item"]
                        output_items.append(done_item)
                        done_key = done_item.get("id") or done_item.get("call_id")
                        if isinstance(done_key, str):
                            pending_stream_calls.pop(done_key, None)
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
                if any(not item.get("_done") for item in pending_stream_calls.values()):
                    turn_resp = {"status": "incomplete", "output": output_items}
                else:
                    for pending_item in pending_stream_calls.values():
                        pending_item.pop("_done", None)
                        output_items.append(pending_item)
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
        calls = _extract_function_calls(items)
        resp_status = str(turn_resp.get("status") or "completed")

        if resp_status != "completed":
            working.input.extend(item for item in items if item.get("type") != "function_call")
            working.status = "incomplete" if resp_status == "incomplete" else "failed"
            emit(CallModelEvent("turn.end", working.turn_count, payload=resp_status))
            break
        working.input.extend(items)
        if not calls:
            working.status = "completed"
            emit(CallModelEvent("turn.end", working.turn_count, payload=resp_status))
            if any(cond(StopContext(working.turn_count, total_tokens, resp_status, all_tool_results)) for cond in (stop_when or ())):
                working.status = "stopped"
            break

        approvals: List[PendingToolCall] = []
        manual_outputs: List[PendingToolCall] = []
        auto_outputs: List[ExecutedToolResult] = []
        doom_tripped_tool = None
        for call in calls:
            _check_cancelled(cancel_event)
            tool = tool_map.get(call.name)
            if tool is None:
                err_text = messages.CALL_MODEL_TOOL_NOT_FOUND.format(name=call.name)
                res = ExecutedToolResult(call.call_id, call.name, _encode_value({"error": err_text}), error=err_text)
                auto_outputs.append(res)
                all_tool_results.append(res)
                emit(CallModelEvent("tool.result", working.turn_count, call_id=call.call_id, tool_name=call.name, payload=res))
                if doom_loop is not None and doom_loop.record(call.name, _decode_args_for_fingerprint(call.arguments), res.error) and doom_tripped_tool is None:
                    doom_tripped_tool = call.name
                continue
            parsed_arg, arg_err = _parse_and_validate_args(tool, call.arguments)
            if arg_err is not None:
                res = ExecutedToolResult(call.call_id, call.name, _encode_value({"error": arg_err}), error=arg_err)
                auto_outputs.append(res)
                all_tool_results.append(res)
                emit(CallModelEvent("tool.result", working.turn_count, call_id=call.call_id, tool_name=call.name, payload=res))
                if doom_loop is not None and doom_loop.record(call.name, _decode_args_for_fingerprint(call.arguments), res.error) and doom_tripped_tool is None:
                    doom_tripped_tool = call.name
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
            exec_arg = parsed_arg
            if hooks is not None:
                from melara.agent_hooks import HookContextData
                pre = hooks.run_sync(HookContextData("pre_tool_use", working.turn_count, tool_name=call.name, call_id=call.call_id, args=parsed_arg))
                if not pre.allow:
                    reason = pre.reason or messages.CALL_MODEL_TOOL_REJECTED
                    res = ExecutedToolResult(call.call_id, call.name, _encode_value({"error": reason, "rejected": True}), rejected=True, error=reason)
                    auto_outputs.append(res)
                    all_tool_results.append(res)
                    emit(CallModelEvent("tool.rejected", working.turn_count, call_id=call.call_id, tool_name=call.name, payload=res))
                    if doom_loop is not None and doom_loop.record(call.name, parsed_arg, res.error) and doom_tripped_tool is None:
                        doom_tripped_tool = call.name
                    continue
                if pre.has_updated_args:
                    revalidated, val_err = _revalidate_updated_args(tool, pre.updated_args)
                    if val_err is not None:
                        res = ExecutedToolResult(call.call_id, call.name, _encode_value({"error": val_err}), error=val_err)
                        auto_outputs.append(res)
                        all_tool_results.append(res)
                        emit(CallModelEvent("tool.result", working.turn_count, call_id=call.call_id, tool_name=call.name, payload=res))
                        if doom_loop is not None and doom_loop.record(call.name, pre.updated_args, res.error) and doom_tripped_tool is None:
                            doom_tripped_tool = call.name
                        continue
                    exec_arg = revalidated
            res = _execute_tool_sync(tool, call, exec_arg, working.turn_count, emit)
            if hooks is not None:
                from melara.agent_hooks import HookContextData
                hooks.run_sync(HookContextData("post_tool_use", working.turn_count, tool_name=call.name, call_id=call.call_id, args=exec_arg, result=res))
            auto_outputs.append(res)
            all_tool_results.append(res)
            if doom_loop is not None and doom_loop.record(call.name, exec_arg, res.error) and doom_tripped_tool is None:
                doom_tripped_tool = call.name

        if doom_tripped_tool is not None:
            doom_msg = messages.DOOM_LOOP_STOPPED.format(tool=doom_tripped_tool)
            stopped_pending = _finalize_pending_for_doom_loop(approvals, manual_outputs, doom_msg)
            for item in stopped_pending:
                auto_outputs.append(item)
                all_tool_results.append(item)
                ev_type = "tool.rejected" if item.rejected else "tool.result"
                emit(CallModelEvent(ev_type, working.turn_count, call_id=item.call_id, tool_name=item.name, payload=item))
            working.input.extend(_output_item(out) for out in auto_outputs)
            working.status = "stopped"
            emit(CallModelEvent("turn.end", working.turn_count, payload=doom_msg))
            return CallModelResult(
                status="stopped",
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
    tools: Optional[Sequence[CallModelTool]] = None,
    tool_choice: Optional[Union[str, Mapping[str, Any]]] = None,
    parallel_tool_calls: Optional[bool] = None,
    max_turns: int = 10,
    stop_when: Optional[Sequence[StopCondition]] = None,
    stream: bool = False,
    on_event: Optional[Callable[[CallModelEvent], Any]] = None,
    state: Optional[ConversationState] = None,
    approve_tool_calls: Optional[Sequence[str]] = None,
    reject_tool_calls: Optional[Union[Sequence[str], Mapping[str, str]]] = None,
    tool_outputs: Optional[Sequence[ToolOutputInput]] = None,
    cancel_event: Optional[Any] = None,
    hooks: Optional[Any] = None,
    doom_loop: Optional[Any] = None,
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
        "tool_choice": tool_choice,
        "parallel_tool_calls": parallel_tool_calls,
        "max_turns": max_turns,
        "stop_when": stop_when,
        "stream": stream,
        "on_event": on_event,
        "cancel_event": cancel_event,
        "hooks": hooks,
        "doom_loop": doom_loop,
        "retries": retries,
        "server_url": server_url,
        "timeout_ms": timeout_ms,
        "http_headers": http_headers,
    }
    tool_map, wire_tools, working, new_items = _init_tools_and_state(
        model=model, prompt=prompt, input_items=input, tools=tools, state=state, append_input=False
    )

    async def emit(ev: CallModelEvent) -> None:
        if on_event is not None:
            res = on_event(ev)
            if inspect.isawaitable(res):
                await res

    all_tool_results: List[ExecutedToolResult] = []
    if hooks is not None and not working.pending_approvals and not working.pending_tool_outputs:
        from melara.agent_hooks import HookContextData
        decision = await hooks.run_async(
            HookContextData("user_prompt_submit", working.turn_count, prompt=_prompt_hook_payload(prompt, input))
        )
        if not decision.allow:
            working.status = "stopped"
            await emit(CallModelEvent("turn.end", working.turn_count, payload=decision.reason))
            return CallModelResult(
                status="stopped",
                text="",
                reasoning="",
                response=None,
                pending_approvals=[],
                pending_tool_outputs=[],
                tool_results=[],
                turns=working.turn_count,
                total_tokens=0,
                state=copy.deepcopy(working),
                _sdk=sdk,
                _kwargs=saved_kwargs,
            )
    if not working.pending_approvals and not working.pending_tool_outputs and new_items:
        working.input.extend(new_items)
    if working.pending_approvals or working.pending_tool_outputs:
        approve_set = set(approve_tool_calls or ())
        reject_map = _normalize_rejections(reject_tool_calls)
        overlap = approve_set & set(reject_map.keys())
        if overlap:
            raise ValueError(messages.CALL_MODEL_TOOL_CONFLICT.format(call_id=sorted(overlap)[0]))
        validated_outputs = _prepare_validated_tool_outputs(tool_outputs)

        doom_tripped_tool: Optional[str] = None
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
                    if doom_loop is not None and doom_loop.record(pending.name, _decode_args_for_fingerprint(pending.arguments), res.error) and doom_tripped_tool is None:
                        doom_tripped_tool = pending.name
                elif tool.execute is None:
                    working.pending_tool_outputs.append(pending)
                else:
                    parsed_arg, arg_err = _parse_and_validate_args(tool, pending.arguments)
                    exec_arg = parsed_arg
                    fp_arg: Any = exec_arg
                    if arg_err is not None:
                        res = ExecutedToolResult(pending.call_id, pending.name, _encode_value({"error": arg_err}), error=arg_err)
                        await emit(CallModelEvent("tool.result", working.turn_count, call_id=pending.call_id, tool_name=pending.name, payload=res))
                        fp_arg = _decode_args_for_fingerprint(pending.arguments)
                    else:
                        blocked_res: Optional[ExecutedToolResult] = None
                        if hooks is not None:
                            from melara.agent_hooks import HookContextData
                            pre = await hooks.run_async(HookContextData("pre_tool_use", working.turn_count, tool_name=pending.name, call_id=pending.call_id, args=parsed_arg))
                            if not pre.allow:
                                reason = pre.reason or messages.CALL_MODEL_TOOL_REJECTED
                                blocked_res = ExecutedToolResult(pending.call_id, pending.name, _encode_value({"error": reason, "rejected": True}), rejected=True, error=reason)
                                await emit(CallModelEvent("tool.rejected", working.turn_count, call_id=pending.call_id, tool_name=pending.name, payload=blocked_res))
                            elif pre.has_updated_args:
                                revalidated, val_err = _revalidate_updated_args(tool, pre.updated_args)
                                if val_err is not None:
                                    blocked_res = ExecutedToolResult(pending.call_id, pending.name, _encode_value({"error": val_err}), error=val_err)
                                    fp_arg = pre.updated_args
                                    await emit(CallModelEvent("tool.result", working.turn_count, call_id=pending.call_id, tool_name=pending.name, payload=blocked_res))
                                else:
                                    exec_arg = revalidated
                        if blocked_res is not None:
                            res = blocked_res
                        else:
                            res = await _execute_tool_async(tool, pending, exec_arg, working.turn_count, emit)
                            if hooks is not None:
                                from melara.agent_hooks import HookContextData
                                await hooks.run_async(HookContextData("post_tool_use", working.turn_count, tool_name=pending.name, call_id=pending.call_id, args=exec_arg, result=res))
                            fp_arg = exec_arg
                    working.unsent_outputs.append(res)
                    all_tool_results.append(res)
                    if doom_loop is not None and doom_loop.record(pending.name, fp_arg, res.error) and doom_tripped_tool is None:
                        doom_tripped_tool = pending.name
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
            validated_pair = validated_outputs.get(pending.call_id)
            if validated_pair is not None:
                out_str, out_err = validated_pair
                res = ExecutedToolResult(pending.call_id, pending.name, out_str, error=out_err)
                working.unsent_outputs.append(res)
                all_tool_results.append(res)
                await emit(CallModelEvent("tool.result", working.turn_count, call_id=pending.call_id, tool_name=pending.name, payload=res))
            else:
                remaining_outputs.append(pending)
        working.pending_tool_outputs = remaining_outputs

        if doom_tripped_tool is not None:
            doom_msg = messages.DOOM_LOOP_STOPPED.format(tool=doom_tripped_tool)
            stopped_pending = _finalize_pending_for_doom_loop(working.pending_approvals, working.pending_tool_outputs, doom_msg)
            for item in stopped_pending:
                working.unsent_outputs.append(item)
                all_tool_results.append(item)
                ev_type = "tool.rejected" if item.rejected else "tool.result"
                await emit(CallModelEvent(ev_type, working.turn_count, call_id=item.call_id, tool_name=item.name, payload=item))
            working.pending_approvals = []
            working.pending_tool_outputs = []
            for item in working.unsent_outputs:
                working.input.append(_output_item(item))
            working.unsent_outputs = []
            working.status = "stopped"
            await emit(CallModelEvent("turn.end", working.turn_count, payload=doom_msg))
            return CallModelResult(
                status="stopped",
                text="",
                reasoning="",
                response=None,
                pending_approvals=[],
                pending_tool_outputs=[],
                tool_results=all_tool_results,
                turns=working.turn_count,
                total_tokens=0,
                state=copy.deepcopy(working),
                _sdk=sdk,
                _kwargs=saved_kwargs,
            )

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
    active_tool_choice = tool_choice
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
            tool_choice=active_tool_choice,
            parallel_tool_calls=parallel_tool_calls,
            use_stream=use_stream,
        )
        if _is_forced_tool_choice(active_tool_choice):
            active_tool_choice = None
            saved_kwargs["tool_choice"] = None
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
            item_id_to_call_id: Dict[str, str] = {}
            pending_stream_calls: Dict[str, Dict[str, Any]] = {}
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
                    elif ev_type == "response.output_item.added" and isinstance(ev.get("item"), dict):
                        added = ev["item"]
                        if added.get("type") == "function_call":
                            item_id = added.get("id")
                            call_id = added.get("call_id") or item_id
                            if isinstance(item_id, str) and isinstance(call_id, str):
                                item_id_to_call_id[item_id] = call_id
                            key = item_id if isinstance(item_id, str) else (call_id if isinstance(call_id, str) else "")
                            if key:
                                pending_stream_calls[key] = {
                                    "type": "function_call",
                                    "id": key,
                                    "call_id": call_id or key,
                                    "name": str(added.get("name") or ""),
                                    "arguments": str(added.get("arguments") or ""),
                                }
                    elif ev_type == "response.function_call_arguments.delta":
                        delta = ev.get("delta")
                        if isinstance(delta, str):
                            raw_item_id = ev.get("item_id")
                            resolved_call_id = (
                                ev.get("call_id")
                                or (item_id_to_call_id.get(raw_item_id) if isinstance(raw_item_id, str) else None)
                                or raw_item_id
                            )
                            key = raw_item_id if isinstance(raw_item_id, str) else (resolved_call_id if isinstance(resolved_call_id, str) else "")
                            if key:
                                entry = pending_stream_calls.setdefault(
                                    key,
                                    {
                                        "type": "function_call",
                                        "id": key,
                                        "call_id": resolved_call_id or key,
                                        "name": str(ev.get("name") or ""),
                                        "arguments": "",
                                    },
                                )
                                entry["arguments"] = str(entry.get("arguments") or "") + delta
                            await emit(CallModelEvent("tool.args_delta", working.turn_count, delta=delta, call_id=resolved_call_id))
                    elif ev_type == "response.function_call_arguments.done":
                        raw_item_id = ev.get("item_id")
                        resolved_call_id = (
                            ev.get("call_id")
                            or (item_id_to_call_id.get(raw_item_id) if isinstance(raw_item_id, str) else None)
                            or raw_item_id
                        )
                        key = raw_item_id if isinstance(raw_item_id, str) else (resolved_call_id if isinstance(resolved_call_id, str) else "")
                        if key:
                            entry = pending_stream_calls.setdefault(
                                key,
                                {
                                    "type": "function_call",
                                    "id": key,
                                    "call_id": resolved_call_id or key,
                                    "name": "",
                                    "arguments": "",
                                },
                            )
                            if isinstance(ev.get("name"), str) and ev["name"]:
                                entry["name"] = ev["name"]
                            if isinstance(ev.get("arguments"), str):
                                entry["arguments"] = ev["arguments"]
                            entry["_done"] = True
                    elif ev_type == "response.output_item.done" and isinstance(ev.get("item"), dict):
                        done_item = ev["item"]
                        output_items.append(done_item)
                        done_key = done_item.get("id") or done_item.get("call_id")
                        if isinstance(done_key, str):
                            pending_stream_calls.pop(done_key, None)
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
                if any(not item.get("_done") for item in pending_stream_calls.values()):
                    turn_resp = {"status": "incomplete", "output": output_items}
                else:
                    for pending_item in pending_stream_calls.values():
                        pending_item.pop("_done", None)
                        output_items.append(pending_item)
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
        calls = _extract_function_calls(items)
        resp_status = str(turn_resp.get("status") or "completed")

        if resp_status != "completed":
            working.input.extend(item for item in items if item.get("type") != "function_call")
            working.status = "incomplete" if resp_status == "incomplete" else "failed"
            await emit(CallModelEvent("turn.end", working.turn_count, payload=resp_status))
            break
        working.input.extend(items)
        if not calls:
            working.status = "completed"
            await emit(CallModelEvent("turn.end", working.turn_count, payload=resp_status))
            if any(cond(StopContext(working.turn_count, total_tokens, resp_status, all_tool_results)) for cond in (stop_when or ())):
                working.status = "stopped"
            break

        approvals: List[PendingToolCall] = []
        manual_outputs: List[PendingToolCall] = []
        ordered_slots: List[Optional[ExecutedToolResult]] = [None] * len(calls)
        doom_entries: Dict[int, tuple[str, Any]] = {}
        runnable_tasks: List[tuple[int, AgentTool, PendingToolCall, Any]] = []
        for idx, call in enumerate(calls):
            _check_cancelled(cancel_event)
            tool = tool_map.get(call.name)
            if tool is None:
                err_text = messages.CALL_MODEL_TOOL_NOT_FOUND.format(name=call.name)
                res = ExecutedToolResult(call.call_id, call.name, _encode_value({"error": err_text}), error=err_text)
                ordered_slots[idx] = res
                doom_entries[idx] = (call.name, _decode_args_for_fingerprint(call.arguments))
                await emit(CallModelEvent("tool.result", working.turn_count, call_id=call.call_id, tool_name=call.name, payload=res))
                continue
            parsed_arg, arg_err = _parse_and_validate_args(tool, call.arguments)
            if arg_err is not None:
                res = ExecutedToolResult(call.call_id, call.name, _encode_value({"error": arg_err}), error=arg_err)
                ordered_slots[idx] = res
                doom_entries[idx] = (call.name, _decode_args_for_fingerprint(call.arguments))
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
            exec_arg = parsed_arg
            if hooks is not None:
                from melara.agent_hooks import HookContextData
                pre = await hooks.run_async(HookContextData("pre_tool_use", working.turn_count, tool_name=call.name, call_id=call.call_id, args=parsed_arg))
                if not pre.allow:
                    reason = pre.reason or messages.CALL_MODEL_TOOL_REJECTED
                    res = ExecutedToolResult(call.call_id, call.name, _encode_value({"error": reason, "rejected": True}), rejected=True, error=reason)
                    ordered_slots[idx] = res
                    doom_entries[idx] = (call.name, parsed_arg)
                    await emit(CallModelEvent("tool.rejected", working.turn_count, call_id=call.call_id, tool_name=call.name, payload=res))
                    continue
                if pre.has_updated_args:
                    revalidated, val_err = _revalidate_updated_args(tool, pre.updated_args)
                    if val_err is not None:
                        res = ExecutedToolResult(call.call_id, call.name, _encode_value({"error": val_err}), error=val_err)
                        ordered_slots[idx] = res
                        doom_entries[idx] = (call.name, pre.updated_args)
                        await emit(CallModelEvent("tool.result", working.turn_count, call_id=call.call_id, tool_name=call.name, payload=res))
                        continue
                    exec_arg = revalidated
            runnable_tasks.append((idx, tool, call, exec_arg))

        if runnable_tasks:
            executed_results = await asyncio.gather(
                *(
                    _execute_tool_async(tool, call, parsed_arg, working.turn_count, emit)
                    for _idx, tool, call, parsed_arg in runnable_tasks
                )
            )
            for (idx, _tool, call, parsed_arg), res in zip(runnable_tasks, executed_results):
                if hooks is not None:
                    from melara.agent_hooks import HookContextData
                    await hooks.run_async(HookContextData("post_tool_use", working.turn_count, tool_name=call.name, call_id=call.call_id, args=parsed_arg, result=res))
                ordered_slots[idx] = res
                doom_entries[idx] = (call.name, parsed_arg)

        auto_outputs: List[ExecutedToolResult] = [res for res in ordered_slots if res is not None]
        all_tool_results.extend(auto_outputs)
        if doom_loop is not None:
            tripped_tool = None
            for idx in range(len(calls)):
                slot = ordered_slots[idx]
                meta = doom_entries.get(idx)
                if slot is not None and meta is not None:
                    if doom_loop.record(meta[0], meta[1], slot.error) and tripped_tool is None:
                        tripped_tool = meta[0]
            if tripped_tool is not None:
                doom_msg = messages.DOOM_LOOP_STOPPED.format(tool=tripped_tool)
                stopped_pending = _finalize_pending_for_doom_loop(approvals, manual_outputs, doom_msg)
                for item in stopped_pending:
                    auto_outputs.append(item)
                    all_tool_results.append(item)
                    ev_type = "tool.rejected" if item.rejected else "tool.result"
                    await emit(CallModelEvent(ev_type, working.turn_count, call_id=item.call_id, tool_name=item.name, payload=item))
                working.input.extend(_output_item(out) for out in auto_outputs)
                working.status = "stopped"
                await emit(CallModelEvent("turn.end", working.turn_count, payload=doom_msg))
                return CallModelResult(
                    status="stopped",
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

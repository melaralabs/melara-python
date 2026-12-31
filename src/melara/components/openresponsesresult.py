from __future__ import annotations
from .alignment import Alignment, AlignmentTypedDict
from .apierrortype import APIErrorType
from .applypatchservertool import ApplyPatchServerTool, ApplyPatchServerToolTypedDict
from .baseinputs_union import BaseInputsUnion, BaseInputsUnionTypedDict
from .basereasoningconfig import BaseReasoningConfig, BaseReasoningConfigTypedDict
from .codeinterpreterservertool import (
    CodeInterpreterServerTool,
    CodeInterpreterServerToolTypedDict,
)
from .localshelltool import LocalShellTool, LocalShellToolTypedDict
from .computeruseservertool import ComputerUseServerTool, ComputerUseServerToolTypedDict
from .customtool import CustomTool, CustomToolTypedDict
from .filesearchservertool import FileSearchServerTool, FileSearchServerToolTypedDict
from .imagegenerationservertool import (
    ImageGenerationServerTool,
    ImageGenerationServerToolTypedDict,
)
from .incompletedetails import IncompleteDetails, IncompleteDetailsTypedDict
from .legacy_websearchservertool import (
    LegacyWebSearchServerTool,
    LegacyWebSearchServerToolTypedDict,
)
from .mcpservertool import McpServerTool, McpServerToolTypedDict
from .namespacetool import NamespaceTool, NamespaceToolTypedDict
from .openairesponsesresponsestatus import OpenAIResponsesResponseStatus
from .openairesponsestoolchoice_union import (
    OpenAIResponsesToolChoiceUnion,
    OpenAIResponsesToolChoiceUnionTypedDict,
)
from .openresponseserrorfield import (
    OpenResponsesErrorField,
    OpenResponsesErrorFieldTypedDict,
)
from .outputitems import OutputItems, OutputItemsTypedDict
from .preview_20250311_websearchservertool import (
    Preview20250311WebSearchServerTool,
    Preview20250311WebSearchServerToolTypedDict,
)
from .preview_websearchservertool import (
    PreviewWebSearchServerTool,
    PreviewWebSearchServerToolTypedDict,
)
from .promptcacheoptions import PromptCacheOptions, PromptCacheOptionsTypedDict
from .servertoolusedetails import ServerToolUseDetails, ServerToolUseDetailsTypedDict
from .shellservertool import ShellServerTool, ShellServerToolTypedDict
from .storedprompttemplate import StoredPromptTemplate, StoredPromptTemplateTypedDict
from .textextendedconfig import TextExtendedConfig, TextExtendedConfigTypedDict
from .truncation import Truncation
from .websearchservertool import WebSearchServerTool, WebSearchServerToolTypedDict
from functools import partial
from melara.types import (
    BaseModel,
    Nullable,
    OptionalNullable,
    UNSET,
    UNSET_SENTINEL,
    UnrecognizedStr,
)
from melara.utils.unions import parse_open_union
import pydantic
from pydantic import ConfigDict, model_serializer
from pydantic.functional_validators import BeforeValidator
from typing import Any, Dict, List, Literal, Optional, Union
from typing_extensions import Annotated, NotRequired, TypeAliasType, TypedDict


OpenResponsesResultObject = Literal["response",]


OpenResponsesResultType = Literal["function",]


OpenResponsesResultAllowedCaller = Union[
    Literal[
        "direct",
        "programmatic",
    ],
    UnrecognizedStr,
]


class OpenResponsesResultToolFunctionTypedDict(TypedDict):
    r"""Function tool definition"""

    name: str
    parameters: Nullable[Dict[str, Any]]
    type: OpenResponsesResultType
    description: NotRequired[Nullable[str]]
    strict: NotRequired[Nullable[bool]]
    allowed_callers: NotRequired[Nullable[List[OpenResponsesResultAllowedCaller]]]
    async_: NotRequired[bool]
    r"""Lets the model keep working after calling this tool instead of waiting for its output. The tool is still executed by the client; return the result in a later request as a `function_call_output` with the original `call_id`. Only honored by providers whose Responses API supports async tools; ignored elsewhere."""
    defer_loading: NotRequired[bool]
    r"""Provider-specific metadata. Support depends on the selected model."""
    output_schema: NotRequired[Nullable[Dict[str, Any]]]


class OpenResponsesResultToolFunction(BaseModel):
    r"""Function tool definition"""

    name: str

    parameters: Nullable[Dict[str, Any]]

    type: OpenResponsesResultType

    description: OptionalNullable[str] = UNSET

    strict: OptionalNullable[bool] = UNSET

    allowed_callers: OptionalNullable[List[OpenResponsesResultAllowedCaller]] = UNSET

    async_: Annotated[Optional[bool], pydantic.Field(alias="async")] = None
    r"""Lets the model keep working after calling this tool instead of waiting for its output. The tool is still executed by the client; return the result in a later request as a `function_call_output` with the original `call_id`. Only honored by providers whose Responses API supports async tools; ignored elsewhere."""

    defer_loading: Optional[bool] = None
    r"""Provider-specific metadata. Support depends on the selected model."""

    output_schema: OptionalNullable[Dict[str, Any]] = UNSET

    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(
            [
                "description",
                "strict",
                "allowed_callers",
                "async",
                "defer_loading",
                "output_schema",
            ]
        )
        nullable_fields = set(
            ["description", "parameters", "strict", "allowed_callers", "output_schema"]
        )
        serialized = handler(self)
        m = {}

        for n, f in type(self).model_fields.items():
            k = f.alias or n
            val = serialized.get(k, serialized.get(n))
            is_nullable_and_explicitly_set = (
                k in nullable_fields
                and (self.__pydantic_fields_set__.intersection({n}))  # pylint: disable=no-member
            )

            if val != UNSET_SENTINEL:
                if (
                    val is not None
                    or k not in optional_fields
                    or is_nullable_and_explicitly_set
                ):
                    m[k] = val

        return m


OpenResponsesResultToolUnionTypedDict = TypeAliasType(
    "OpenResponsesResultToolUnionTypedDict",
    Union[
        LocalShellToolTypedDict,
        ApplyPatchServerToolTypedDict,
        ShellServerToolTypedDict,
        CodeInterpreterServerToolTypedDict,
        NamespaceToolTypedDict,
        ComputerUseServerToolTypedDict,
        FileSearchServerToolTypedDict,
        CustomToolTypedDict,
        LegacyWebSearchServerToolTypedDict,
        McpServerToolTypedDict,
        WebSearchServerToolTypedDict,
        OpenResponsesResultToolFunctionTypedDict,
        Preview20250311WebSearchServerToolTypedDict,
        PreviewWebSearchServerToolTypedDict,
        ImageGenerationServerToolTypedDict,
    ],
)


class UnknownOpenResponsesResultToolUnion(BaseModel):
    r"""A OpenResponsesResultToolUnion variant the SDK doesn't recognize. Preserves the raw payload."""

    type: Literal["UNKNOWN"] = "UNKNOWN"
    raw: Any
    is_unknown: Literal[True] = True

    model_config = ConfigDict(frozen=True)


_OPEN_RESPONSES_RESULT_TOOL_UNION_VARIANTS: dict[str, Any] = {
    "function": OpenResponsesResultToolFunction,
    "web_search_preview": PreviewWebSearchServerTool,
    "web_search_preview_2025_03_11": Preview20250311WebSearchServerTool,
    "web_search": LegacyWebSearchServerTool,
    "web_search_2025_08_26": WebSearchServerTool,
    "file_search": FileSearchServerTool,
    "computer_use_preview": ComputerUseServerTool,
    "code_interpreter": CodeInterpreterServerTool,
    "mcp": McpServerTool,
    "image_generation": ImageGenerationServerTool,
    "local_shell": LocalShellTool,
    "shell": ShellServerTool,
    "apply_patch": ApplyPatchServerTool,
    "custom": CustomTool,
    "namespace": NamespaceTool,
}


OpenResponsesResultToolUnion = Annotated[
    Union[
        OpenResponsesResultToolFunction,
        PreviewWebSearchServerTool,
        Preview20250311WebSearchServerTool,
        LegacyWebSearchServerTool,
        WebSearchServerTool,
        FileSearchServerTool,
        ComputerUseServerTool,
        CodeInterpreterServerTool,
        McpServerTool,
        ImageGenerationServerTool,
        LocalShellTool,
        ShellServerTool,
        ApplyPatchServerTool,
        CustomTool,
        NamespaceTool,
        UnknownOpenResponsesResultToolUnion,
    ],
    BeforeValidator(
        partial(
            parse_open_union,
            disc_key="type",
            variants=_OPEN_RESPONSES_RESULT_TOOL_UNION_VARIANTS,
            unknown_cls=UnknownOpenResponsesResultToolUnion,
            union_name="OpenResponsesResultToolUnion",
        )
    ),
]


from .chatusage import CacheWriteTokensDetails, CacheWriteTokensDetailsTypedDict


class InputTokensDetailsTypedDict(TypedDict):
    cached_tokens: NotRequired[int]
    cache_write_tokens: NotRequired[Nullable[int]]
    cache_write_tokens_details: NotRequired[Nullable[CacheWriteTokensDetailsTypedDict]]


class InputTokensDetails(BaseModel):
    cached_tokens: int = 0

    cache_write_tokens: OptionalNullable[int] = UNSET

    cache_write_tokens_details: OptionalNullable[CacheWriteTokensDetails] = UNSET

    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(["cache_write_tokens", "cache_write_tokens_details"])
        nullable_fields = set(["cache_write_tokens", "cache_write_tokens_details"])
        serialized = handler(self)
        m = {}

        for n, f in type(self).model_fields.items():
            k = f.alias or n
            val = serialized.get(k, serialized.get(n))
            is_nullable_and_explicitly_set = (
                k in nullable_fields
                and (self.__pydantic_fields_set__.intersection({n}))  # pylint: disable=no-member
            )

            if val != UNSET_SENTINEL:
                if (
                    val is not None
                    or k not in optional_fields
                    or is_nullable_and_explicitly_set
                ):
                    m[k] = val

        return m


class OutputTokensDetailsTypedDict(TypedDict):
    reasoning_tokens: NotRequired[Nullable[int]]


class OutputTokensDetails(BaseModel):
    reasoning_tokens: Optional[int] = None


class UsageCostDetailsTypedDict(TypedDict):
    upstream_inference_input_cost: float
    upstream_inference_output_cost: float
    server_tool_cost: NotRequired[Nullable[float]]
    r"""Metered server-tool execution cost (for example, shell sandbox time) billed for this request, in USD. Matches the billed checkpoint and settlement amounts exactly. 0 when a metered server tool ran but settled at zero dollars; absent when no metered server tool ran."""
    upstream_inference_cost: NotRequired[Nullable[float]]


class UsageCostDetails(BaseModel):
    upstream_inference_input_cost: float

    upstream_inference_output_cost: float

    server_tool_cost: OptionalNullable[float] = UNSET
    r"""Metered server-tool execution cost (for example, shell sandbox time) billed for this request, in USD. Matches the billed checkpoint and settlement amounts exactly. 0 when a metered server tool ran but settled at zero dollars; absent when no metered server tool ran."""

    upstream_inference_cost: OptionalNullable[float] = UNSET

    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(["server_tool_cost", "upstream_inference_cost"])
        nullable_fields = set(["server_tool_cost", "upstream_inference_cost"])
        serialized = handler(self)
        m = {}

        for n, f in type(self).model_fields.items():
            k = f.alias or n
            val = serialized.get(k, serialized.get(n))
            is_nullable_and_explicitly_set = (
                k in nullable_fields
                and (self.__pydantic_fields_set__.intersection({n}))  # pylint: disable=no-member
            )

            if val != UNSET_SENTINEL:
                if (
                    val is not None
                    or k not in optional_fields
                    or is_nullable_and_explicitly_set
                ):
                    m[k] = val

        return m


class UsageTypedDict(TypedDict):
    input_tokens: int
    input_tokens_details: NotRequired[Nullable[InputTokensDetailsTypedDict]]
    output_tokens: int
    output_tokens_details: NotRequired[Nullable[OutputTokensDetailsTypedDict]]
    total_tokens: int
    cost: NotRequired[Nullable[float]]
    r"""Cost of the completion"""
    cost_details: NotRequired[UsageCostDetailsTypedDict]
    is_byok: NotRequired[bool]
    r"""Whether a request was made using a Bring Your Own Key configuration"""
    server_tool_use_details: NotRequired[Nullable[ServerToolUseDetailsTypedDict]]
    r"""Usage for server-side tool execution (e.g., web search)"""


class Usage(BaseModel):
    input_tokens: int

    input_tokens_details: OptionalNullable[InputTokensDetails] = UNSET

    output_tokens: int

    output_tokens_details: OptionalNullable[OutputTokensDetails] = UNSET

    total_tokens: int

    cost: OptionalNullable[float] = UNSET
    r"""Cost of the completion"""

    cost_details: Optional[UsageCostDetails] = None

    is_byok: Optional[bool] = None
    r"""Whether a request was made using a Bring Your Own Key configuration"""

    server_tool_use_details: OptionalNullable[ServerToolUseDetails] = UNSET
    r"""Usage for server-side tool execution (e.g., web search)"""

    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(
            ["input_tokens_details", "output_tokens_details", "cost", "cost_details", "is_byok", "server_tool_use_details"]
        )
        nullable_fields = set(["input_tokens_details", "output_tokens_details", "cost", "server_tool_use_details"])
        serialized = handler(self)
        m = {}

        for n, f in type(self).model_fields.items():
            k = f.alias or n
            val = serialized.get(k, serialized.get(n))
            is_nullable_and_explicitly_set = (
                k in nullable_fields
                and (self.__pydantic_fields_set__.intersection({n}))  # pylint: disable=no-member
            )

            if val != UNSET_SENTINEL:
                if (
                    val is not None
                    or k not in optional_fields
                    or is_nullable_and_explicitly_set
                ):
                    m[k] = val

        return m


class OpenResponsesResultTypedDict(TypedDict):
    r"""Complete non-streaming response from the Responses API"""

    completed_at: NotRequired[Nullable[int]]
    created_at: int
    error: NotRequired[Nullable[OpenResponsesErrorFieldTypedDict]]
    r"""Error of a failed response; `metadata` carries Melara-specific details."""
    frequency_penalty: NotRequired[Nullable[float]]
    id: str
    incomplete_details: NotRequired[Nullable[IncompleteDetailsTypedDict]]
    instructions: NotRequired[Nullable[BaseInputsUnionTypedDict]]
    metadata: NotRequired[Nullable[Dict[str, str]]]
    r"""Metadata key-value pairs for the request. Keys must be ≤64 characters and cannot contain brackets. Values must be ≤512 characters. Maximum 16 pairs allowed."""
    model: str
    object: OpenResponsesResultObject
    output: List[OutputItemsTypedDict]
    parallel_tool_calls: NotRequired[Nullable[bool]]
    presence_penalty: NotRequired[Nullable[float]]
    status: OpenAIResponsesResponseStatus
    temperature: NotRequired[Nullable[float]]
    tool_choice: NotRequired[Nullable[OpenAIResponsesToolChoiceUnionTypedDict]]
    tools: NotRequired[Nullable[List[OpenResponsesResultToolUnionTypedDict]]]
    top_p: NotRequired[Nullable[float]]
    background: NotRequired[Nullable[bool]]
    max_output_tokens: NotRequired[Nullable[int]]
    max_tool_calls: NotRequired[Nullable[int]]
    output_text: NotRequired[str]
    previous_response_id: NotRequired[Nullable[str]]
    prompt: NotRequired[Nullable[StoredPromptTemplateTypedDict]]
    prompt_cache_key: NotRequired[Nullable[str]]
    prompt_cache_options: NotRequired[Nullable[PromptCacheOptionsTypedDict]]
    r"""Request-level prompt-cache controls. `mode: \"explicit\"` disables OpenAI-managed breakpoints so only blocks marked with `prompt_cache_breakpoint` are cached. Only supported by OpenAI GPT-5.6 and newer."""
    reasoning: NotRequired[Nullable[BaseReasoningConfigTypedDict]]
    safety_identifier: NotRequired[Nullable[str]]
    service_tier: NotRequired[Nullable[str]]
    store: NotRequired[Nullable[bool]]
    text: NotRequired[Nullable[TextExtendedConfigTypedDict]]
    r"""Text output configuration including format and verbosity"""
    top_logprobs: NotRequired[int]
    truncation: NotRequired[Nullable[Truncation]]
    usage: NotRequired[Nullable[UsageTypedDict]]
    r"""Token usage information for the response"""
    user: NotRequired[Nullable[str]]
    alignment: NotRequired[AlignmentTypedDict]
    r"""Beta. The result of the alignment plugin for this request; the shape may change."""
    error_type: NotRequired[APIErrorType]
    r"""Canonical Melara error type, stable across all API formats"""


class OpenResponsesResult(BaseModel):
    r"""Complete non-streaming response from the Responses API"""

    completed_at: OptionalNullable[int] = UNSET

    created_at: int

    error: OptionalNullable[OpenResponsesErrorField] = UNSET
    r"""Error of a failed response; `metadata` carries Melara-specific details."""

    frequency_penalty: OptionalNullable[float] = UNSET

    id: str

    incomplete_details: OptionalNullable[IncompleteDetails] = UNSET

    instructions: OptionalNullable[BaseInputsUnion] = UNSET

    metadata: OptionalNullable[Dict[str, str]] = UNSET
    r"""Metadata key-value pairs for the request. Keys must be ≤64 characters and cannot contain brackets. Values must be ≤512 characters. Maximum 16 pairs allowed."""

    model: str

    object: OpenResponsesResultObject

    output: List[OutputItems]

    parallel_tool_calls: OptionalNullable[bool] = UNSET

    presence_penalty: OptionalNullable[float] = UNSET

    status: OpenAIResponsesResponseStatus

    temperature: OptionalNullable[float] = UNSET

    tool_choice: OptionalNullable[OpenAIResponsesToolChoiceUnion] = UNSET

    tools: OptionalNullable[List[OpenResponsesResultToolUnion]] = UNSET

    top_p: OptionalNullable[float] = UNSET

    background: OptionalNullable[bool] = UNSET

    max_output_tokens: OptionalNullable[int] = UNSET

    max_tool_calls: OptionalNullable[int] = UNSET

    output_text: Optional[str] = None

    previous_response_id: OptionalNullable[str] = UNSET

    prompt: OptionalNullable[StoredPromptTemplate] = UNSET

    prompt_cache_key: OptionalNullable[str] = UNSET

    prompt_cache_options: OptionalNullable[PromptCacheOptions] = UNSET
    r"""Request-level prompt-cache controls. `mode: \"explicit\"` disables OpenAI-managed breakpoints so only blocks marked with `prompt_cache_breakpoint` are cached. Only supported by OpenAI GPT-5.6 and newer."""

    reasoning: OptionalNullable[BaseReasoningConfig] = UNSET

    safety_identifier: OptionalNullable[str] = UNSET

    service_tier: OptionalNullable[str] = UNSET

    store: OptionalNullable[bool] = UNSET

    text: OptionalNullable[TextExtendedConfig] = UNSET
    r"""Text output configuration including format and verbosity"""

    top_logprobs: Optional[int] = None

    truncation: OptionalNullable[Truncation] = UNSET

    usage: OptionalNullable[Usage] = UNSET
    r"""Token usage information for the response"""

    user: OptionalNullable[str] = UNSET

    alignment: Optional[Alignment] = None
    r"""Beta. The result of the alignment plugin for this request; the shape may change."""

    error_type: Optional[APIErrorType] = None
    r"""Canonical Melara error type, stable across all API formats"""


    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(
            ["completed_at", "error", "frequency_penalty", "incomplete_details", "instructions", "metadata", "parallel_tool_calls", "presence_penalty", "store", "temperature", "text", "tool_choice", "tools", "top_p",
                "background",
                "max_output_tokens",
                "max_tool_calls",
                "output_text",
                "previous_response_id",
                "prompt",
                "prompt_cache_key",
                "prompt_cache_options",
                "reasoning",
                "safety_identifier",
                "service_tier",
                "store",
                "text",
                "top_logprobs",
                "truncation",
                "usage",
                "user",
                "alignment",
                "error_type",
                
            ]
        )
        nullable_fields = set(
            ["completed_at", "error", "frequency_penalty", "incomplete_details", "instructions", "metadata", "parallel_tool_calls", "presence_penalty", "store", "temperature", "text", "tool_choice", "tools", "top_p",
                "background",
                "completed_at",
                "error",
                "frequency_penalty",
                "incomplete_details",
                "instructions",
                "max_output_tokens",
                "max_tool_calls",
                "metadata",
                "presence_penalty",
                "previous_response_id",
                "prompt",
                "prompt_cache_key",
                "prompt_cache_options",
                "reasoning",
                "safety_identifier",
                "service_tier",
                "temperature",
                "top_p",
                "truncation",
                "usage",
                "user",
            ]
        )
        serialized = handler(self)
        m = {}

        for n, f in type(self).model_fields.items():
            k = f.alias or n
            val = serialized.get(k, serialized.get(n))
            is_nullable_and_explicitly_set = (
                k in nullable_fields
                and (self.__pydantic_fields_set__.intersection({n}))  # pylint: disable=no-member
            )

            if val != UNSET_SENTINEL:
                if (
                    val is not None
                    or k not in optional_fields
                    or is_nullable_and_explicitly_set
                ):
                    m[k] = val

        return m


try:
    OpenResponsesResultToolFunction.model_rebuild()
except NameError:
    pass

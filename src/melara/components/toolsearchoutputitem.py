from __future__ import annotations
from .applypatchservertool import ApplyPatchServerTool, ApplyPatchServerToolTypedDict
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
from .legacy_websearchservertool import (
    LegacyWebSearchServerTool,
    LegacyWebSearchServerToolTypedDict,
)
from .mcpservertool import McpServerTool, McpServerToolTypedDict
from .namespacetool import NamespaceTool, NamespaceToolTypedDict
from .preview_20250311_websearchservertool import (
    Preview20250311WebSearchServerTool,
    Preview20250311WebSearchServerToolTypedDict,
)
from .preview_websearchservertool import (
    PreviewWebSearchServerTool,
    PreviewWebSearchServerToolTypedDict,
)
from .shellservertool import ShellServerTool, ShellServerToolTypedDict
from .websearchservertool import WebSearchServerTool, WebSearchServerToolTypedDict
from melara.types import (
    BaseModel,
    Nullable,
    OptionalNullable,
    UNSET,
    UNSET_SENTINEL,
    UnrecognizedStr,
)
import pydantic
from pydantic import ConfigDict, model_serializer
from typing import Any, Dict, List, Literal, Optional, Union
from typing_extensions import Annotated, NotRequired, TypeAliasType, TypedDict


ToolSearchOutputItemExecution = Union[
    Literal[
        "server",
        "client",
    ],
    UnrecognizedStr,
]


ToolSearchOutputItemStatus = Union[
    Literal[
        "in_progress",
        "completed",
        "incomplete",
    ],
    UnrecognizedStr,
]


class ToolSearchOutputItemToolTypedDict(TypedDict):
    type: str


class ToolSearchOutputItemTool(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True, arbitrary_types_allowed=True, extra="allow"
    )
    __pydantic_extra__: Dict[str, Any] = pydantic.Field(init=False)

    type: str

    @property
    def additional_properties(self):
        return self.__pydantic_extra__

    @additional_properties.setter
    def additional_properties(self, value):
        self.__pydantic_extra__ = value  # pyright: ignore[reportIncompatibleVariableOverride]


ToolSearchOutputItemTypeFunction = Literal["function",]


ToolSearchOutputItemAllowedCaller = Union[
    Literal[
        "direct",
        "programmatic",
    ],
    UnrecognizedStr,
]


class ToolSearchOutputItemToolFunctionTypedDict(TypedDict):
    r"""Function tool definition"""

    name: str
    parameters: Nullable[Dict[str, Any]]
    type: ToolSearchOutputItemTypeFunction
    description: NotRequired[Nullable[str]]
    strict: NotRequired[Nullable[bool]]
    allowed_callers: NotRequired[Nullable[List[ToolSearchOutputItemAllowedCaller]]]
    async_: NotRequired[bool]
    r"""Lets the model keep working after calling this tool instead of waiting for its output. The tool is still executed by the client; return the result in a later request as a `function_call_output` with the original `call_id`. Only honored by providers whose Responses API supports async tools; ignored elsewhere."""
    defer_loading: NotRequired[bool]
    r"""Provider-specific metadata. Support depends on the selected model."""
    output_schema: NotRequired[Nullable[Dict[str, Any]]]


class ToolSearchOutputItemToolFunction(BaseModel):
    r"""Function tool definition"""

    name: str

    parameters: Nullable[Dict[str, Any]]

    type: ToolSearchOutputItemTypeFunction

    description: OptionalNullable[str] = UNSET

    strict: OptionalNullable[bool] = UNSET

    allowed_callers: OptionalNullable[List[ToolSearchOutputItemAllowedCaller]] = UNSET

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


ToolSearchOutputItemToolUnionTypedDict = TypeAliasType(
    "ToolSearchOutputItemToolUnionTypedDict",
    Union[
        LocalShellToolTypedDict,
        ApplyPatchServerToolTypedDict,
        ShellServerToolTypedDict,
        
        ToolSearchOutputItemToolTypedDict,
        CodeInterpreterServerToolTypedDict,
        
        
        
        
        
        
        NamespaceToolTypedDict,
        ComputerUseServerToolTypedDict,
        FileSearchServerToolTypedDict,
        CustomToolTypedDict,
        PreviewWebSearchServerToolTypedDict,
        ToolSearchOutputItemToolFunctionTypedDict,
        WebSearchServerToolTypedDict,
        Preview20250311WebSearchServerToolTypedDict,
        LegacyWebSearchServerToolTypedDict,
        McpServerToolTypedDict,
        ImageGenerationServerToolTypedDict,
    ],
)


ToolSearchOutputItemToolUnion = TypeAliasType(
    "ToolSearchOutputItemToolUnion",
    Union[
        LocalShellTool,
        ApplyPatchServerTool,
        ShellServerTool,
        
        ToolSearchOutputItemTool,
        CodeInterpreterServerTool,
        
        
        
        
        
        
        NamespaceTool,
        ComputerUseServerTool,
        FileSearchServerTool,
        CustomTool,
        PreviewWebSearchServerTool,
        ToolSearchOutputItemToolFunction,
        WebSearchServerTool,
        Preview20250311WebSearchServerTool,
        LegacyWebSearchServerTool,
        McpServerTool,
        ImageGenerationServerTool,
    ],
)


TypeToolSearchOutput = Literal["tool_search_output",]


class ToolSearchOutputItemTypedDict(TypedDict):
    r"""The tools a client-executed tool search loaded"""

    call_id: str
    execution: ToolSearchOutputItemExecution
    tools: List[ToolSearchOutputItemToolUnionTypedDict]
    type: TypeToolSearchOutput
    id: NotRequired[Nullable[str]]
    status: NotRequired[Nullable[ToolSearchOutputItemStatus]]


class ToolSearchOutputItem(BaseModel):
    r"""The tools a client-executed tool search loaded"""

    call_id: str

    execution: ToolSearchOutputItemExecution

    tools: List[ToolSearchOutputItemToolUnion]

    type: TypeToolSearchOutput

    id: OptionalNullable[str] = UNSET

    status: OptionalNullable[ToolSearchOutputItemStatus] = UNSET

    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(["id", "status"])
        nullable_fields = set(["id", "status"])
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
    ToolSearchOutputItemToolFunction.model_rebuild()
except NameError:
    pass

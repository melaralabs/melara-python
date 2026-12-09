from __future__ import annotations
from melara.types import BaseModel, UNSET_SENTINEL
import pydantic
from pydantic import ConfigDict, model_serializer
from typing import Any, Dict, List, Literal, Optional, Union
from typing_extensions import Annotated, NotRequired, TypeAliasType, TypedDict


OutputFunctionCallItemStatusInProgress = Literal["in_progress",]


OutputFunctionCallItemStatusIncomplete = Literal["incomplete",]


OutputFunctionCallItemStatusCompleted = Literal["completed",]


OutputFunctionCallItemStatusUnionTypedDict = TypeAliasType(
    "OutputFunctionCallItemStatusUnionTypedDict",
    Union[
        OutputFunctionCallItemStatusCompleted,
        OutputFunctionCallItemStatusIncomplete,
        OutputFunctionCallItemStatusInProgress,
    ],
)


OutputFunctionCallItemStatusUnion = TypeAliasType(
    "OutputFunctionCallItemStatusUnion",
    Union[
        OutputFunctionCallItemStatusCompleted,
        OutputFunctionCallItemStatusIncomplete,
        OutputFunctionCallItemStatusInProgress,
    ],
)


OutputFunctionCallItemType = Literal["function_call",]


class OutputFunctionCallItemSubagentItemTypedDict(TypedDict):
    type: str


class OutputFunctionCallItemSubagentItem(BaseModel):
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


class OutputFunctionCallItemTypedDict(TypedDict):
    arguments: str
    call_id: str
    name: str
    type: OutputFunctionCallItemType
    async_: NotRequired[bool]
    r"""True when the model called a tool declared with `async: true` and may continue its turn before the output is returned. Return the result in a later request as a `function_call_output` with this `call_id`."""
    id: NotRequired[str]
    namespace: NotRequired[str]
    r"""Namespace qualifier for tools registered as part of a namespace tool group (e.g. an MCP server)"""
    status: NotRequired[OutputFunctionCallItemStatusUnionTypedDict]
    subagent_id: NotRequired[str]
    r"""Provider-specific metadata. Support depends on the selected model."""
    subagent_items: NotRequired[List[OutputFunctionCallItemSubagentItemTypedDict]]
    r"""Provider-specific metadata. Support depends on the selected model."""


class OutputFunctionCallItem(BaseModel):
    arguments: str

    call_id: str

    name: str

    type: OutputFunctionCallItemType

    async_: Annotated[Optional[bool], pydantic.Field(alias="async")] = None
    r"""True when the model called a tool declared with `async: true` and may continue its turn before the output is returned. Return the result in a later request as a `function_call_output` with this `call_id`."""

    id: Optional[str] = None

    namespace: Optional[str] = None
    r"""Namespace qualifier for tools registered as part of a namespace tool group (e.g. an MCP server)"""

    status: Optional[OutputFunctionCallItemStatusUnion] = None

    subagent_id: Optional[str] = None
    r"""Provider-specific metadata. Support depends on the selected model."""

    subagent_items: Optional[List[OutputFunctionCallItemSubagentItem]] = None
    r"""Provider-specific metadata. Support depends on the selected model."""

    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(
            ["async", "id", "namespace", "status", "subagent_id", "subagent_items"]
        )
        serialized = handler(self)
        m = {}

        for n, f in type(self).model_fields.items():
            k = f.alias or n
            val = serialized.get(k, serialized.get(n))

            if val != UNSET_SENTINEL:
                if val is not None or k not in optional_fields:
                    m[k] = val

        return m


try:
    OutputFunctionCallItem.model_rebuild()
except NameError:
    pass

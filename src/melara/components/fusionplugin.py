from __future__ import annotations
from melara.types import BaseModel, Nullable, UNSET_SENTINEL, UnrecognizedStr
from pydantic import model_serializer
from typing import Dict, List, Literal, Optional, Union
from typing_extensions import NotRequired, TypeAliasType, TypedDict


FusionPluginID = Literal["fusion",]


PresetEnum = Union[
    Literal[
        "general-high",
        "general-budget",
        "general-fast",
    ],
    UnrecognizedStr,
]
r"""Provider-specific metadata. Support depends on the selected model."""


Parameters2TypedDict = TypeAliasType("Parameters2TypedDict", Union[str, float, bool])


Parameters2 = TypeAliasType("Parameters2", Union[str, float, bool])


Parameters1TypedDict = TypeAliasType("Parameters1TypedDict", Union[str, float, bool])


Parameters1 = TypeAliasType("Parameters1", Union[str, float, bool])


Parameters3TypedDict = TypeAliasType(
    "Parameters3TypedDict",
    Union[
        str,
        float,
        bool,
        List[Nullable[Parameters1TypedDict]],
        Dict[str, Nullable[Parameters2TypedDict]],
    ],
)


Parameters3 = TypeAliasType(
    "Parameters3",
    Union[
        str, float, bool, List[Nullable[Parameters1]], Dict[str, Nullable[Parameters2]]
    ],
)


class FusionPluginToolTypedDict(TypedDict):
    type: str
    r"""Provider-specific metadata. Support depends on the selected model."""
    parameters: NotRequired[Dict[str, Nullable[Parameters3TypedDict]]]
    r"""Optional configuration forwarded as the tool's `parameters` object."""


class FusionPluginTool(BaseModel):
    type: str
    r"""Provider-specific metadata. Support depends on the selected model."""

    parameters: Optional[Dict[str, Nullable[Parameters3]]] = None
    r"""Optional configuration forwarded as the tool's `parameters` object."""

    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(["parameters"])
        serialized = handler(self)
        m = {}

        for n, f in type(self).model_fields.items():
            k = f.alias or n
            val = serialized.get(k, serialized.get(n))

            if val != UNSET_SENTINEL:
                if val is not None or k not in optional_fields:
                    m[k] = val

        return m


class FusionPluginTypedDict(TypedDict):
    id: FusionPluginID
    analysis_models: NotRequired[List[str]]
    r"""Provider-specific metadata. Support depends on the selected model."""
    enabled: NotRequired[bool]
    r"""Provider-specific metadata. Support depends on the selected model."""
    max_tool_calls: NotRequired[int]
    r"""Provider-specific metadata. Support depends on the selected model."""
    model: NotRequired[str]
    r"""Provider-specific metadata. Support depends on the selected model."""
    preset: NotRequired[PresetEnum]
    r"""Provider-specific metadata. Support depends on the selected model."""
    tools: NotRequired[List[FusionPluginToolTypedDict]]
    r"""Provider-specific metadata. Support depends on the selected model."""


class FusionPlugin(BaseModel):
    id: FusionPluginID

    analysis_models: Optional[List[str]] = None
    r"""Provider-specific metadata. Support depends on the selected model."""

    enabled: Optional[bool] = None
    r"""Provider-specific metadata. Support depends on the selected model."""

    max_tool_calls: Optional[int] = None
    r"""Provider-specific metadata. Support depends on the selected model."""

    model: Optional[str] = None
    r"""Provider-specific metadata. Support depends on the selected model."""

    preset: Optional[PresetEnum] = None
    r"""Provider-specific metadata. Support depends on the selected model."""

    tools: Optional[List[FusionPluginTool]] = None
    r"""Provider-specific metadata. Support depends on the selected model."""

    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(
            ["analysis_models", "enabled", "max_tool_calls", "model", "preset", "tools"]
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

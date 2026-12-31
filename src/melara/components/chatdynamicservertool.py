from __future__ import annotations
from melara.types import BaseModel, UNSET_SENTINEL
from pydantic import model_serializer
from typing import Literal, Any, Dict, Optional
from typing_extensions import NotRequired, TypedDict


ChatDynamicServerToolType = Literal[
    "melara:web_search",
    "melara:web_fetch",
    "melara:advisor",
    "melara:subagent",
    "melara:fusion",
    "melara:apply_patch",
    "melara:files",
    "melara:image_generation",
    "melara:datetime",
    "melara:docs_search",
    "melara:tool_search",
    "melara:search_models",
]


class ChatDynamicServerToolTypedDict(TypedDict):
    r"""Melara server tool configuration."""

    type: ChatDynamicServerToolType
    parameters: NotRequired[Dict[str, Any]]


class ChatDynamicServerTool(BaseModel):
    r"""Melara server tool configuration."""

    type: ChatDynamicServerToolType

    parameters: Optional[Dict[str, Any]] = None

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

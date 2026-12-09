from __future__ import annotations
from melara.types import BaseModel, UNSET_SENTINEL
from pydantic import model_serializer
from typing import Literal, Any, Dict, Optional
from typing_extensions import NotRequired, TypedDict


class ChatDynamicServerToolTypedDict(TypedDict):
    r"""Melara web search tool configuration."""

    type: Literal["melara:web_search"]
    parameters: NotRequired[Dict[str, Any]]


class ChatDynamicServerTool(BaseModel):
    r"""Melara web search tool configuration."""

    type: Literal["melara:web_search"]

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

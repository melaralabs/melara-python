from __future__ import annotations
from melara.types import BaseModel, UNSET_SENTINEL
from pydantic import model_serializer
from typing import Optional
from typing_extensions import NotRequired, TypedDict


class ChatStreamOptionsTypedDict(TypedDict):
    r"""Streaming configuration options"""

    include_usage: NotRequired[bool]
    r"""Request usage details in streamed responses. Availability depends on the gateway and model."""


class ChatStreamOptions(BaseModel):
    r"""Streaming configuration options"""

    include_usage: Optional[bool] = None
    r"""Request usage details in streamed responses. Availability depends on the gateway and model."""

    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(["include_usage"])
        serialized = handler(self)
        m = {}

        for n, f in type(self).model_fields.items():
            k = f.alias or n
            val = serialized.get(k, serialized.get(n))

            if val != UNSET_SENTINEL:
                if val is not None or k not in optional_fields:
                    m[k] = val

        return m

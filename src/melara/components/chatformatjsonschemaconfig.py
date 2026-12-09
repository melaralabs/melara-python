from __future__ import annotations
from .chatjsonschemaconfig import ChatJSONSchemaConfig, ChatJSONSchemaConfigTypedDict
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


ChatFormatJSONSchemaConfigType = Literal["json_schema",]


class ChatFormatJSONSchemaConfigTypedDict(TypedDict):
    r"""JSON Schema response format for structured outputs"""

    json_schema: ChatJSONSchemaConfigTypedDict
    r"""JSON Schema configuration object"""
    type: ChatFormatJSONSchemaConfigType


class ChatFormatJSONSchemaConfig(BaseModel):
    r"""JSON Schema response format for structured outputs"""

    json_schema: ChatJSONSchemaConfig
    r"""JSON Schema configuration object"""

    type: ChatFormatJSONSchemaConfigType

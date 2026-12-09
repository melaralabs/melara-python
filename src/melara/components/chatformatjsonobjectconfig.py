from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


ChatFormatJSONObjectConfigType = Literal["json_object",]


class ChatFormatJSONObjectConfigTypedDict(TypedDict):
    r"""JSON object response format"""

    type: ChatFormatJSONObjectConfigType


class ChatFormatJSONObjectConfig(BaseModel):
    r"""JSON object response format"""

    type: ChatFormatJSONObjectConfigType

from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


FormatJSONObjectConfigType = Literal["json_object",]


class FormatJSONObjectConfigTypedDict(TypedDict):
    r"""JSON object response format"""

    type: FormatJSONObjectConfigType


class FormatJSONObjectConfig(BaseModel):
    r"""JSON object response format"""

    type: FormatJSONObjectConfigType

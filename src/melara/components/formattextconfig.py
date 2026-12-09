from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


FormatTextConfigType = Literal["text",]


class FormatTextConfigTypedDict(TypedDict):
    r"""Plain text response format"""

    type: FormatTextConfigType


class FormatTextConfig(BaseModel):
    r"""Plain text response format"""

    type: FormatTextConfigType

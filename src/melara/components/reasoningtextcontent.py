from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


ReasoningTextContentType = Literal["reasoning_text",]


class ReasoningTextContentTypedDict(TypedDict):
    text: str
    type: ReasoningTextContentType


class ReasoningTextContent(BaseModel):
    text: str

    type: ReasoningTextContentType

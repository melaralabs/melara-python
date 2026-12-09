from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


ReasoningSummaryTextType = Literal["summary_text",]


class ReasoningSummaryTextTypedDict(TypedDict):
    text: str
    type: ReasoningSummaryTextType


class ReasoningSummaryText(BaseModel):
    text: str

    type: ReasoningSummaryTextType

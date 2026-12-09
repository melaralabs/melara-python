from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


ReasoningSummaryTextDoneEventType = Literal["response.reasoning_summary_text.done",]


class ReasoningSummaryTextDoneEventTypedDict(TypedDict):
    r"""Event emitted when reasoning summary text streaming is complete"""

    item_id: str
    output_index: int
    sequence_number: int
    summary_index: int
    text: str
    type: ReasoningSummaryTextDoneEventType


class ReasoningSummaryTextDoneEvent(BaseModel):
    r"""Event emitted when reasoning summary text streaming is complete"""

    item_id: str

    output_index: int

    sequence_number: int

    summary_index: int

    text: str

    type: ReasoningSummaryTextDoneEventType

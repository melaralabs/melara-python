from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


WebSearchCallCompletedEventType = Literal["response.web_search_call.completed",]


class WebSearchCallCompletedEventTypedDict(TypedDict):
    r"""Web search call completed"""

    item_id: str
    output_index: int
    sequence_number: int
    type: WebSearchCallCompletedEventType


class WebSearchCallCompletedEvent(BaseModel):
    r"""Web search call completed"""

    item_id: str

    output_index: int

    sequence_number: int

    type: WebSearchCallCompletedEventType

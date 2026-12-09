from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


WebSearchCallInProgressEventType = Literal["response.web_search_call.in_progress",]


class WebSearchCallInProgressEventTypedDict(TypedDict):
    r"""Web search call in progress"""

    item_id: str
    output_index: int
    sequence_number: int
    type: WebSearchCallInProgressEventType


class WebSearchCallInProgressEvent(BaseModel):
    r"""Web search call in progress"""

    item_id: str

    output_index: int

    sequence_number: int

    type: WebSearchCallInProgressEventType

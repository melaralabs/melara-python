from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


WebSearchCallSearchingEventType = Literal["response.web_search_call.searching",]


class WebSearchCallSearchingEventTypedDict(TypedDict):
    r"""Web search call is searching"""

    item_id: str
    output_index: int
    sequence_number: int
    type: WebSearchCallSearchingEventType


class WebSearchCallSearchingEvent(BaseModel):
    r"""Web search call is searching"""

    item_id: str

    output_index: int

    sequence_number: int

    type: WebSearchCallSearchingEventType

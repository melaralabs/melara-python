from __future__ import annotations
from .websearchstatus import WebSearchStatus
from melara.types import BaseModel
from typing import List, Literal
from typing_extensions import TypedDict


OutputItemFileSearchCallType = Literal["file_search_call",]


class OutputItemFileSearchCallTypedDict(TypedDict):
    id: str
    queries: List[str]
    status: WebSearchStatus
    type: OutputItemFileSearchCallType


class OutputItemFileSearchCall(BaseModel):
    id: str

    queries: List[str]

    status: WebSearchStatus

    type: OutputItemFileSearchCallType

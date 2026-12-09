from __future__ import annotations
from .websearchstatus import WebSearchStatus
from melara.types import BaseModel
from typing import List, Literal
from typing_extensions import TypedDict


OutputFileSearchCallItemType = Literal["file_search_call",]


class OutputFileSearchCallItemTypedDict(TypedDict):
    id: str
    queries: List[str]
    status: WebSearchStatus
    type: OutputFileSearchCallItemType


class OutputFileSearchCallItem(BaseModel):
    id: str

    queries: List[str]

    status: WebSearchStatus

    type: OutputFileSearchCallItemType

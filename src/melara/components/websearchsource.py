from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


WebSearchSourceType = Literal["url",]


class WebSearchSourceTypedDict(TypedDict):
    type: WebSearchSourceType
    url: str


class WebSearchSource(BaseModel):
    type: WebSearchSourceType

    url: str

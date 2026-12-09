from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


OpenAIResponsesRefusalContentType = Literal["refusal",]


class OpenAIResponsesRefusalContentTypedDict(TypedDict):
    refusal: str
    type: OpenAIResponsesRefusalContentType


class OpenAIResponsesRefusalContent(BaseModel):
    refusal: str

    type: OpenAIResponsesRefusalContentType

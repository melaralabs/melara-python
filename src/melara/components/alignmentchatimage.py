from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


class AlignmentChatImageImageURLTypedDict(TypedDict):
    url: str


class AlignmentChatImageImageURL(BaseModel):
    url: str


AlignmentChatImageType = Literal["image_url",]


class AlignmentChatImageTypedDict(TypedDict):
    image_url: AlignmentChatImageImageURLTypedDict
    type: AlignmentChatImageType


class AlignmentChatImage(BaseModel):
    image_url: AlignmentChatImageImageURL

    type: AlignmentChatImageType

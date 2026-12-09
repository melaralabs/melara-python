from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


ImageGenCallGeneratingEventType = Literal["response.image_generation_call.generating",]


class ImageGenCallGeneratingEventTypedDict(TypedDict):
    r"""Image generation call is generating"""

    item_id: str
    output_index: int
    sequence_number: int
    type: ImageGenCallGeneratingEventType


class ImageGenCallGeneratingEvent(BaseModel):
    r"""Image generation call is generating"""

    item_id: str

    output_index: int

    sequence_number: int

    type: ImageGenCallGeneratingEventType

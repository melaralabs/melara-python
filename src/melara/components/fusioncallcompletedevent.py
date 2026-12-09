from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


FusionCallCompletedEventType = Literal["response.fusion_call.completed",]


class FusionCallCompletedEventTypedDict(TypedDict):
    r"""Provider-specific metadata. Support depends on the selected model."""

    item_id: str
    output_index: int
    sequence_number: int
    type: FusionCallCompletedEventType


class FusionCallCompletedEvent(BaseModel):
    r"""Provider-specific metadata. Support depends on the selected model."""

    item_id: str

    output_index: int

    sequence_number: int

    type: FusionCallCompletedEventType

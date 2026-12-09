from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


FusionCallInProgressEventType = Literal["response.fusion_call.in_progress",]


class FusionCallInProgressEventTypedDict(TypedDict):
    r"""Provider-specific metadata. Support depends on the selected model."""

    item_id: str
    output_index: int
    sequence_number: int
    type: FusionCallInProgressEventType


class FusionCallInProgressEvent(BaseModel):
    r"""Provider-specific metadata. Support depends on the selected model."""

    item_id: str

    output_index: int

    sequence_number: int

    type: FusionCallInProgressEventType

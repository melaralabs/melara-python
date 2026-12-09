from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


FusionCallPanelReasoningDeltaEventType = Literal[
    "response.fusion_call.panel.reasoning.delta",
]


class FusionCallPanelReasoningDeltaEventTypedDict(TypedDict):
    r"""Incremental reasoning token from a fusion panel model."""

    delta: str
    item_id: str
    model: str
    output_index: int
    sequence_number: int
    type: FusionCallPanelReasoningDeltaEventType


class FusionCallPanelReasoningDeltaEvent(BaseModel):
    r"""Incremental reasoning token from a fusion panel model."""

    delta: str

    item_id: str

    model: str

    output_index: int

    sequence_number: int

    type: FusionCallPanelReasoningDeltaEventType

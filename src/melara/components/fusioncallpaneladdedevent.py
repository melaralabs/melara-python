from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


FusionCallPanelAddedEventType = Literal["response.fusion_call.panel.added",]


class FusionCallPanelAddedEventTypedDict(TypedDict):
    r"""Emitted when a fusion analysis-panel model starts."""

    item_id: str
    model: str
    output_index: int
    sequence_number: int
    type: FusionCallPanelAddedEventType


class FusionCallPanelAddedEvent(BaseModel):
    r"""Emitted when a fusion analysis-panel model starts."""

    item_id: str

    model: str

    output_index: int

    sequence_number: int

    type: FusionCallPanelAddedEventType

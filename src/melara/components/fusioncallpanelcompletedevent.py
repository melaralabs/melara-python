from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


FusionCallPanelCompletedEventType = Literal["response.fusion_call.panel.completed",]


class FusionCallPanelCompletedEventTypedDict(TypedDict):
    r"""Emitted when a fusion panel model finishes with its full content."""

    content: str
    item_id: str
    model: str
    output_index: int
    sequence_number: int
    type: FusionCallPanelCompletedEventType


class FusionCallPanelCompletedEvent(BaseModel):
    r"""Emitted when a fusion panel model finishes with its full content."""

    content: str

    item_id: str

    model: str

    output_index: int

    sequence_number: int

    type: FusionCallPanelCompletedEventType

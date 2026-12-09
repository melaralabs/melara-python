from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


FunctionCallArgsDeltaEventType = Literal["response.function_call_arguments.delta",]


class FunctionCallArgsDeltaEventTypedDict(TypedDict):
    r"""Event emitted when function call arguments are being streamed"""

    delta: str
    item_id: str
    output_index: int
    sequence_number: int
    type: FunctionCallArgsDeltaEventType


class FunctionCallArgsDeltaEvent(BaseModel):
    r"""Event emitted when function call arguments are being streamed"""

    delta: str

    item_id: str

    output_index: int

    sequence_number: int

    type: FunctionCallArgsDeltaEventType

from __future__ import annotations
from .openresponsesresult import OpenResponsesResult, OpenResponsesResultTypedDict
from melara.types import Nullable, BaseModel
from typing import Optional, Literal
from typing_extensions import NotRequired, TypedDict


StreamEventsResponseCompletedType = Literal["response.completed",]


class StreamEventsResponseCompletedTypedDict(TypedDict):
    r"""Event emitted when a response has completed successfully"""

    response: OpenResponsesResultTypedDict
    r"""Complete non-streaming response from the Responses API"""
    sequence_number: NotRequired[Nullable[int]]
    type: StreamEventsResponseCompletedType


class StreamEventsResponseCompleted(BaseModel):
    r"""Event emitted when a response has completed successfully"""

    response: OpenResponsesResult
    r"""Complete non-streaming response from the Responses API"""

    sequence_number: Optional[int] = None

    type: StreamEventsResponseCompletedType

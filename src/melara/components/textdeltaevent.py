from __future__ import annotations
from .streamlogprob import StreamLogprob, StreamLogprobTypedDict
from melara.types import Nullable, BaseModel
from typing import Optional, List, Literal
from typing_extensions import NotRequired, TypedDict


TextDeltaEventType = Literal["response.output_text.delta",]


class TextDeltaEventTypedDict(TypedDict):
    r"""Event emitted when a text delta is streamed"""

    content_index: int
    delta: str
    item_id: str
    logprobs: NotRequired[Nullable[List[StreamLogprobTypedDict]]]
    output_index: int
    sequence_number: int
    type: TextDeltaEventType


class TextDeltaEvent(BaseModel):
    r"""Event emitted when a text delta is streamed"""

    content_index: int

    delta: str

    item_id: str

    logprobs: Optional[List[StreamLogprob]] = None

    output_index: int

    sequence_number: int

    type: TextDeltaEventType

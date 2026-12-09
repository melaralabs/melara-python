from __future__ import annotations
from .streamlogprob import StreamLogprob, StreamLogprobTypedDict
from melara.types import Nullable, BaseModel
from typing import Optional, List, Literal
from typing_extensions import NotRequired, TypedDict


TextDoneEventType = Literal["response.output_text.done",]


class TextDoneEventTypedDict(TypedDict):
    r"""Event emitted when text streaming is complete"""

    content_index: int
    item_id: str
    logprobs: NotRequired[Nullable[List[StreamLogprobTypedDict]]]
    output_index: int
    sequence_number: NotRequired[Nullable[int]]
    text: str
    type: TextDoneEventType


class TextDoneEvent(BaseModel):
    r"""Event emitted when text streaming is complete"""

    content_index: int

    item_id: str

    logprobs: Optional[List[StreamLogprob]] = None

    output_index: int

    sequence_number: Optional[int] = None

    text: str

    type: TextDoneEventType

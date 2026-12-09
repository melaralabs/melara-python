from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


class ChatNamedToolChoiceFunctionTypedDict(TypedDict):
    name: str
    r"""Function name to call"""


class ChatNamedToolChoiceFunction(BaseModel):
    name: str
    r"""Function name to call"""


ChatNamedToolChoiceType = Literal["function",]


class ChatNamedToolChoiceTypedDict(TypedDict):
    r"""Named tool choice for specific function"""

    function: ChatNamedToolChoiceFunctionTypedDict
    type: ChatNamedToolChoiceType


class ChatNamedToolChoice(BaseModel):
    r"""Named tool choice for specific function"""

    function: ChatNamedToolChoiceFunction

    type: ChatNamedToolChoiceType

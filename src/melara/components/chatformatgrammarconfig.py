from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


ChatFormatGrammarConfigType = Literal["grammar",]


class ChatFormatGrammarConfigTypedDict(TypedDict):
    r"""Custom grammar response format"""

    grammar: str
    r"""Custom grammar for text generation"""
    type: ChatFormatGrammarConfigType


class ChatFormatGrammarConfig(BaseModel):
    r"""Custom grammar response format"""

    grammar: str
    r"""Custom grammar for text generation"""

    type: ChatFormatGrammarConfigType

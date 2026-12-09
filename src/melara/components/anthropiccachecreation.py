from __future__ import annotations
from melara.types import BaseModel
from typing_extensions import TypedDict


class AnthropicCacheCreationTypedDict(TypedDict):
    ephemeral_1h_input_tokens: int
    ephemeral_5m_input_tokens: int


class AnthropicCacheCreation(BaseModel):
    ephemeral_1h_input_tokens: int

    ephemeral_5m_input_tokens: int

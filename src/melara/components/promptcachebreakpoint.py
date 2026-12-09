from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


PromptCacheBreakpointMode = Literal["explicit",]


class PromptCacheBreakpointTypedDict(TypedDict):
    r"""Marks an explicit prompt-cache boundary on this content block (OpenAI-style). Everything through the block carrying this marker is part of the candidate cached prefix. Supported natively by OpenAI GPT-5.6 and newer; on providers that use Anthropic-style `cache_control`, Melara converts the marker to that format automatically."""

    mode: PromptCacheBreakpointMode


class PromptCacheBreakpoint(BaseModel):
    r"""Marks an explicit prompt-cache boundary on this content block (OpenAI-style). Everything through the block carrying this marker is part of the candidate cached prefix. Supported natively by OpenAI GPT-5.6 and newer; on providers that use Anthropic-style `cache_control`, Melara converts the marker to that format automatically."""

    mode: PromptCacheBreakpointMode

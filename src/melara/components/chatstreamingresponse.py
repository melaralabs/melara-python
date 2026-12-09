from __future__ import annotations
from .chatstreamchunk import ChatStreamChunk, ChatStreamChunkTypedDict
from melara.types import BaseModel
from typing_extensions import TypedDict


class ChatStreamingResponseTypedDict(TypedDict):
    data: ChatStreamChunkTypedDict
    r"""Streaming chat completion chunk"""


class ChatStreamingResponse(BaseModel):
    data: ChatStreamChunk
    r"""Streaming chat completion chunk"""

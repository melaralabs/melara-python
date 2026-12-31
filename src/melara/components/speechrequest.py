from __future__ import annotations
from .speechinput import SpeechInput, SpeechInputTypedDict
from .speechinputreference import SpeechInputReference, SpeechInputReferenceTypedDict
from .traceconfig import TraceConfig, TraceConfigTypedDict
from melara.types import (
    BaseModel,
    UNSET_SENTINEL,
    UnrecognizedStr,
)
from pydantic import model_serializer
from typing import List, Literal, Optional, Union
from typing_extensions import NotRequired, TypedDict


SpeechRequestOutputDelivery = Union[
    Literal[
        "stream",
        "url",
    ],
    UnrecognizedStr,
]


SpeechRequestResponseFormat = Union[
    Literal[
        "mp3",
        "pcm",
    ],
    UnrecognizedStr,
]
r"""Audio output format"""


class SpeechRequestTypedDict(TypedDict):
    r"""Text-to-speech request input"""

    input: SpeechInputTypedDict
    r"""Text to synthesize, or a list of turns for multi-speaker input. Each turn has its own text, voice, and instructions. Multi-speaker input is supported by Gemini TTS models and by Fish Audio models other than S1."""
    model: str
    r"""TTS model identifier"""
    input_references: NotRequired[List[SpeechInputReferenceTypedDict]]
    r"""Reference content for stateless voice cloning or voice design. Audio mode: one to three `input_audio` parts, each optionally paired with a `text` part carrying its transcript (a single clip accepts its transcript before or after it; with multiple clips each transcript immediately follows its clip); only routed to endpoints that support voice cloning (and multiple references when more than one part is sent). Image mode: exactly one `image_url` part; only routed to endpoints that support image references. The two modes cannot be mixed. An empty array is treated as no reference."""
    instructions: NotRequired[str]
    r"""Delivery instructions for the whole request, such as tone, pacing, or emotion. Supported by OpenAI gpt-4o-mini-tts, Gemini TTS, and Fish Audio models. Ignored by other providers."""
    output_delivery: NotRequired[SpeechRequestOutputDelivery]
    response_format: NotRequired[SpeechRequestResponseFormat]
    r"""Audio output format"""
    session_id: NotRequired[str]
    r"""A unique identifier for grouping related requests (e.g., a conversation or agent workflow). Used for observability grouping in Broadcast and private logging; never sent to the provider. If provided in both the request body and the x-session-id header, the body value takes precedence. Maximum of 256 characters."""
    speed: NotRequired[float]
    r"""Playback speed multiplier. Honored by models that support it (e.g. OpenAI TTS). Other providers either ignore it or return a 400 for a non-default value when the model has no speed control."""
    trace: NotRequired[TraceConfigTypedDict]
    r"""Metadata for observability and tracing. Known keys (trace_id, trace_name, span_name, generation_name, parent_span_id) have special handling. Additional keys are passed through as custom metadata to configured broadcast destinations."""
    guardrails: NotRequired[List[str]]
    user: NotRequired[str]
    r"""A unique identifier representing your end-user. Forwarded to Broadcast and private logging as the end-user id; never sent to the provider."""
    voice: NotRequired[str]
    r"""Voice identifier (provider-specific)."""


class SpeechRequest(BaseModel):
    r"""Text-to-speech request input"""

    input: SpeechInput
    r"""Text to synthesize, or a list of turns for multi-speaker input. Each turn has its own text, voice, and instructions. Multi-speaker input is supported by Gemini TTS models and by Fish Audio models other than S1."""

    model: str
    r"""TTS model identifier"""

    input_references: Optional[List[SpeechInputReference]] = None
    r"""Reference content for stateless voice cloning or voice design. Audio mode: one to three `input_audio` parts, each optionally paired with a `text` part carrying its transcript (a single clip accepts its transcript before or after it; with multiple clips each transcript immediately follows its clip); only routed to endpoints that support voice cloning (and multiple references when more than one part is sent). Image mode: exactly one `image_url` part; only routed to endpoints that support image references. The two modes cannot be mixed. An empty array is treated as no reference."""

    instructions: Optional[str] = None
    r"""Delivery instructions for the whole request, such as tone, pacing, or emotion. Supported by OpenAI gpt-4o-mini-tts, Gemini TTS, and Fish Audio models. Ignored by other providers."""

    output_delivery: Optional[SpeechRequestOutputDelivery] = None

    response_format: Optional[SpeechRequestResponseFormat] = "pcm"
    r"""Audio output format"""

    session_id: Optional[str] = None
    r"""A unique identifier for grouping related requests (e.g., a conversation or agent workflow). Used for observability grouping in Broadcast and private logging; never sent to the provider. If provided in both the request body and the x-session-id header, the body value takes precedence. Maximum of 256 characters."""

    speed: Optional[float] = None
    r"""Playback speed multiplier. Honored by models that support it (e.g. OpenAI TTS). Other providers either ignore it or return a 400 for a non-default value when the model has no speed control."""

    trace: Optional[TraceConfig] = None
    r"""Metadata for observability and tracing. Known keys (trace_id, trace_name, span_name, generation_name, parent_span_id) have special handling. Additional keys are passed through as custom metadata to configured broadcast destinations."""

    guardrails: Optional[List[str]] = None
    user: Optional[str] = None
    r"""A unique identifier representing your end-user. Forwarded to Broadcast and private logging as the end-user id; never sent to the provider."""

    voice: Optional[str] = None
    r"""Voice identifier (provider-specific)."""

    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(
            [
                "input_references",
                "instructions",
                "output_delivery",
                "provider",
                "response_format",
                "session_id",
                "speed",
                "trace",
                "guardrails",
                "user",
                "voice",
            ]
        )
        serialized = handler(self)
        m = {}

        for n, f in type(self).model_fields.items():
            k = f.alias or n
            val = serialized.get(k, serialized.get(n))

            if val != UNSET_SENTINEL:
                if val is not None or k not in optional_fields:
                    m[k] = val

        return m

from __future__ import annotations
import io
from melara.types import BaseModel, UNSET_SENTINEL, UnrecognizedStr
from melara.utils import (
    FieldMetadata,
    HeaderMetadata,
    MultipartFormMetadata,
    RequestMetadata,
)
import pydantic
from pydantic import model_serializer
from typing import IO, List, Literal, Optional, Union
from typing_extensions import Annotated, NotRequired, TypedDict


class CreateAudioTranscriptionsMultipartGlobalsTypedDict(TypedDict):
    app_url: NotRequired[str]
    r"""The app URL sent with request attribution.

    """
    app_name: NotRequired[str]
    r"""The app name sent with request attribution.

    """


class CreateAudioTranscriptionsMultipartGlobals(BaseModel):
    app_url: Annotated[
        Optional[str],
        pydantic.Field(alias="X-Melara-App-Url"),
        FieldMetadata(header=HeaderMetadata(style="simple", explode=False)),
    ] = None
    r"""The app URL sent with request attribution.

    """

    app_name: Annotated[
        Optional[str],
        pydantic.Field(alias="X-Melara-App-Name"),
        FieldMetadata(header=HeaderMetadata(style="simple", explode=False)),
    ] = None
    r"""The app name sent with request attribution.

    """


    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(
            ["X-Melara-App-Url", "X-Melara-App-Name", ]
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


class CreateAudioTranscriptionsMultipartFileTypedDict(TypedDict):
    file_name: str
    content: Union[bytes, IO[bytes], io.IOBase]
    content_type: NotRequired[str]


class CreateAudioTranscriptionsMultipartFile(BaseModel):
    file_name: Annotated[
        str, pydantic.Field(alias="fileName"), FieldMetadata(multipart=True)
    ]

    content: Annotated[
        Union[bytes, IO[bytes], io.IOBase],
        pydantic.Field(alias=""),
        FieldMetadata(multipart=MultipartFormMetadata(content=True)),
    ]

    content_type: Annotated[
        Optional[str],
        pydantic.Field(alias="Content-Type"),
        FieldMetadata(multipart=True),
    ] = None

    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(["contentType"])
        serialized = handler(self)
        m = {}

        for n, f in type(self).model_fields.items():
            k = f.alias or n
            val = serialized.get(k, serialized.get(n))

            if val != UNSET_SENTINEL:
                if val is not None or k not in optional_fields:
                    m[k] = val

        return m


ResponseFormat = Union[
    Literal[
        "json",
        "verbose_json",
    ],
    UnrecognizedStr,
]
r"""The response format. \"json\" (default) returns { text, usage }; \"verbose_json\" additionally returns task, language, duration, and segment-level timestamps (OpenAI-compatible providers only)."""


TimestampGranularities = Union[
    Literal[
        "word",
        "segment",
    ],
    UnrecognizedStr,
]


class CreateAudioTranscriptionsMultipartRequestBodyTypedDict(TypedDict):
    model: str
    r"""The model to use for transcription."""
    diarize: NotRequired[bool]
    r"""Label each word with the speaker who said it (words[].speaker, words[].speaker_label). Requires response_format \"verbose_json\" (400 otherwise); word timestamps are included even when timestamp_granularities[] omits \"word\". Only supported by some providers; 400 when the selected model cannot diarize."""
    file: CreateAudioTranscriptionsMultipartFileTypedDict
    r"""The required audio file uploaded as multipart/form-data."""
    guardrails: NotRequired[List[str]]
    keyterms: NotRequired[List[str]]
    r"""Domain terms, names, or phrases to bias recognition toward; repeat the part once per term (keyterms=... is also accepted). Only supported by some providers; 400 when the selected model cannot use keyterms."""
    language: NotRequired[str]
    r"""The language of the input audio (ISO-639-1)."""
    response_format: NotRequired[ResponseFormat]
    r"""The response format. \"json\" (default) returns { text, usage }; \"verbose_json\" additionally returns task, language, duration, and segment-level timestamps (OpenAI-compatible providers only)."""
    session_id: NotRequired[str]
    r"""A unique identifier for grouping related requests (e.g., a conversation or agent workflow). Used for observability grouping in Broadcast and private logging; never sent to the provider. If provided in both the request body and the x-session-id header, the body value takes precedence."""
    temperature: NotRequired[float]
    r"""The sampling temperature."""
    timestamp_granularities: NotRequired[List[TimestampGranularities]]
    r"""Timestamp detail levels to include when response_format is \"verbose_json\". \"word\" additionally returns word-level timestamps in the words array."""
    trace: NotRequired[str]
    r"""JSON-encoded trace metadata object (trace_id, trace_name, span_name, generation_name, parent_span_id and custom keys) attached to the Broadcast trace. Must decode to a JSON object."""
    user: NotRequired[str]
    r"""A unique identifier representing your end-user. Forwarded to Broadcast and private logging as the end-user id; never sent to the provider."""


class CreateAudioTranscriptionsMultipartRequestBody(BaseModel):
    model: Annotated[str, FieldMetadata(multipart=True)]
    r"""The model to use for transcription."""

    diarize: Annotated[Optional[bool], FieldMetadata(multipart=True)] = None
    r"""Label each word with the speaker who said it (words[].speaker, words[].speaker_label). Requires response_format \"verbose_json\" (400 otherwise); word timestamps are included even when timestamp_granularities[] omits \"word\". Only supported by some providers; 400 when the selected model cannot diarize."""

    file: Annotated[
        CreateAudioTranscriptionsMultipartFile,
        FieldMetadata(multipart=MultipartFormMetadata(file=True)),
    ]
    r"""The required audio file uploaded as multipart/form-data."""

    guardrails: Annotated[
        Optional[List[str]],
        pydantic.Field(alias="guardrails[]"),
        FieldMetadata(multipart=True),
    ] = None

    keyterms: Annotated[
        Optional[List[str]],
        pydantic.Field(alias="keyterms[]"),
        FieldMetadata(multipart=True),
    ] = None
    r"""Domain terms, names, or phrases to bias recognition toward; repeat the part once per term (keyterms=... is also accepted). Only supported by some providers; 400 when the selected model cannot use keyterms."""

    language: Annotated[Optional[str], FieldMetadata(multipart=True)] = None
    r"""The language of the input audio (ISO-639-1)."""


    response_format: Annotated[
        Optional[ResponseFormat], FieldMetadata(multipart=True)
    ] = None
    r"""The response format. \"json\" (default) returns { text, usage }; \"verbose_json\" additionally returns task, language, duration, and segment-level timestamps (OpenAI-compatible providers only)."""

    session_id: Annotated[Optional[str], FieldMetadata(multipart=True)] = None
    r"""A unique identifier for grouping related requests (e.g., a conversation or agent workflow). Used for observability grouping in Broadcast and private logging; never sent to the provider. If provided in both the request body and the x-session-id header, the body value takes precedence."""


    temperature: Annotated[Optional[float], FieldMetadata(multipart=True)] = None
    r"""The sampling temperature."""

    timestamp_granularities: Annotated[
        Optional[List[TimestampGranularities]],
        pydantic.Field(alias="timestamp_granularities[]"),
        FieldMetadata(multipart=True),
    ] = None
    r"""Timestamp detail levels to include when response_format is \"verbose_json\". \"word\" additionally returns word-level timestamps in the words array."""

    trace: Annotated[Optional[str], FieldMetadata(multipart=True)] = None
    r"""JSON-encoded trace metadata object (trace_id, trace_name, span_name, generation_name, parent_span_id and custom keys) attached to the Broadcast trace. Must decode to a JSON object."""

    user: Annotated[Optional[str], FieldMetadata(multipart=True)] = None
    r"""A unique identifier representing your end-user. Forwarded to Broadcast and private logging as the end-user id; never sent to the provider."""

    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(
            [
                "diarize",
                "guardrails[]",
                "keyterms[]",
                "language",
                "response_format",
                "session_id",
                "temperature",
                "timestamp_granularities[]",
                "trace",
                "user",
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


class CreateAudioTranscriptionsMultipartRequestTypedDict(TypedDict):
    request_body: CreateAudioTranscriptionsMultipartRequestBodyTypedDict
    app_url: NotRequired[str]
    r"""The app URL sent with request attribution.

    """
    app_name: NotRequired[str]
    r"""The app name sent with request attribution.

    """


class CreateAudioTranscriptionsMultipartRequest(BaseModel):
    request_body: Annotated[
        CreateAudioTranscriptionsMultipartRequestBody,
        FieldMetadata(request=RequestMetadata(media_type="multipart/form-data")),
    ]

    app_url: Annotated[
        Optional[str],
        pydantic.Field(alias="X-Melara-App-Url"),
        FieldMetadata(header=HeaderMetadata(style="simple", explode=False)),
    ] = None
    r"""The app URL sent with request attribution.

    """

    app_name: Annotated[
        Optional[str],
        pydantic.Field(alias="X-Melara-App-Name"),
        FieldMetadata(header=HeaderMetadata(style="simple", explode=False)),
    ] = None
    r"""The app name sent with request attribution.

    """


    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(
            ["X-Melara-App-Url", "X-Melara-App-Name", ]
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

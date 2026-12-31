from __future__ import annotations
from melara.types import BaseModel, UNSET_SENTINEL, UnrecognizedStr
from pydantic import model_serializer
from typing import Literal, Optional, Union
from typing_extensions import NotRequired, TypedDict


InputVideoProcessing = Union[
    Literal[
        "agentic",
        "static",
    ],
    UnrecognizedStr,
]
r"""Video processing mode. `agentic` enables agentic video processing and `static` forces fixed-rate frame sampling on providers that support it (currently Google Gemini)."""


InputVideoType = Literal["input_video",]


class InputVideoMetadataTypedDict(TypedDict):
    fps: NotRequired[float]
    start_offset: NotRequired[str]
    end_offset: NotRequired[str]


class InputVideoMetadata(BaseModel):
    fps: Optional[float] = None
    start_offset: Optional[str] = None
    end_offset: Optional[str] = None

    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(["fps", "start_offset", "end_offset"])
        serialized = handler(self)
        return {
            k: v
            for n, f in type(self).model_fields.items()
            for k in [f.alias or n]
            for v in [serialized.get(k, serialized.get(n))]
            if v != UNSET_SENTINEL and (v is not None or k not in optional_fields)
        }


class InputVideoTypedDict(TypedDict):
    r"""Video input content item"""

    type: InputVideoType
    video_url: str
    r"""A base64 data URL or remote URL that resolves to a video file"""
    processing: NotRequired[InputVideoProcessing]
    r"""Video processing mode. `agentic` enables agentic video processing and `static` forces fixed-rate frame sampling on providers that support it (currently Google Gemini)."""
    video_metadata: NotRequired[InputVideoMetadataTypedDict]


class InputVideo(BaseModel):
    r"""Video input content item"""

    type: InputVideoType

    video_url: str
    r"""A base64 data URL or remote URL that resolves to a video file"""

    processing: Optional[InputVideoProcessing] = None
    r"""Video processing mode. `agentic` enables agentic video processing and `static` forces fixed-rate frame sampling on providers that support it (currently Google Gemini)."""

    video_metadata: Optional[InputVideoMetadata] = None

    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(["processing", "video_metadata"])
        serialized = handler(self)
        m = {}

        for n, f in type(self).model_fields.items():
            k = f.alias or n
            val = serialized.get(k, serialized.get(n))

            if val != UNSET_SENTINEL:
                if val is not None or k not in optional_fields:
                    m[k] = val

        return m

from __future__ import annotations
from melara.types import BaseModel, UNSET_SENTINEL, UnrecognizedStr
import pydantic
from pydantic import model_serializer
from typing import Literal, Optional, Union
from typing_extensions import Annotated, NotRequired, TypedDict


FormatEnum = Union[
    Literal[
        "mp3",
        "wav",
    ],
    UnrecognizedStr,
]


class InputAudioInputAudioTypedDict(TypedDict):
    data: NotRequired[str]
    format_: NotRequired[FormatEnum]
    audio_url: NotRequired[str]


class InputAudioInputAudio(BaseModel):
    data: Optional[str] = None

    format_: Annotated[Optional[FormatEnum], pydantic.Field(alias="format")] = None

    audio_url: Optional[str] = None

    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(["data", "format", "audio_url"])
        serialized = handler(self)
        return {
            k: v
            for n, f in type(self).model_fields.items()
            for k in [f.alias or n]
            for v in [serialized.get(k, serialized.get(n))]
            if v != UNSET_SENTINEL and (v is not None or k not in optional_fields)
        }


InputAudioType = Literal["input_audio",]


class InputAudioTypedDict(TypedDict):
    r"""Audio input content item"""

    input_audio: InputAudioInputAudioTypedDict
    type: InputAudioType


class InputAudio(BaseModel):
    r"""Audio input content item"""

    input_audio: InputAudioInputAudio

    type: InputAudioType


try:
    InputAudioInputAudio.model_rebuild()
except NameError:
    pass

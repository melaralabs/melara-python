from __future__ import annotations
from melara.components import speechrequest as components_speechrequest
from melara.types import BaseModel, UNSET_SENTINEL
from melara.utils import FieldMetadata, HeaderMetadata, RequestMetadata
import pydantic
from pydantic import model_serializer
from typing import Optional
from typing_extensions import Annotated, NotRequired, TypedDict


class CreateAudioSpeechGlobalsTypedDict(TypedDict):
    app_url: NotRequired[str]
    r"""The app URL sent with request attribution.

    """
    app_name: NotRequired[str]
    r"""The app name sent with request attribution.

    """


class CreateAudioSpeechGlobals(BaseModel):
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


class CreateAudioSpeechRequestTypedDict(TypedDict):
    speech_request: components_speechrequest.SpeechRequestTypedDict
    app_url: NotRequired[str]
    r"""The app URL sent with request attribution.

    """
    app_name: NotRequired[str]
    r"""The app name sent with request attribution.

    """


class CreateAudioSpeechRequest(BaseModel):
    speech_request: Annotated[
        components_speechrequest.SpeechRequest,
        FieldMetadata(request=RequestMetadata(media_type="application/json")),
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

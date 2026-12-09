from __future__ import annotations
from melara.components import chatrequest as components_chatrequest, chatresult as components_chatresult, chatstreamchunk as components_chatstreamchunk
from melara.types import BaseModel, UNSET_SENTINEL
from melara.utils import (
    FieldMetadata,
    HeaderMetadata,
    RequestMetadata,
    eventstreaming,
)
import pydantic
from pydantic import model_serializer
from typing import Optional, Union
from typing_extensions import Annotated, NotRequired, TypeAliasType, TypedDict


class SendChatCompletionRequestGlobalsTypedDict(TypedDict):
    app_url: NotRequired[str]
    r"""The app URL sent with request attribution.

    """
    app_name: NotRequired[str]
    r"""The app name sent with request attribution.

    """


class SendChatCompletionRequestGlobals(BaseModel):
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


class SendChatCompletionRequestRequestTypedDict(TypedDict):
    chat_request: components_chatrequest.ChatRequestTypedDict
    app_url: NotRequired[str]
    r"""The app URL sent with request attribution.

    """
    app_name: NotRequired[str]
    r"""The app name sent with request attribution.

    """


class SendChatCompletionRequestRequest(BaseModel):
    chat_request: Annotated[
        components_chatrequest.ChatRequest,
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
            [
                "X-Melara-App-Url",
                "X-Melara-App-Name",
                
                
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


SendChatCompletionRequestResponseTypedDict = TypeAliasType(
    "SendChatCompletionRequestResponseTypedDict",
    Union[
        components_chatresult.ChatResultTypedDict,
        Union[
            eventstreaming.EventStream[
                components_chatstreamchunk.ChatStreamChunkTypedDict
            ],
            eventstreaming.EventStreamAsync[
                components_chatstreamchunk.ChatStreamChunkTypedDict
            ],
        ],
    ],
)


SendChatCompletionRequestResponse = TypeAliasType(
    "SendChatCompletionRequestResponse",
    Union[
        components_chatresult.ChatResult,
        Union[
            eventstreaming.EventStream[components_chatstreamchunk.ChatStreamChunk],
            eventstreaming.EventStreamAsync[components_chatstreamchunk.ChatStreamChunk],
        ],
    ],
)

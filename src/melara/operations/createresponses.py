from __future__ import annotations
from melara.components import openresponsesresult as components_openresponsesresult, responsesrequest as components_responsesrequest, streamevents as components_streamevents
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


class CreateResponsesGlobalsTypedDict(TypedDict):
    app_url: NotRequired[str]
    r"""The app URL sent with request attribution.

    """
    app_name: NotRequired[str]
    r"""The app name sent with request attribution.

    """


class CreateResponsesGlobals(BaseModel):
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


class CreateResponsesRequestTypedDict(TypedDict):
    responses_request: components_responsesrequest.ResponsesRequestTypedDict
    app_url: NotRequired[str]
    r"""The app URL sent with request attribution.

    """
    app_name: NotRequired[str]
    r"""The app name sent with request attribution.

    """


class CreateResponsesRequest(BaseModel):
    responses_request: Annotated[
        components_responsesrequest.ResponsesRequest,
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


CreateResponsesResponseTypedDict = TypeAliasType(
    "CreateResponsesResponseTypedDict",
    Union[
        components_openresponsesresult.OpenResponsesResultTypedDict,
        Union[
            eventstreaming.EventStream[components_streamevents.StreamEventsTypedDict],
            eventstreaming.EventStreamAsync[
                components_streamevents.StreamEventsTypedDict
            ],
        ],
    ],
)


CreateResponsesResponse = TypeAliasType(
    "CreateResponsesResponse",
    Union[
        components_openresponsesresult.OpenResponsesResult,
        Union[
            eventstreaming.EventStream[components_streamevents.StreamEvents],
            eventstreaming.EventStreamAsync[components_streamevents.StreamEvents],
        ],
    ],
)

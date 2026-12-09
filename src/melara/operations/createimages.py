from __future__ import annotations
from melara.components import (
    imagegenerationrequest as components_imagegenerationrequest,
    imagegenerationresponse as components_imagegenerationresponse,
    imagestreamingresponse as components_imagestreamingresponse,
)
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


class CreateImagesGlobalsTypedDict(TypedDict):
    app_url: NotRequired[str]
    r"""The app URL sent with request attribution.

    """
    app_name: NotRequired[str]
    r"""The app name sent with request attribution.

    """


class CreateImagesGlobals(BaseModel):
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


class CreateImagesRequestTypedDict(TypedDict):
    image_generation_request: (
        components_imagegenerationrequest.ImageGenerationRequestTypedDict
    )
    app_url: NotRequired[str]
    r"""The app URL sent with request attribution.

    """
    app_name: NotRequired[str]
    r"""The app name sent with request attribution.

    """


class CreateImagesRequest(BaseModel):
    image_generation_request: Annotated[
        components_imagegenerationrequest.ImageGenerationRequest,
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


CreateImagesResponseTypedDict = TypeAliasType(
    "CreateImagesResponseTypedDict",
    Union[
        components_imagegenerationresponse.ImageGenerationResponseTypedDict,
        Union[
            eventstreaming.EventStream[
                components_imagestreamingresponse.ImageStreamingResponseDataTypedDict
            ],
            eventstreaming.EventStreamAsync[
                components_imagestreamingresponse.ImageStreamingResponseDataTypedDict
            ],
        ],
    ],
)


CreateImagesResponse = TypeAliasType(
    "CreateImagesResponse",
    Union[
        components_imagegenerationresponse.ImageGenerationResponse,
        Union[
            eventstreaming.EventStream[
                components_imagestreamingresponse.ImageStreamingResponseData
            ],
            eventstreaming.EventStreamAsync[
                components_imagestreamingresponse.ImageStreamingResponseData
            ],
        ],
    ],
)

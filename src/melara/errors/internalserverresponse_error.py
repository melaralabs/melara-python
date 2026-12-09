from __future__ import annotations
from dataclasses import dataclass, field
import httpx
from melara.components import (
    internalserverresponseerrordata as components_internalserverresponseerrordata,
)
from melara.errors import MelaraError
from melara.locales import en as messages
from melara.types import BaseModel, OptionalNullable, UNSET
from typing import Optional


class InternalServerResponseErrorData(BaseModel):
    error: components_internalserverresponseerrordata.InternalServerResponseErrorData
    r"""Error data for InternalServerResponse"""
    user_id: OptionalNullable[str] = UNSET


@dataclass(unsafe_hash=True)
class InternalServerResponseError(MelaraError):
    r"""Internal Server Error - Unexpected server error"""

    data: InternalServerResponseErrorData = field(hash=False)

    def __init__(
        self,
        data: InternalServerResponseErrorData,
        raw_response: httpx.Response,
        body: Optional[str] = None,
    ):
        message = messages.API_REQUEST_FAILED
        super().__init__(message, raw_response, body)
        object.__setattr__(self, "data", data)

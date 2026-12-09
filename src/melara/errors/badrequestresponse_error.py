from __future__ import annotations
from dataclasses import dataclass, field
import httpx
from melara.components import (
    badrequestresponseerrordata as components_badrequestresponseerrordata,
)
from melara.errors import MelaraError
from melara.locales import en as messages
from melara.types import BaseModel, OptionalNullable, UNSET
from typing import Optional


class BadRequestResponseErrorData(BaseModel):
    error: components_badrequestresponseerrordata.BadRequestResponseErrorData
    r"""Error data for BadRequestResponse"""
    user_id: OptionalNullable[str] = UNSET


@dataclass(unsafe_hash=True)
class BadRequestResponseError(MelaraError):
    r"""Bad Request - Invalid request parameters or malformed input"""

    data: BadRequestResponseErrorData = field(hash=False)

    def __init__(
        self,
        data: BadRequestResponseErrorData,
        raw_response: httpx.Response,
        body: Optional[str] = None,
    ):
        message = messages.API_REQUEST_FAILED
        super().__init__(message, raw_response, body)
        object.__setattr__(self, "data", data)

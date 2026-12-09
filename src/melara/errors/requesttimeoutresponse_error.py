from __future__ import annotations
from dataclasses import dataclass, field
import httpx
from melara.components import (
    requesttimeoutresponseerrordata as components_requesttimeoutresponseerrordata,
)
from melara.errors import MelaraError
from melara.locales import en as messages
from melara.types import BaseModel, OptionalNullable, UNSET
from typing import Optional


class RequestTimeoutResponseErrorData(BaseModel):
    error: components_requesttimeoutresponseerrordata.RequestTimeoutResponseErrorData
    r"""Error data for RequestTimeoutResponse"""
    user_id: OptionalNullable[str] = UNSET


@dataclass(unsafe_hash=True)
class RequestTimeoutResponseError(MelaraError):
    r"""Request Timeout - Operation exceeded time limit"""

    data: RequestTimeoutResponseErrorData = field(hash=False)

    def __init__(
        self,
        data: RequestTimeoutResponseErrorData,
        raw_response: httpx.Response,
        body: Optional[str] = None,
    ):
        message = messages.API_REQUEST_FAILED
        super().__init__(message, raw_response, body)
        object.__setattr__(self, "data", data)

from __future__ import annotations
from dataclasses import dataclass, field
import httpx
from melara.components import (
    toomanyrequestsresponseerrordata as components_toomanyrequestsresponseerrordata,
)
from melara.errors import MelaraError
from melara.locales import en as messages
from melara.types import BaseModel, OptionalNullable, UNSET
from typing import Optional


class TooManyRequestsResponseErrorData(BaseModel):
    error: components_toomanyrequestsresponseerrordata.TooManyRequestsResponseErrorData
    r"""Error data for TooManyRequestsResponse"""
    user_id: OptionalNullable[str] = UNSET


@dataclass(unsafe_hash=True)
class TooManyRequestsResponseError(MelaraError):
    r"""Too Many Requests - Rate limit exceeded"""

    data: TooManyRequestsResponseErrorData = field(hash=False)

    def __init__(
        self,
        data: TooManyRequestsResponseErrorData,
        raw_response: httpx.Response,
        body: Optional[str] = None,
    ):
        message = messages.API_REQUEST_FAILED
        super().__init__(message, raw_response, body)
        object.__setattr__(self, "data", data)

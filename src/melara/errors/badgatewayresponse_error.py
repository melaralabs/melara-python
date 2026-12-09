from __future__ import annotations
from dataclasses import dataclass, field
import httpx
from melara.components import (
    badgatewayresponseerrordata as components_badgatewayresponseerrordata,
)
from melara.errors import MelaraError
from melara.locales import en as messages
from melara.types import BaseModel, OptionalNullable, UNSET
from typing import Optional


class BadGatewayResponseErrorData(BaseModel):
    error: components_badgatewayresponseerrordata.BadGatewayResponseErrorData
    r"""Error data for BadGatewayResponse"""
    user_id: OptionalNullable[str] = UNSET


@dataclass(unsafe_hash=True)
class BadGatewayResponseError(MelaraError):
    r"""Bad Gateway - Provider/upstream API failure"""

    data: BadGatewayResponseErrorData = field(hash=False)

    def __init__(
        self,
        data: BadGatewayResponseErrorData,
        raw_response: httpx.Response,
        body: Optional[str] = None,
    ):
        message = messages.API_REQUEST_FAILED
        super().__init__(message, raw_response, body)
        object.__setattr__(self, "data", data)

from __future__ import annotations
from dataclasses import dataclass, field
import httpx
from melara.components import (
    gatewaytimeoutresponseerrordata as components_gatewaytimeoutresponseerrordata,
)
from melara.errors import MelaraError
from melara.locales import en as messages
from melara.types import BaseModel, OptionalNullable, UNSET
from typing import Optional


class GatewayTimeoutResponseErrorData(BaseModel):
    error: components_gatewaytimeoutresponseerrordata.GatewayTimeoutResponseErrorData
    r"""Error data for GatewayTimeoutResponse"""
    user_id: OptionalNullable[str] = UNSET


@dataclass(unsafe_hash=True)
class GatewayTimeoutResponseError(MelaraError):
    r"""Gateway Timeout - Provider did not respond before the upstream deadline"""

    data: GatewayTimeoutResponseErrorData = field(hash=False)

    def __init__(
        self,
        data: GatewayTimeoutResponseErrorData,
        raw_response: httpx.Response,
        body: Optional[str] = None,
    ):
        message = messages.API_REQUEST_FAILED
        super().__init__(message, raw_response, body)
        object.__setattr__(self, "data", data)

from __future__ import annotations
from dataclasses import dataclass, field
import httpx
from melara.components import (
    edgenetworktimeoutresponseerrordata as components_edgenetworktimeoutresponseerrordata,
)
from melara.errors import MelaraError
from melara.locales import en as messages
from melara.types import BaseModel, OptionalNullable, UNSET
from typing import Optional


class EdgeNetworkTimeoutResponseErrorData(BaseModel):
    error: components_edgenetworktimeoutresponseerrordata.EdgeNetworkTimeoutResponseErrorData
    r"""Error data for EdgeNetworkTimeoutResponse"""
    user_id: OptionalNullable[str] = UNSET


@dataclass(unsafe_hash=True)
class EdgeNetworkTimeoutResponseError(MelaraError):
    r"""Infrastructure Timeout - Provider request timed out at edge network"""

    data: EdgeNetworkTimeoutResponseErrorData = field(hash=False)

    def __init__(
        self,
        data: EdgeNetworkTimeoutResponseErrorData,
        raw_response: httpx.Response,
        body: Optional[str] = None,
    ):
        message = messages.API_REQUEST_FAILED
        super().__init__(message, raw_response, body)
        object.__setattr__(self, "data", data)

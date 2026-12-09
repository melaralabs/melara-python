from __future__ import annotations
from dataclasses import dataclass, field
import httpx
from melara.components import (
    serviceunavailableresponseerrordata as components_serviceunavailableresponseerrordata,
)
from melara.errors import MelaraError
from melara.locales import en as messages
from melara.types import BaseModel, OptionalNullable, UNSET
from typing import Optional


class ServiceUnavailableResponseErrorData(BaseModel):
    error: components_serviceunavailableresponseerrordata.ServiceUnavailableResponseErrorData
    r"""Error data for ServiceUnavailableResponse"""
    user_id: OptionalNullable[str] = UNSET


@dataclass(unsafe_hash=True)
class ServiceUnavailableResponseError(MelaraError):
    r"""Service Unavailable - Service temporarily unavailable"""

    data: ServiceUnavailableResponseErrorData = field(hash=False)

    def __init__(
        self,
        data: ServiceUnavailableResponseErrorData,
        raw_response: httpx.Response,
        body: Optional[str] = None,
    ):
        message = messages.API_REQUEST_FAILED
        super().__init__(message, raw_response, body)
        object.__setattr__(self, "data", data)

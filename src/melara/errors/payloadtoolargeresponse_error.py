from __future__ import annotations
from dataclasses import dataclass, field
import httpx
from melara.components import (
    payloadtoolargeresponseerrordata as components_payloadtoolargeresponseerrordata,
)
from melara.errors import MelaraError
from melara.locales import en as messages
from melara.types import BaseModel, OptionalNullable, UNSET
from typing import Optional


class PayloadTooLargeResponseErrorData(BaseModel):
    error: components_payloadtoolargeresponseerrordata.PayloadTooLargeResponseErrorData
    r"""Error data for PayloadTooLargeResponse"""
    user_id: OptionalNullable[str] = UNSET


@dataclass(unsafe_hash=True)
class PayloadTooLargeResponseError(MelaraError):
    r"""Payload Too Large - Request payload exceeds size limits"""

    data: PayloadTooLargeResponseErrorData = field(hash=False)

    def __init__(
        self,
        data: PayloadTooLargeResponseErrorData,
        raw_response: httpx.Response,
        body: Optional[str] = None,
    ):
        message = messages.API_REQUEST_FAILED
        super().__init__(message, raw_response, body)
        object.__setattr__(self, "data", data)

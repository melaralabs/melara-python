from __future__ import annotations
from dataclasses import dataclass, field
import httpx
from melara.components import (
    unauthorizedresponseerrordata as components_unauthorizedresponseerrordata,
)
from melara.errors import MelaraError
from melara.locales import en as messages
from melara.types import BaseModel, OptionalNullable, UNSET
from typing import Optional


class UnauthorizedResponseErrorData(BaseModel):
    error: components_unauthorizedresponseerrordata.UnauthorizedResponseErrorData
    r"""Error data for UnauthorizedResponse"""
    user_id: OptionalNullable[str] = UNSET


@dataclass(unsafe_hash=True)
class UnauthorizedResponseError(MelaraError):
    r"""Unauthorized - Authentication required or invalid credentials"""

    data: UnauthorizedResponseErrorData = field(hash=False)

    def __init__(
        self,
        data: UnauthorizedResponseErrorData,
        raw_response: httpx.Response,
        body: Optional[str] = None,
    ):
        message = messages.API_REQUEST_FAILED
        super().__init__(message, raw_response, body)
        object.__setattr__(self, "data", data)

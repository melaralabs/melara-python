from __future__ import annotations
from dataclasses import dataclass, field
import httpx
from melara.components import (
    unprocessableentityresponseerrordata as components_unprocessableentityresponseerrordata,
)
from melara.errors import MelaraError
from melara.locales import en as messages
from melara.types import BaseModel, OptionalNullable, UNSET
from typing import Optional


class UnprocessableEntityResponseErrorData(BaseModel):
    error: components_unprocessableentityresponseerrordata.UnprocessableEntityResponseErrorData
    r"""Error data for UnprocessableEntityResponse"""
    user_id: OptionalNullable[str] = UNSET


@dataclass(unsafe_hash=True)
class UnprocessableEntityResponseError(MelaraError):
    r"""Unprocessable Entity - Semantic validation failure"""

    data: UnprocessableEntityResponseErrorData = field(hash=False)

    def __init__(
        self,
        data: UnprocessableEntityResponseErrorData,
        raw_response: httpx.Response,
        body: Optional[str] = None,
    ):
        message = messages.API_REQUEST_FAILED
        super().__init__(message, raw_response, body)
        object.__setattr__(self, "data", data)

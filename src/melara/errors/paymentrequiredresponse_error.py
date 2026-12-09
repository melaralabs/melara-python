from __future__ import annotations
from dataclasses import dataclass, field
import httpx
from melara.components import (
    paymentrequiredresponseerrordata as components_paymentrequiredresponseerrordata,
)
from melara.errors import MelaraError
from melara.locales import en as messages
from melara.types import BaseModel, OptionalNullable, UNSET
from typing import Optional


class PaymentRequiredResponseErrorData(BaseModel):
    error: components_paymentrequiredresponseerrordata.PaymentRequiredResponseErrorData
    r"""Error data for PaymentRequiredResponse"""
    user_id: OptionalNullable[str] = UNSET


@dataclass(unsafe_hash=True)
class PaymentRequiredResponseError(MelaraError):
    r"""Payment Required - Insufficient credits or quota to complete request"""

    data: PaymentRequiredResponseErrorData = field(hash=False)

    def __init__(
        self,
        data: PaymentRequiredResponseErrorData,
        raw_response: httpx.Response,
        body: Optional[str] = None,
    ):
        message = messages.API_REQUEST_FAILED
        super().__init__(message, raw_response, body)
        object.__setattr__(self, "data", data)

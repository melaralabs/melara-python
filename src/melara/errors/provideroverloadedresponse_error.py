from __future__ import annotations
from dataclasses import dataclass, field
import httpx
from melara.components import (
    provideroverloadedresponseerrordata as components_provideroverloadedresponseerrordata,
)
from melara.errors import MelaraError
from melara.locales import en as messages
from melara.types import BaseModel, OptionalNullable, UNSET
from typing import Optional


class ProviderOverloadedResponseErrorData(BaseModel):
    error: components_provideroverloadedresponseerrordata.ProviderOverloadedResponseErrorData
    r"""Error data for ProviderOverloadedResponse"""
    user_id: OptionalNullable[str] = UNSET


@dataclass(unsafe_hash=True)
class ProviderOverloadedResponseError(MelaraError):
    r"""Provider Overloaded - Provider is temporarily overloaded"""

    data: ProviderOverloadedResponseErrorData = field(hash=False)

    def __init__(
        self,
        data: ProviderOverloadedResponseErrorData,
        raw_response: httpx.Response,
        body: Optional[str] = None,
    ):
        message = messages.API_REQUEST_FAILED
        super().__init__(message, raw_response, body)
        object.__setattr__(self, "data", data)

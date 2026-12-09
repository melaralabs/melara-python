import httpx
from typing import Optional
from dataclasses import dataclass

from melara.errors import MelaraError


@dataclass(unsafe_hash=True)
class ResponseValidationError(MelaraError):
    """Error raised when there is a type mismatch between the response data and the expected Pydantic model."""

    def __init__(
        self,
        message: str,
        raw_response: httpx.Response,
        cause: Exception,
        body: Optional[str] = None,
    ):
        super().__init__(message, raw_response, body)
        self.__cause__ = cause

    @property
    def cause(self):
        """Normally the Pydantic ValidationError"""
        return self.__cause__

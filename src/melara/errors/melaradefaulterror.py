import httpx
from typing import Optional
from dataclasses import dataclass

from melara.errors import MelaraError

@dataclass(unsafe_hash=True)
class MelaraDefaultError(MelaraError):
    """The fallback error class if no more specific error class is matched."""

    def __init__(
        self, message: str, raw_response: httpx.Response, body: Optional[str] = None
    ):
        super().__init__(str(raw_response.status_code), raw_response, body)

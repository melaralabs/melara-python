from melara.locales import en as messages
import httpx
import logging
import os
from typing import Any, Protocol


class Logger(Protocol):
    def debug(self, msg: str, *args: Any, **kwargs: Any) -> None:
        pass


class NoOpLogger:
    def debug(self, msg: str, *args: Any, **kwargs: Any) -> None:
        pass


def get_body_content(req: httpx.Request) -> str:
    return messages.STREAMING_BODY if not hasattr(req, "_content") else str(req.content)


def get_default_logger() -> Logger:
    if os.getenv("MELARA_DEBUG"):
        logging.basicConfig(level=logging.DEBUG)
        return logging.getLogger("melara")
    return NoOpLogger()

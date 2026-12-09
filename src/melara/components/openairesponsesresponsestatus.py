from __future__ import annotations
from melara.types import UnrecognizedStr
from typing import Literal, Union


OpenAIResponsesResponseStatus = Union[
    Literal[
        "completed",
        "incomplete",
        "in_progress",
        "failed",
        "cancelled",
        "queued",
    ],
    UnrecognizedStr,
]

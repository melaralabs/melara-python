from __future__ import annotations
from melara.types import UnrecognizedStr
from typing import Literal, Union


ChatFinishReasonEnum = Union[
    Literal[
        "tool_calls",
        "stop",
        "length",
        "content_filter",
        "error",
    ],
    UnrecognizedStr,
]

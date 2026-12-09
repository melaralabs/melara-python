from __future__ import annotations
from melara.types import UnrecognizedStr
from typing import Literal, Union


ReasoningEffort = Union[
    Literal[
        "max",
        "xhigh",
        "high",
        "medium",
        "low",
        "minimal",
        "none",
    ],
    UnrecognizedStr,
]

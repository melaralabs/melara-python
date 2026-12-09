from __future__ import annotations
from melara.types import UnrecognizedStr
from typing import Literal, Union


FailableToolCallStatus = Union[
    Literal[
        "in_progress",
        "completed",
        "incomplete",
        "failed",
    ],
    UnrecognizedStr,
]

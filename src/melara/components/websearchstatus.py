from __future__ import annotations
from melara.types import UnrecognizedStr
from typing import Literal, Union


WebSearchStatus = Union[
    Literal[
        "completed",
        "searching",
        "in_progress",
        "failed",
    ],
    UnrecognizedStr,
]

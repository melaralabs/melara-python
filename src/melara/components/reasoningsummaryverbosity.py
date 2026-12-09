from __future__ import annotations
from melara.types import UnrecognizedStr
from typing import Literal, Union


ReasoningSummaryVerbosity = Union[
    Literal[
        "auto",
        "concise",
        "detailed",
    ],
    UnrecognizedStr,
]

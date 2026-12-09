from __future__ import annotations
from melara.types import UnrecognizedStr
from typing import Literal, Union


ChatReasoningSummaryVerbosityEnum = Union[
    Literal[
        "auto",
        "concise",
        "detailed",
    ],
    UnrecognizedStr,
]

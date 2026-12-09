from __future__ import annotations
from melara.types import UnrecognizedStr
from typing import Literal, Union


ImageGenerationStatus = Union[
    Literal[
        "in_progress",
        "completed",
        "generating",
        "failed",
    ],
    UnrecognizedStr,
]

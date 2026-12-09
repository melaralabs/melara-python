from __future__ import annotations
from melara.types import UnrecognizedStr
from typing import Literal, Union


AnthropicSpeed = Union[
    Literal[
        "fast",
        "standard",
    ],
    UnrecognizedStr,
]

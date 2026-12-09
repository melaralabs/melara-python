from __future__ import annotations
from melara.types import UnrecognizedStr
from typing import Literal, Union


AnthropicCacheControlTTL = Union[
    Literal[
        "5m",
        "1h",
    ],
    UnrecognizedStr,
]

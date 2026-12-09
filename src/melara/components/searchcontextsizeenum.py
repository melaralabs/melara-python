from __future__ import annotations
from melara.types import UnrecognizedStr
from typing import Literal, Union


SearchContextSizeEnum = Union[
    Literal[
        "low",
        "medium",
        "high",
    ],
    UnrecognizedStr,
]
r"""Size of the search context for web search tools"""

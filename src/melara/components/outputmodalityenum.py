from __future__ import annotations
from melara.types import UnrecognizedStr
from typing import Literal, Union


OutputModalityEnum = Union[
    Literal[
        "text",
        "image",
    ],
    UnrecognizedStr,
]

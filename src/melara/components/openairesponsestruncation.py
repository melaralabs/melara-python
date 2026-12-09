from __future__ import annotations
from melara.types import UnrecognizedStr
from typing import Literal, Union


OpenAIResponsesTruncation = Union[
    Literal[
        "auto",
        "disabled",
    ],
    UnrecognizedStr,
]

from __future__ import annotations
from melara.types import UnrecognizedStr
from typing import Literal, Union


ProviderName = Union[
    Literal["Melara"],
    UnrecognizedStr,
]

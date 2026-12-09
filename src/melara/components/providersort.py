from __future__ import annotations
from melara.types import UnrecognizedStr
from typing import Literal, Union


ProviderSort = Union[
    Literal[
        "price",
        "throughput",
        "latency",
        "exacto",
    ],
    UnrecognizedStr,
]
r"""The provider sorting strategy (price, throughput, latency)"""

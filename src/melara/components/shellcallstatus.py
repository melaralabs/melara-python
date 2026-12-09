from __future__ import annotations
from melara.types import UnrecognizedStr
from typing import Literal, Union


ShellCallStatus = Union[
    Literal[
        "in_progress",
        "completed",
        "incomplete",
    ],
    UnrecognizedStr,
]
r"""Status of a shell call or its output."""

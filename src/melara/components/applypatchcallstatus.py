from __future__ import annotations
from melara.types import UnrecognizedStr
from typing import Literal, Union


ApplyPatchCallStatus = Union[
    Literal[
        "in_progress",
        "completed",
    ],
    UnrecognizedStr,
]
r"""Lifecycle state of an `apply_patch_call` output item."""

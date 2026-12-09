from __future__ import annotations
from melara.types import UnrecognizedStr
from typing import Literal, Union


ReasoningFormat = Union[
    Literal[
        "unknown",
        "openai-responses-v1",
        "xai-responses-v1",
        "meta-responses-v1",
        "anthropic-claude-v1",
        "google-gemini-v1",
    ],
    UnrecognizedStr,
]

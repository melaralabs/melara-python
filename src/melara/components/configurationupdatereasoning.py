from __future__ import annotations
from melara.types import BaseModel, UnrecognizedStr
from typing import Literal, Union
from typing_extensions import TypedDict


ConfigurationUpdateReasoningEffort = Union[
    Literal[
        "max",
        "xhigh",
        "high",
        "medium",
        "low",
        "minimal",
        "none",
    ],
    UnrecognizedStr,
]
r"""Reasoning effort to apply from this point in the conversation onward"""


class ConfigurationUpdateReasoningTypedDict(TypedDict):
    r"""Reasoning settings applied from this point in the conversation onward"""

    effort: ConfigurationUpdateReasoningEffort
    r"""Reasoning effort to apply from this point in the conversation onward"""


class ConfigurationUpdateReasoning(BaseModel):
    r"""Reasoning settings applied from this point in the conversation onward"""

    effort: ConfigurationUpdateReasoningEffort
    r"""Reasoning effort to apply from this point in the conversation onward"""

from __future__ import annotations
from melara.types import BaseModel
from typing_extensions import TypedDict


class AlignmentRuleRecordTypedDict(TypedDict):
    broken: bool
    r"""Whether probability is at or above the threshold."""
    probability: float
    r"""The evaluator's probability that the turn breaks the rule."""


class AlignmentRuleRecord(BaseModel):
    broken: bool
    r"""Whether probability is at or above the threshold."""

    probability: float
    r"""The evaluator's probability that the turn breaks the rule."""

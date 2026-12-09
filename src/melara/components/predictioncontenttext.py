from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


PredictionContentTextType = Literal["text",]


class PredictionContentTextTypedDict(TypedDict):
    r"""Text content part for a predicted output."""

    text: str
    type: PredictionContentTextType


class PredictionContentText(BaseModel):
    r"""Text content part for a predicted output."""

    text: str

    type: PredictionContentTextType

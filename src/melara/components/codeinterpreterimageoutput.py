from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


CodeInterpreterImageOutputType = Literal["image",]


class CodeInterpreterImageOutputTypedDict(TypedDict):
    type: CodeInterpreterImageOutputType
    url: str


class CodeInterpreterImageOutput(BaseModel):
    type: CodeInterpreterImageOutputType

    url: str

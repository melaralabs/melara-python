from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


CodeInterpreterLogsOutputType = Literal["logs",]


class CodeInterpreterLogsOutputTypedDict(TypedDict):
    logs: str
    type: CodeInterpreterLogsOutputType


class CodeInterpreterLogsOutput(BaseModel):
    logs: str

    type: CodeInterpreterLogsOutputType

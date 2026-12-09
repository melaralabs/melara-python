from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


CodeInterpreterCallCodeDoneEventType = Literal[
    "response.code_interpreter_call_code.done",
]


class CodeInterpreterCallCodeDoneEventTypedDict(TypedDict):
    r"""Emitted when code streaming completes for a `code_interpreter_call`."""

    code: str
    item_id: str
    output_index: int
    sequence_number: int
    type: CodeInterpreterCallCodeDoneEventType


class CodeInterpreterCallCodeDoneEvent(BaseModel):
    r"""Emitted when code streaming completes for a `code_interpreter_call`."""

    code: str

    item_id: str

    output_index: int

    sequence_number: int

    type: CodeInterpreterCallCodeDoneEventType

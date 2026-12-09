from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


FileCitationType = Literal["file_citation",]


class FileCitationTypedDict(TypedDict):
    file_id: str
    filename: str
    index: int
    type: FileCitationType


class FileCitation(BaseModel):
    file_id: str

    filename: str

    index: int

    type: FileCitationType

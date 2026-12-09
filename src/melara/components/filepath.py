from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


FilePathType = Literal["file_path",]


class FilePathTypedDict(TypedDict):
    file_id: str
    index: int
    type: FilePathType


class FilePath(BaseModel):
    file_id: str

    index: int

    type: FilePathType

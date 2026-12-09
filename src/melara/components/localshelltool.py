from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


LocalShellToolType = Literal["local_shell",]


class LocalShellToolTypedDict(TypedDict):
    r"""Local shell tool configuration"""

    type: LocalShellToolType


class LocalShellTool(BaseModel):
    r"""Local shell tool configuration"""

    type: LocalShellToolType

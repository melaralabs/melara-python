from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


ApplyPatchServerToolType = Literal["apply_patch",]


class ApplyPatchServerToolTypedDict(TypedDict):
    r"""Apply patch tool configuration"""

    type: ApplyPatchServerToolType


class ApplyPatchServerTool(BaseModel):
    r"""Apply patch tool configuration"""

    type: ApplyPatchServerToolType

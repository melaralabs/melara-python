from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


ApplyPatchDeleteFileOperationType = Literal["delete_file",]


class ApplyPatchDeleteFileOperationTypedDict(TypedDict):
    r"""The `delete_file` variant of an `apply_patch_call.operation`. Identifies the file to remove; no diff is required."""

    path: str
    type: ApplyPatchDeleteFileOperationType


class ApplyPatchDeleteFileOperation(BaseModel):
    r"""The `delete_file` variant of an `apply_patch_call.operation`. Identifies the file to remove; no diff is required."""

    path: str

    type: ApplyPatchDeleteFileOperationType

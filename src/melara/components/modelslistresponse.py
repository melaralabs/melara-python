from __future__ import annotations
from .model import Model, ModelTypedDict
from melara.types import BaseModel
from typing import List, Literal
from typing_extensions import TypedDict


class ModelsListResponseTypedDict(TypedDict):
    data: List[ModelTypedDict]
    object: Literal["list"]


class ModelsListResponse(BaseModel):
    data: List[Model]
    object: Literal["list"]

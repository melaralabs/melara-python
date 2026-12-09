from __future__ import annotations
from melara.types import BaseModel
from typing import List, Literal, Optional
from typing_extensions import NotRequired, TypedDict


class ModelTypedDict(TypedDict):
    id: str
    object: Literal["model"]
    created: int
    owned_by: str
    mode: NotRequired[str]
    max_input_tokens: NotRequired[int]
    max_output_tokens: NotRequired[int]
    metadata: NotRequired[dict[str, List[str]]]


class Model(BaseModel):
    id: str
    object: Literal["model"]
    created: int
    owned_by: str
    mode: Optional[str] = None
    max_input_tokens: Optional[int] = None
    max_output_tokens: Optional[int] = None
    metadata: Optional[dict[str, List[str]]] = None

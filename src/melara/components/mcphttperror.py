from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


McpHTTPErrorType = Literal["http_error",]


class McpHTTPErrorTypedDict(TypedDict):
    r"""The MCP server request failed at the HTTP layer"""

    code: int
    message: str
    type: McpHTTPErrorType


class McpHTTPError(BaseModel):
    r"""The MCP server request failed at the HTTP layer"""

    code: int

    message: str

    type: McpHTTPErrorType

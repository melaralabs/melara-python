from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


McpProtocolErrorType = Literal["mcp_protocol_error",]


class McpProtocolErrorTypedDict(TypedDict):
    r"""The MCP server returned a protocol-level error"""

    code: int
    message: str
    type: McpProtocolErrorType


class McpProtocolError(BaseModel):
    r"""The MCP server returned a protocol-level error"""

    code: int

    message: str

    type: McpProtocolErrorType

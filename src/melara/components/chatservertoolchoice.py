from __future__ import annotations
from melara.types import BaseModel
from typing_extensions import TypedDict


class ChatServerToolChoiceTypedDict(TypedDict):
    r"""Melara extension: force a specific server tool by naming it directly in `tool_choice.type` instead of wrapping it in `{ type: \"function\", function: { name } }`."""

    type: str
    r"""Melara server-tool type to force (e.g. `melara:web_search`, `web_search`, `web_search_preview`)."""


class ChatServerToolChoice(BaseModel):
    r"""Melara extension: force a specific server tool by naming it directly in `tool_choice.type` instead of wrapping it in `{ type: \"function\", function: { name } }`."""

    type: str
    r"""Melara server-tool type to force (e.g. `melara:web_search`, `web_search`, `web_search_preview`)."""

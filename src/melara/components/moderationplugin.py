from __future__ import annotations
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict


ModerationPluginID = Literal["moderation",]


class ModerationPluginTypedDict(TypedDict):
    id: ModerationPluginID


class ModerationPlugin(BaseModel):
    id: ModerationPluginID

from __future__ import annotations
from melara.locales import en as messages
from .legacy_chatcontentvideoinput import (
    LegacyChatContentVideoInput,
    LegacyChatContentVideoInputTypedDict,
)
from melara.types import BaseModel
from typing import Literal
from typing_extensions import TypedDict, deprecated


LegacyChatContentVideoType = Literal["input_video",]


@deprecated(
    messages.WARNING_DEPRECATED_THIS_WILL_BE_REMOVED_IN_A_FUTURE
)
class LegacyChatContentVideoTypedDict(TypedDict):
    r"""Video input content part (legacy format - deprecated)"""

    type: LegacyChatContentVideoType
    video_url: LegacyChatContentVideoInputTypedDict
    r"""Video input object"""


@deprecated(
    messages.WARNING_DEPRECATED_THIS_WILL_BE_REMOVED_IN_A_FUTURE
)
class LegacyChatContentVideo(BaseModel):
    r"""Video input content part (legacy format - deprecated)"""

    type: LegacyChatContentVideoType

    video_url: LegacyChatContentVideoInput
    r"""Video input object"""

from __future__ import annotations
from .outputapplypatchcallitem import (
    OutputApplyPatchCallItem,
    OutputApplyPatchCallItemTypedDict,
)
from .outputcodeinterpretercallitem import (
    OutputCodeInterpreterCallItem,
    OutputCodeInterpreterCallItemTypedDict,
)
from .outputcomputercallitem import (
    OutputComputerCallItem,
    OutputComputerCallItemTypedDict,
)
from .outputcustomtoolcallitem import (
    OutputCustomToolCallItem,
    OutputCustomToolCallItemTypedDict,
)
from .outputfilesearchcallitem import (
    OutputFileSearchCallItem,
    OutputFileSearchCallItemTypedDict,
)
from .outputfunctioncallitem import (
    OutputFunctionCallItem,
    OutputFunctionCallItemTypedDict,
)
from .outputimagegenerationcallitem import (
    OutputImageGenerationCallItem,
    OutputImageGenerationCallItemTypedDict,
)
from .outputmessageitem import OutputMessageItem, OutputMessageItemTypedDict
from .outputreasoningitem import OutputReasoningItem, OutputReasoningItemTypedDict
from .outputshellcallitem import OutputShellCallItem, OutputShellCallItemTypedDict
from .outputshellcalloutputitem import (
    OutputShellCallOutputItem,
    OutputShellCallOutputItemTypedDict,
)
from .outputtoolsearchcallitem import (
    OutputToolSearchCallItem,
    OutputToolSearchCallItemTypedDict,
)
from .outputwebsearchcallitem import (
    OutputWebSearchCallItem,
    OutputWebSearchCallItemTypedDict,
)
from .outputwebsearchservertoolitem import (
    OutputWebSearchServerToolItem,
    OutputWebSearchServerToolItemTypedDict,
)
from functools import partial
from melara.types import BaseModel
from melara.utils.unions import parse_open_union
from pydantic import ConfigDict
from pydantic.functional_validators import BeforeValidator
from typing import Any, Literal, Union
from typing_extensions import Annotated, TypeAliasType


OutputItemsTypedDict = TypeAliasType(
    "OutputItemsTypedDict",
    Union[
        OutputFileSearchCallItemTypedDict,
        OutputWebSearchServerToolItemTypedDict,
        OutputApplyPatchCallItemTypedDict,
        OutputWebSearchCallItemTypedDict,
        OutputImageGenerationCallItemTypedDict,
        OutputShellCallItemTypedDict,
        OutputMessageItemTypedDict,
        OutputToolSearchCallItemTypedDict,
        OutputComputerCallItemTypedDict,
        OutputCodeInterpreterCallItemTypedDict,
        OutputReasoningItemTypedDict,
        OutputCustomToolCallItemTypedDict,
        OutputShellCallOutputItemTypedDict,
        OutputFunctionCallItemTypedDict,
    ],
)
r"""An output item from the response"""


class UnknownOutputItems(BaseModel):
    r"""A OutputItems variant the SDK doesn't recognize. Preserves the raw payload."""

    type: Literal["UNKNOWN"] = "UNKNOWN"
    raw: Any
    is_unknown: Literal[True] = True

    model_config = ConfigDict(frozen=True)


_OUTPUT_ITEMS_VARIANTS: dict[str, Any] = {
    "apply_patch_call": OutputApplyPatchCallItem,
    "code_interpreter_call": OutputCodeInterpreterCallItem,
    "computer_call": OutputComputerCallItem,
    "custom_tool_call": OutputCustomToolCallItem,
    "file_search_call": OutputFileSearchCallItem,
    "function_call": OutputFunctionCallItem,
    "image_generation_call": OutputImageGenerationCallItem,
    "message": OutputMessageItem,
    "melara:web_search": OutputWebSearchServerToolItem,
    "reasoning": OutputReasoningItem,
    "shell_call": OutputShellCallItem,
    "shell_call_output": OutputShellCallOutputItem,
    "tool_search_call": OutputToolSearchCallItem,
    "web_search_call": OutputWebSearchCallItem,
}


OutputItems = Annotated[
    Union[
        OutputApplyPatchCallItem,
        OutputCodeInterpreterCallItem,
        OutputComputerCallItem,
        OutputCustomToolCallItem,
        OutputFileSearchCallItem,
        OutputFunctionCallItem,
        OutputImageGenerationCallItem,
        OutputMessageItem,
        OutputWebSearchServerToolItem,
        OutputReasoningItem,
        OutputShellCallItem,
        OutputShellCallOutputItem,
        OutputToolSearchCallItem,
        OutputWebSearchCallItem,
        UnknownOutputItems,
    ],
    BeforeValidator(
        partial(
            parse_open_union,
            disc_key="type",
            variants=_OUTPUT_ITEMS_VARIANTS,
            unknown_cls=UnknownOutputItems,
            union_name="OutputItems",
        )
    ),
]
r"""An output item from the response"""

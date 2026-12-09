from __future__ import annotations
from .additionaltoolsitem import AdditionalToolsItem, AdditionalToolsItemTypedDict
from .agentmessageitem import AgentMessageItem, AgentMessageItemTypedDict
from .applypatchcallitem import ApplyPatchCallItem, ApplyPatchCallItemTypedDict
from .applypatchcalloutputitem import (
    ApplyPatchCallOutputItem,
    ApplyPatchCallOutputItemTypedDict,
)
from .compactionitem import CompactionItem, CompactionItemTypedDict
from .configurationupdateitem import (
    ConfigurationUpdateItem,
    ConfigurationUpdateItemTypedDict,
)
from .contextcompactionitem import ContextCompactionItem, ContextCompactionItemTypedDict
from .customtoolcallitem import CustomToolCallItem, CustomToolCallItemTypedDict
from .customtoolcalloutputitem import (
    CustomToolCallOutputItem,
    CustomToolCallOutputItemTypedDict,
)
from .easyinputmessage import EasyInputMessage, EasyInputMessageTypedDict
from .functioncallitem import FunctionCallItem, FunctionCallItemTypedDict
from .functioncalloutputitem import (
    FunctionCallOutputItem,
    FunctionCallOutputItemTypedDict,
)
from .inputmessageitem import InputMessageItem, InputMessageItemTypedDict
from .itemreferenceitem import ItemReferenceItem, ItemReferenceItemTypedDict
from .localshellcallitem import LocalShellCallItem, LocalShellCallItemTypedDict
from .localshellcalloutputitem import (
    LocalShellCallOutputItem,
    LocalShellCallOutputItemTypedDict,
)
from .mcpapprovalrequestitem import (
    McpApprovalRequestItem,
    McpApprovalRequestItemTypedDict,
)
from .mcpapprovalresponseitem import (
    McpApprovalResponseItem,
    McpApprovalResponseItemTypedDict,
)
from .mcpcallitem import McpCallItem, McpCallItemTypedDict
from .mcplisttoolsitem import McpListToolsItem, McpListToolsItemTypedDict
from .openairesponsesrefusalcontent import (
    OpenAIResponsesRefusalContent,
    OpenAIResponsesRefusalContentTypedDict,
)
from .outputcodeinterpretercallitem import (
    OutputCodeInterpreterCallItem,
    OutputCodeInterpreterCallItemTypedDict,
)
from .outputcomputercallitem import (
    OutputComputerCallItem,
    OutputComputerCallItemTypedDict,
)
from .outputfilesearchcallitem import (
    OutputFileSearchCallItem,
    OutputFileSearchCallItemTypedDict,
)
from .outputimagegenerationcallitem import (
    OutputImageGenerationCallItem,
    OutputImageGenerationCallItemTypedDict,
)
from .outputwebsearchcallitem import (
    OutputWebSearchCallItem,
    OutputWebSearchCallItemTypedDict,
)
from .outputwebsearchservertoolitem import (
    OutputWebSearchServerToolItem,
    OutputWebSearchServerToolItemTypedDict,
)
from .reasoningformat import ReasoningFormat
from .reasoningitem import ReasoningItem, ReasoningItemTypedDict
from .reasoningsummarytext import ReasoningSummaryText, ReasoningSummaryTextTypedDict
from .reasoningtextcontent import ReasoningTextContent, ReasoningTextContentTypedDict
from .responseoutputtext import ResponseOutputText, ResponseOutputTextTypedDict
from .shellcallitem import ShellCallItem, ShellCallItemTypedDict
from .shellcalloutputitem import ShellCallOutputItem, ShellCallOutputItemTypedDict
from .toolsearchcallitem import ToolSearchCallItem, ToolSearchCallItemTypedDict
from .toolsearchoutputitem import ToolSearchOutputItem, ToolSearchOutputItemTypedDict
from melara.types import (
    BaseModel,
    Nullable,
    OptionalNullable,
    UNSET,
    UNSET_SENTINEL,
)
from melara.utils import get_discriminator
import pydantic
from pydantic import Discriminator, Tag, model_serializer
from typing import List, Literal, Optional, Union
from typing_extensions import Annotated, NotRequired, TypeAliasType, TypedDict


InputsStatusInProgress2 = Literal["in_progress",]


InputsStatusIncomplete2 = Literal["incomplete",]


InputsStatusCompleted2 = Literal["completed",]


InputsStatusUnion2TypedDict = TypeAliasType(
    "InputsStatusUnion2TypedDict",
    Union[InputsStatusCompleted2, InputsStatusIncomplete2, InputsStatusInProgress2],
)


InputsStatusUnion2 = TypeAliasType(
    "InputsStatusUnion2",
    Union[InputsStatusCompleted2, InputsStatusIncomplete2, InputsStatusInProgress2],
)


InputsTypeReasoning = Literal["reasoning",]


class InputsReasoningTypedDict(TypedDict):
    r"""An output item containing reasoning"""

    id: str
    summary: Nullable[List[ReasoningSummaryTextTypedDict]]
    type: InputsTypeReasoning
    content: NotRequired[Nullable[List[ReasoningTextContentTypedDict]]]
    encrypted_content: NotRequired[Nullable[str]]
    status: NotRequired[InputsStatusUnion2TypedDict]
    format_: NotRequired[Nullable[ReasoningFormat]]
    signature: NotRequired[Nullable[str]]
    r"""A signature for the reasoning content, used for verification"""


class InputsReasoning(BaseModel):
    r"""An output item containing reasoning"""

    id: str

    summary: Nullable[List[ReasoningSummaryText]]

    type: InputsTypeReasoning

    content: OptionalNullable[List[ReasoningTextContent]] = UNSET

    encrypted_content: OptionalNullable[str] = UNSET

    status: Optional[InputsStatusUnion2] = None

    format_: Annotated[
        OptionalNullable[ReasoningFormat], pydantic.Field(alias="format")
    ] = UNSET

    signature: OptionalNullable[str] = UNSET
    r"""A signature for the reasoning content, used for verification"""

    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(
            ["content", "encrypted_content", "status", "format", "signature"]
        )
        nullable_fields = set(
            ["content", "encrypted_content", "summary", "format", "signature"]
        )
        serialized = handler(self)
        m = {}

        for n, f in type(self).model_fields.items():
            k = f.alias or n
            val = serialized.get(k, serialized.get(n))
            is_nullable_and_explicitly_set = (
                k in nullable_fields
                and (self.__pydantic_fields_set__.intersection({n}))  # pylint: disable=no-member
            )

            if val != UNSET_SENTINEL:
                if (
                    val is not None
                    or k not in optional_fields
                    or is_nullable_and_explicitly_set
                ):
                    m[k] = val

        return m


InputsContent1TypedDict = TypeAliasType(
    "InputsContent1TypedDict",
    Union[OpenAIResponsesRefusalContentTypedDict, ResponseOutputTextTypedDict],
)


InputsContent1 = Annotated[
    Union[
        Annotated[ResponseOutputText, Tag("output_text")],
        Annotated[OpenAIResponsesRefusalContent, Tag("refusal")],
    ],
    Discriminator(lambda m: get_discriminator(m, "type", "type")),
]


InputsContent2TypedDict = TypeAliasType(
    "InputsContent2TypedDict", Union[List[InputsContent1TypedDict], str]
)


InputsContent2 = TypeAliasType("InputsContent2", Union[List[InputsContent1], str])


InputsPhaseFinalAnswer = Literal["final_answer",]


InputsPhaseCommentary = Literal["commentary",]


InputsPhaseUnionTypedDict = TypeAliasType(
    "InputsPhaseUnionTypedDict", Union[InputsPhaseCommentary, InputsPhaseFinalAnswer]
)
r"""The phase of an assistant message. Use `commentary` for an intermediate assistant message and `final_answer` for the final assistant message. For follow-up requests with models like `gpt-5.3-codex` and later, preserve and resend phase on all assistant messages. Omitting it can degrade performance. Not used for user messages."""


InputsPhaseUnion = TypeAliasType(
    "InputsPhaseUnion", Union[InputsPhaseCommentary, InputsPhaseFinalAnswer]
)
r"""The phase of an assistant message. Use `commentary` for an intermediate assistant message and `final_answer` for the final assistant message. For follow-up requests with models like `gpt-5.3-codex` and later, preserve and resend phase on all assistant messages. Omitting it can degrade performance. Not used for user messages."""


InputsRole = Literal["assistant",]


InputsStatusInProgress1 = Literal["in_progress",]


InputsStatusIncomplete1 = Literal["incomplete",]


InputsStatusCompleted1 = Literal["completed",]


InputsStatusUnion1TypedDict = TypeAliasType(
    "InputsStatusUnion1TypedDict",
    Union[InputsStatusCompleted1, InputsStatusIncomplete1, InputsStatusInProgress1],
)


InputsStatusUnion1 = TypeAliasType(
    "InputsStatusUnion1",
    Union[InputsStatusCompleted1, InputsStatusIncomplete1, InputsStatusInProgress1],
)


InputsTypeMessage = Literal["message",]


class InputsMessageTypedDict(TypedDict):
    r"""An output message item"""

    content: Nullable[InputsContent2TypedDict]
    id: str
    role: InputsRole
    phase: NotRequired[Nullable[InputsPhaseUnionTypedDict]]
    r"""The phase of an assistant message. Use `commentary` for an intermediate assistant message and `final_answer` for the final assistant message. For follow-up requests with models like `gpt-5.3-codex` and later, preserve and resend phase on all assistant messages. Omitting it can degrade performance. Not used for user messages."""
    status: NotRequired[InputsStatusUnion1TypedDict]
    type: NotRequired[InputsTypeMessage]


class InputsMessage(BaseModel):
    r"""An output message item"""

    content: Nullable[InputsContent2]

    id: str

    role: InputsRole

    phase: OptionalNullable[InputsPhaseUnion] = UNSET
    r"""The phase of an assistant message. Use `commentary` for an intermediate assistant message and `final_answer` for the final assistant message. For follow-up requests with models like `gpt-5.3-codex` and later, preserve and resend phase on all assistant messages. Omitting it can degrade performance. Not used for user messages."""

    status: Optional[InputsStatusUnion1] = None

    type: Optional[InputsTypeMessage] = "message"

    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(["phase", "status", "type"])
        nullable_fields = set(["content", "phase"])
        serialized = handler(self)
        m = {}

        for n, f in type(self).model_fields.items():
            k = f.alias or n
            val = serialized.get(k, serialized.get(n))
            is_nullable_and_explicitly_set = (
                k in nullable_fields
                and (self.__pydantic_fields_set__.intersection({n}))  # pylint: disable=no-member
            )

            if val != UNSET_SENTINEL:
                if (
                    val is not None
                    or k not in optional_fields
                    or is_nullable_and_explicitly_set
                ):
                    m[k] = val

        return m


InputsUnion1TypedDict = TypeAliasType(
    "InputsUnion1TypedDict",
    Union[
        ItemReferenceItemTypedDict,
        ConfigurationUpdateItemTypedDict,
        ContextCompactionItemTypedDict,
        EasyInputMessageTypedDict,
        InputMessageItemTypedDict,
        LocalShellCallOutputItemTypedDict,
        CustomToolCallOutputItemTypedDict,
        AdditionalToolsItemTypedDict,
        CompactionItemTypedDict,
        OutputFileSearchCallItemTypedDict,
        ApplyPatchCallOutputItemTypedDict,
        OutputImageGenerationCallItemTypedDict,
        OutputWebSearchCallItemTypedDict,
        OutputWebSearchServerToolItemTypedDict,
        McpApprovalResponseItemTypedDict,
        ApplyPatchCallItemTypedDict,
        McpApprovalRequestItemTypedDict,
        McpListToolsItemTypedDict,
        FunctionCallOutputItemTypedDict,
        LocalShellCallItemTypedDict,
        ToolSearchOutputItemTypedDict,
        ToolSearchCallItemTypedDict,
        OutputComputerCallItemTypedDict,
        InputsMessageTypedDict,
        AgentMessageItemTypedDict,
        ShellCallItemTypedDict,
        OutputCodeInterpreterCallItemTypedDict,
        McpCallItemTypedDict,
        InputsReasoningTypedDict,
        ReasoningItemTypedDict,
        CustomToolCallItemTypedDict,
        ShellCallOutputItemTypedDict,
        FunctionCallItemTypedDict,
    ],
)


InputsUnion1 = TypeAliasType(
    "InputsUnion1",
    Union[
        ItemReferenceItem,
        ConfigurationUpdateItem,
        ContextCompactionItem,
        EasyInputMessage,
        InputMessageItem,
        LocalShellCallOutputItem,
        CustomToolCallOutputItem,
        AdditionalToolsItem,
        CompactionItem,
        OutputFileSearchCallItem,
        ApplyPatchCallOutputItem,
        OutputImageGenerationCallItem,
        OutputWebSearchCallItem,
        OutputWebSearchServerToolItem,
        McpApprovalResponseItem,
        ApplyPatchCallItem,
        McpApprovalRequestItem,
        McpListToolsItem,
        FunctionCallOutputItem,
        LocalShellCallItem,
        ToolSearchOutputItem,
        ToolSearchCallItem,
        OutputComputerCallItem,
        InputsMessage,
        AgentMessageItem,
        ShellCallItem,
        OutputCodeInterpreterCallItem,
        McpCallItem,
        InputsReasoning,
        ReasoningItem,
        CustomToolCallItem,
        ShellCallOutputItem,
        FunctionCallItem,
    ],
)


InputsUnionTypedDict = TypeAliasType(
    "InputsUnionTypedDict", Union[str, List[InputsUnion1TypedDict]]
)
r"""Input for a response request - can be a string or array of items"""


InputsUnion = TypeAliasType("InputsUnion", Union[str, List[InputsUnion1]])
r"""Input for a response request - can be a string or array of items"""


try:
    InputsReasoning.model_rebuild()
except NameError:
    pass

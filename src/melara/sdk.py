from .basesdk import BaseSDK
from .httpclient import (
    AsyncHttpClient,
    HttpClient,
    close_configuration_clients,
)
from .sdkconfiguration import SDKConfiguration
from .utils.logger import Logger, get_default_logger
from .utils.retries import RetryConfig
import asyncio
import importlib
from melara.locales import en as messages
from melara import components, utils
from melara._hooks import SDKHooks
from melara.models import internal
from melara.types import OptionalNullable, UNSET
import sys
from typing import Any, Callable, Dict, Mapping, Optional, Sequence, TYPE_CHECKING, Union
import weakref

if TYPE_CHECKING:
    from melara.call_model import (
        AgentTool,
        CallModelEvent,
        CallModelResult,
        ConversationState,
        StopCondition,
        ToolOutputInput,
    )
    from melara.chat import Chat
    from melara.responses import Responses
    from melara.beta import Beta
    from melara.embeddings import Embeddings
    from melara.models_ import Models
    from melara.images import Images
    from melara.guardrails import Guardrails
    from melara.tts import TTS
    from melara.stt import STT
    from melara.realtime import Realtime
    from melara.search import Search
    from melara.videos import Videos
    from melara.batches import Batches
    from melara.rerank import Rerank
    from melara.decisions import Decisions
    from melara.extractions import Extractions
    from melara.generations import Generations
    from melara.tools import Tools
    from melara.messages import Messages


class Melara(BaseSDK):
    """Melara inference client."""

    chat: "Chat"
    responses: "Responses"
    beta: "Beta"
    embeddings: "Embeddings"
    models: "Models"
    images: "Images"
    tts: "TTS"
    guardrails: "Guardrails"
    stt: "STT"
    realtime: "Realtime"
    search: "Search"
    videos: "Videos"
    batches: "Batches"
    rerank: "Rerank"
    decisions: "Decisions"
    extractions: "Extractions"
    generations: "Generations"
    tools: "Tools"
    messages: "Messages"
    _sub_sdk_map = {
        "chat": ("melara.chat", "Chat"),
        "responses": ("melara.responses", "Responses"),
        "beta": ("melara.beta", "Beta"),
        "embeddings": ("melara.embeddings", "Embeddings"),
        "models": ("melara.models_", "Models"),
        "images": ("melara.images", "Images"),
        "guardrails": ("melara.guardrails", "Guardrails"),
        "tts": ("melara.tts", "TTS"),
        "stt": ("melara.stt", "STT"),
        "realtime": ("melara.realtime", "Realtime"),
        "search": ("melara.search", "Search"),
        "videos": ("melara.videos", "Videos"),
        "batches": ("melara.batches", "Batches"),
        "rerank": ("melara.rerank", "Rerank"),
        "decisions": ("melara.decisions", "Decisions"),
        "extractions": ("melara.extractions", "Extractions"),
        "generations": ("melara.generations", "Generations"),
        "tools": ("melara.tools", "Tools"),
        "messages": ("melara.messages", "Messages"),
    }

    def __init__(
        self,
        api_key: Optional[Union[Optional[str], Callable[[], Optional[str]]]] = None,
        app_url: Optional[str] = None,
        app_name: Optional[str] = None,
        
        server: Optional[str] = None,
        url_params: Optional[Dict[str, str]] = None,
        server_url: Optional[str] = None,
        client: Optional[HttpClient] = None,
        async_client: Optional[AsyncHttpClient] = None,
        retry_config: OptionalNullable[RetryConfig] = UNSET,
        timeout_ms: Optional[int] = None,
        debug_logger: Optional[Logger] = None,
    ) -> None:
        r"""Instantiates the SDK configuring it with the provided parameters.

        :param api_key: The api_key required for authentication
        :param app_url: Configures the app_url parameter for all supported operations
        :param app_name: Configures the app_name parameter for all supported operations
        :param server: The server by name to use for all methods
        :param server_url: The server URL to use for all methods
        :param url_params: Parameters to optionally template the server URL with
        :param client: The HTTP client to use for all synchronous methods
        :param async_client: The Async HTTP client to use for all asynchronous methods
        :param retry_config: The retry configuration to use for all supported methods
        :param timeout_ms: Optional request timeout applied to each operation in milliseconds
        """
        client_supplied = client is not None
        if client is not None:
            assert issubclass(
                type(client), HttpClient
            ), messages.THE_PROVIDED_CLIENT_MUST_IMPLEMENT_THE_HTTPCLIENT_PROTOCOL

        async_client_supplied = async_client is not None
        if async_client is not None:
            assert issubclass(
                type(async_client), AsyncHttpClient
            ), messages.THE_PROVIDED_ASYNC_CLIENT_MUST_IMPLEMENT_THE_ASYNCHTTPCLIENT_PROTOCOL

        if debug_logger is None:
            debug_logger = get_default_logger()

        security: Any = None
        if api_key is None:
            security = None
        elif callable(api_key):
            # pylint: disable=unnecessary-lambda-assignment
            security = lambda: components.Security(api_key=api_key())
        else:
            security = components.Security(api_key=api_key)

        server_url = utils.get_global_from_env(server_url, "MELARA_BASE_URL", str)
        if server_url is not None:
            if url_params is not None:
                server_url = utils.template_url(server_url, url_params)

        _globals = internal.Globals(
            app_url=utils.get_global_from_env(
                app_url, "MELARA_APP_URL", str
            ),
            app_name=utils.get_global_from_env(
                app_name, "MELARA_APP_NAME", str
            ),
            
        )

        BaseSDK.__init__(
            self,
            SDKConfiguration(
                client=client,
                client_supplied=client_supplied,
                async_client=async_client,
                async_client_supplied=async_client_supplied,
                globals=_globals,
                security=security,
                server_url=server_url,
                server=server,
                retry_config=retry_config,
                timeout_ms=timeout_ms,
                debug_logger=debug_logger,
            ),
            parent_ref=self,
        )

        hooks = SDKHooks()

        # pylint: disable=protected-access
        self.sdk_configuration.__dict__["_hooks"] = hooks

        self.sdk_configuration = hooks.sdk_init(self.sdk_configuration)

        weakref.finalize(
            self,
            close_configuration_clients,
            self.sdk_configuration,
        )

    def dynamic_import(self, modname, retries=3):
        for attempt in range(retries):
            try:
                return importlib.import_module(modname)
            except KeyError:
                # Clear any half-initialized module and retry
                sys.modules.pop(modname, None)
                if attempt == retries - 1:
                    break
        raise KeyError(messages.FAILED_TO_IMPORT_MODULE_AFTER_ATTEMPTS.format(value0=modname, value1=retries))

    def __getattr__(self, name: str):
        if name in self._sub_sdk_map:
            module_path, class_name = self._sub_sdk_map[name]
            try:
                module = self.dynamic_import(module_path)
                klass = getattr(module, class_name)
                instance = klass(self.sdk_configuration, parent_ref=self)
                setattr(self, name, instance)
                return instance
            except ImportError as e:
                raise AttributeError(
                    messages.FAILED_TO_IMPORT_MODULE_FOR_ATTRIBUTE.format(value0=module_path, value1=name, value2=e)
                ) from e
            except AttributeError as e:
                raise AttributeError(
                    messages.FAILED_TO_FIND_CLASS_IN_MODULE_FOR_ATTRIBUTE.format(value0=class_name, value1=module_path, value2=name, value3=e)
                ) from e

        raise AttributeError(
            messages.OBJECT_HAS_NO_ATTRIBUTE.format(value0=type(self).__name__, value1=name)
        )

    def __dir__(self):
        default_attrs = list(super().__dir__())
        lazy_attrs = list(self._sub_sdk_map.keys())
        return sorted(list(set(default_attrs + lazy_attrs)))

    def call_model(
        self,
        *,
        model: Optional[str] = None,
        prompt: Optional[str] = None,
        input: Optional[Union[str, Sequence[Mapping[str, Any]]]] = None,
        instructions: Optional[str] = None,
        max_output_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
        reasoning: Optional[Mapping[str, Any]] = None,
        guardrails: Optional[Sequence[str]] = None,
        tools: Optional[Sequence[Any]] = None,
        tool_choice: Optional[Union[str, Mapping[str, Any]]] = None,
        parallel_tool_calls: Optional[bool] = None,
        max_turns: int = 10,
        stop_when: Optional[Sequence["StopCondition"]] = None,
        stream: bool = False,
        on_event: Optional[Callable[["CallModelEvent"], None]] = None,
        state: Optional["ConversationState"] = None,
        approve_tool_calls: Optional[Sequence[str]] = None,
        reject_tool_calls: Optional[Union[Sequence[str], Mapping[str, str]]] = None,
        tool_outputs: Optional[Sequence["ToolOutputInput"]] = None,
        cancel_event: Optional[Any] = None,
        hooks: Optional[Any] = None,
        doom_loop: Optional[Any] = None,
        retries: OptionalNullable[RetryConfig] = UNSET,
        server_url: Optional[str] = None,
        timeout_ms: Optional[int] = None,
        http_headers: Optional[Mapping[str, str]] = None,
    ) -> "CallModelResult":
        from melara.call_model import run_call_model

        return run_call_model(
            self,
            model=model,
            prompt=prompt,
            input=input,
            instructions=instructions,
            max_output_tokens=max_output_tokens,
            temperature=temperature,
            top_p=top_p,
            reasoning=reasoning,
            guardrails=guardrails,
            tools=tools,
            tool_choice=tool_choice,
            parallel_tool_calls=parallel_tool_calls,
            max_turns=max_turns,
            stop_when=stop_when,
            stream=stream,
            on_event=on_event,
            state=state,
            approve_tool_calls=approve_tool_calls,
            reject_tool_calls=reject_tool_calls,
            tool_outputs=tool_outputs,
            cancel_event=cancel_event,
            hooks=hooks,
            doom_loop=doom_loop,
            retries=retries,
            server_url=server_url,
            timeout_ms=timeout_ms,
            http_headers=http_headers,
        )

    async def call_model_async(
        self,
        *,
        model: Optional[str] = None,
        prompt: Optional[str] = None,
        input: Optional[Union[str, Sequence[Mapping[str, Any]]]] = None,
        instructions: Optional[str] = None,
        max_output_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
        reasoning: Optional[Mapping[str, Any]] = None,
        guardrails: Optional[Sequence[str]] = None,
        tools: Optional[Sequence[Any]] = None,
        tool_choice: Optional[Union[str, Mapping[str, Any]]] = None,
        parallel_tool_calls: Optional[bool] = None,
        max_turns: int = 10,
        stop_when: Optional[Sequence["StopCondition"]] = None,
        stream: bool = False,
        on_event: Optional[Callable[["CallModelEvent"], Any]] = None,
        state: Optional["ConversationState"] = None,
        approve_tool_calls: Optional[Sequence[str]] = None,
        reject_tool_calls: Optional[Union[Sequence[str], Mapping[str, str]]] = None,
        tool_outputs: Optional[Sequence["ToolOutputInput"]] = None,
        cancel_event: Optional[Any] = None,
        hooks: Optional[Any] = None,
        doom_loop: Optional[Any] = None,
        retries: OptionalNullable[RetryConfig] = UNSET,
        server_url: Optional[str] = None,
        timeout_ms: Optional[int] = None,
        http_headers: Optional[Mapping[str, str]] = None,
    ) -> "CallModelResult":
        from melara.call_model import run_call_model_async

        return await run_call_model_async(
            self,
            model=model,
            prompt=prompt,
            input=input,
            instructions=instructions,
            max_output_tokens=max_output_tokens,
            temperature=temperature,
            top_p=top_p,
            reasoning=reasoning,
            guardrails=guardrails,
            tools=tools,
            tool_choice=tool_choice,
            parallel_tool_calls=parallel_tool_calls,
            max_turns=max_turns,
            stop_when=stop_when,
            stream=stream,
            on_event=on_event,
            state=state,
            approve_tool_calls=approve_tool_calls,
            reject_tool_calls=reject_tool_calls,
            tool_outputs=tool_outputs,
            cancel_event=cancel_event,
            hooks=hooks,
            doom_loop=doom_loop,
            retries=retries,
            server_url=server_url,
            timeout_ms=timeout_ms,
            http_headers=http_headers,
        )

    def close(self) -> None:
        sync_client = self.sdk_configuration.__dict__.get("_client")
        async_client = self.sdk_configuration.__dict__.get("_async_client")
        self.sdk_configuration.client = None
        self.sdk_configuration.async_client = None
        if sync_client is not None and not self.sdk_configuration.client_supplied:
            sync_client.close()
        if async_client is not None and not self.sdk_configuration.async_client_supplied:
            try:
                loop = asyncio.get_running_loop()
                asyncio.run_coroutine_threadsafe(async_client.aclose(), loop)
            except RuntimeError:
                try:
                    asyncio.run(async_client.aclose())
                except RuntimeError:
                    pass

    async def aclose(self) -> None:
        sync_client = self.sdk_configuration.__dict__.get("_client")
        async_client = self.sdk_configuration.__dict__.get("_async_client")
        self.sdk_configuration.client = None
        self.sdk_configuration.async_client = None
        if async_client is not None and not self.sdk_configuration.async_client_supplied:
            await async_client.aclose()
        if sync_client is not None and not self.sdk_configuration.client_supplied:
            sync_client.close()

    def __enter__(self):
        return self

    async def __aenter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.aclose()

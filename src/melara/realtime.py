"""Realtime WebSocket sessions over the gateway's /v1/realtime."""

import json
from typing import Any, AsyncIterator, Callable, Dict, Iterator, List, Mapping, Optional
from urllib.parse import urlencode, urlsplit, urlunsplit

import httpx
from websockets.asyncio.client import ClientConnection as AsyncClientConnection
from websockets.asyncio.client import connect as connect_async
from websockets.exceptions import ConnectionClosed, ConnectionClosedOK, InvalidStatus
from websockets.sync.client import ClientConnection, connect as connect_sync
from websockets.typing import Subprotocol

from melara import components, errors, utils
from melara._hooks import BeforeRequestContext, HookContext
from melara.locales import en as messages
from melara.types import OptionalNullable, UNSET
from melara.utils import get_security_from_env
from melara.utils.error_mapping import build_http_status_error

from .basesdk import BaseSDK

RealtimeEvent = Dict[str, Any]
_PROTOCOLS: List[Subprotocol] = [Subprotocol("realtime")]
_DEFAULT_MAX_SIZE = 1 << 20


def browser_subprotocols(client_secret: str) -> List[str]:
    if not isinstance(client_secret, str) or not client_secret:
        raise ValueError(messages.REALTIME_CLIENT_SECRET_INVALID)
    for ch in client_secret:
        code = ord(ch)
        if code <= 0x20 or code >= 0x7F or ch in ',";':
            raise ValueError(messages.REALTIME_CLIENT_SECRET_INVALID)
    return ["realtime", f"openai-insecure-api-key.{client_secret}"]


class RealtimeError(Exception):
    """A Realtime session that could not open or that closed abnormally."""

    def __init__(self, message: str, code: Optional[int] = None, reason: Optional[str] = None):
        super().__init__(message)
        self.code = code
        self.reason = reason


def realtime_url(base_url: str, model: str) -> str:
    """Converts an inference base address (including /v1) into its Realtime WebSocket address for one model."""
    parts = urlsplit(base_url)
    scheme = "ws" if parts.scheme in ("http", "ws") else "wss"
    return urlunsplit((scheme, parts.netloc, parts.path.rstrip("/") + "/realtime", urlencode({"model": model}), ""))


def _event(message: Any) -> Optional[RealtimeEvent]:
    if not isinstance(message, str):
        return None
    try:
        event = json.loads(message)
    except ValueError:
        return None
    return event if isinstance(event, dict) and isinstance(event.get("type"), str) else None


def _closed(error: ConnectionClosed) -> RealtimeError:
    frame = error.rcvd
    code = frame.code if frame is not None else 1006
    reason = frame.reason if frame is not None else ""
    return RealtimeError(messages.REALTIME_CLOSED.format(value0=code, value1=reason), code, reason)


def _refused(error: InvalidStatus) -> RealtimeError:
    status = error.response.status_code
    return RealtimeError(messages.REALTIME_REFUSED.format(value0=status), status)


class RealtimeConnection:
    """An open Realtime session. Iterate it for server events; iteration ends when the server closes normally."""

    def __init__(self, socket: ClientConnection):
        self._socket = socket

    def send(self, event: Mapping[str, Any]) -> None:
        try:
            self._socket.send(json.dumps(event))
        except ConnectionClosed as error:
            raise _closed(error) from error

    def recv(self) -> RealtimeEvent:
        """Returns the next server event; raises StopIteration after a normal close."""
        while True:
            try:
                event = _event(self._socket.recv())
            except ConnectionClosedOK as error:
                raise StopIteration from error
            except ConnectionClosed as error:
                raise _closed(error) from error
            if event is not None:
                return event

    def __iter__(self) -> Iterator[RealtimeEvent]:
        while True:
            try:
                yield self.recv()
            except StopIteration:
                return

    def close(self, code: int = 1000, reason: str = "") -> None:
        self._socket.close(code, reason)

    def __enter__(self) -> "RealtimeConnection":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


class AsyncRealtimeConnection:
    """An open Realtime session for asyncio code."""

    def __init__(self, socket: AsyncClientConnection):
        self._socket = socket

    async def send(self, event: Mapping[str, Any]) -> None:
        try:
            await self._socket.send(json.dumps(event))
        except ConnectionClosed as error:
            raise _closed(error) from error

    async def recv(self) -> RealtimeEvent:
        """Returns the next server event; raises StopAsyncIteration after a normal close."""
        while True:
            try:
                event = _event(await self._socket.recv())
            except ConnectionClosedOK as error:
                raise StopAsyncIteration from error
            except ConnectionClosed as error:
                raise _closed(error) from error
            if event is not None:
                return event

    def __aiter__(self) -> AsyncIterator[RealtimeEvent]:
        return self

    async def __anext__(self) -> RealtimeEvent:
        return await self.recv()

    async def close(self, code: int = 1000, reason: str = "") -> None:
        await self._socket.close(code, reason)

    async def __aenter__(self) -> "AsyncRealtimeConnection":
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.close()


class _RealtimeBase(BaseSDK):
    def _base_url(self, server_url: Optional[str]) -> str:
        return server_url if server_url is not None else self._get_url(None, None)

    def _headers(self, http_headers: Optional[Mapping[str, str]] = None) -> Dict[str, str]:
        configured = self.sdk_configuration.security
        security = get_security_from_env(configured() if callable(configured) else configured, components.Security)
        auth_headers, _ = utils.get_security(security, None) if security is not None else ({}, {})
        if not auth_headers.get("Authorization"):
            raise RealtimeError(messages.REALTIME_API_KEY_MISSING)
        attribution = {
            "X-Melara-App-Name": self.sdk_configuration.globals.app_name,
            "X-Melara-App-Url": self.sdk_configuration.globals.app_url,
        }
        merged: Dict[str, str] = {
            **auth_headers,
            **{name: value for name, value in attribution.items() if value},
        }
        if http_headers:
            merged.update(http_headers)
        return merged


class RealtimeClientSecrets(_RealtimeBase):
    """Short-lived secrets that let a browser open one Realtime session without the API key."""

    def _request(
        self,
        model: str,
        expires_after_seconds: Optional[int],
        server_url: Optional[str],
        is_async: bool,
        timeout_ms: Optional[int] = None,
        http_headers: Optional[Mapping[str, str]] = None,
    ):
        body: Dict[str, Any] = {"session": {"type": "realtime", "model": model}}
        if expires_after_seconds is not None:
            body["expires_after"] = {"anchor": "created_at", "seconds": expires_after_seconds}
        build = self._build_request_async if is_async else self._build_request
        effective_timeout = timeout_ms if timeout_ms is not None else self.sdk_configuration.timeout_ms
        return build(
            method="POST", path="/realtime/client_secrets", base_url=self._base_url(server_url), url_variables=None,
            request=None, request_body_required=True, request_has_path_params=False, request_has_query_params=False,
            user_agent_header="user-agent", accept_header_value="application/json",
            security=self.sdk_configuration.security, timeout_ms=effective_timeout,
            get_serialized_body=lambda: utils.SerializedRequestBody(
                media_type="application/json", content=json.dumps(body).encode()
            ),
            http_headers={
                name: value
                for name, value in self._headers(http_headers).items()
                if name.lower() != "authorization"
            },
        )

    def _hook_context(self, base_url: str):
        return HookContext(
            config=self.sdk_configuration, base_url=base_url, operation_id="createRealtimeClientSecret",
            oauth2_scopes=None, security_source=get_security_from_env(self.sdk_configuration.security, components.Security),
            tags=["Realtime"], extensions=None,
        )

    def _result(self, response: Any, model: str, base_url: str) -> Dict[str, Any]:
        if response.status_code >= 400:
            raise build_http_status_error(response, utils.stream_to_text(response))
        if not utils.match_response(response, "2XX", "application/json"):
            raise errors.MelaraDefaultError(messages.API_ERROR_OCCURRED, response, utils.stream_to_text(response))
        try:
            payload = response.json()
        except ValueError as exc:
            raise errors.ResponseValidationError(
                messages.RESPONSE_VALIDATION_FAILED, response, exc, response.text
            ) from exc
        if not isinstance(payload, dict) or not isinstance(payload.get("value"), str) or not payload["value"]:
            raise errors.MelaraDefaultError(messages.API_ERROR_OCCURRED, response, response.text)
        result: Dict[str, Any] = {"value": payload["value"], "url": realtime_url(base_url, model)}
        if isinstance(payload.get("expires_at"), int):
            result["expires_at"] = payload["expires_at"]
        return result

    def create(
        self,
        *,
        model: str,
        expires_after_seconds: Optional[int] = None,
        server_url: Optional[str] = None,
        timeout_ms: Optional[int] = None,
        http_headers: Optional[Mapping[str, str]] = None,
        retries: OptionalNullable[utils.RetryConfig] = UNSET,
    ) -> Dict[str, Any]:
        """Creates a client secret from a trusted server. Returns value, url and expires_at. Send session settings
        with session.update after connecting."""
        base_url = self._base_url(server_url)
        eff_retries = retries
        if eff_retries == UNSET:
            eff_retries = (
                self.sdk_configuration.retry_config
                if self.sdk_configuration.retry_config is not UNSET
                else utils.DEFAULT_RETRY_CONFIG
            )
        retry_config = (
            (eff_retries, utils.RETRY_STATUS_CODES)
            if isinstance(eff_retries, utils.RetryConfig)
            else None
        )
        response = self.do_request(
            hook_ctx=self._hook_context(base_url),
            request=self._request(model, expires_after_seconds, server_url, False, timeout_ms, http_headers),
            is_error_status_code=lambda code: utils.match_status_codes(["4XX", "5XX"], code),
            retry_config=retry_config,
        )
        return self._result(response, model, base_url)

    async def create_async(
        self,
        *,
        model: str,
        expires_after_seconds: Optional[int] = None,
        server_url: Optional[str] = None,
        timeout_ms: Optional[int] = None,
        http_headers: Optional[Mapping[str, str]] = None,
        retries: OptionalNullable[utils.RetryConfig] = UNSET,
    ) -> Dict[str, Any]:
        base_url = self._base_url(server_url)
        eff_retries = retries
        if eff_retries == UNSET:
            eff_retries = (
                self.sdk_configuration.retry_config
                if self.sdk_configuration.retry_config is not UNSET
                else utils.DEFAULT_RETRY_CONFIG
            )
        retry_config = (
            (eff_retries, utils.RETRY_STATUS_CODES)
            if isinstance(eff_retries, utils.RetryConfig)
            else None
        )
        response = await self.do_request_async(
            hook_ctx=self._hook_context(base_url),
            request=self._request(model, expires_after_seconds, server_url, True, timeout_ms, http_headers),
            is_error_status_code=lambda code: utils.match_status_codes(["4XX", "5XX"], code),
            retry_config=retry_config,
        )
        return self._result(response, model, base_url)


class Realtime(_RealtimeBase):
    """Realtime voice and text sessions. Connect from a trusted server; browsers use client secrets."""

    @property
    def client_secrets(self) -> RealtimeClientSecrets:
        return RealtimeClientSecrets(self.sdk_configuration, parent_ref=self.parent_ref)

    def _prepare_headers(
        self,
        base_url: str,
        ws_url: str,
        http_headers: Optional[Mapping[str, str]],
    ) -> Dict[str, str]:
        headers = self._headers(http_headers)
        hooks = self.sdk_configuration.__dict__.get("_hooks")
        if hooks is not None:
            hook_ctx = HookContext(
                config=self.sdk_configuration,
                base_url=base_url,
                operation_id="createRealtimeSession",
                oauth2_scopes=None,
                security_source=get_security_from_env(self.sdk_configuration.security, components.Security),
                tags=["Realtime"],
                extensions=None,
            )
            synthetic = httpx.Request("GET", ws_url.replace("ws://", "http://", 1).replace("wss://", "https://", 1), headers=headers)
            modified = hooks.before_request(BeforeRequestContext(hook_ctx), synthetic)
            headers = dict(modified.headers)
        return headers

    def connect(
        self,
        *,
        model: str,
        server_url: Optional[str] = None,
        open_timeout: Optional[float] = 10,
        max_size: Optional[int] = _DEFAULT_MAX_SIZE,
        http_headers: Optional[Mapping[str, str]] = None,
        connect_fn: Optional[Callable[..., Any]] = None,
    ) -> RealtimeConnection:
        """Opens a session with the client's API key; use it as a context manager to close it."""
        base_url = self._base_url(server_url)
        ws_url = realtime_url(base_url, model)
        headers = self._prepare_headers(base_url, ws_url, http_headers)
        opener = connect_fn if connect_fn is not None else connect_sync
        try:
            socket = opener(
                ws_url,
                additional_headers=headers,
                subprotocols=_PROTOCOLS,
                user_agent_header=self.sdk_configuration.user_agent,
                open_timeout=open_timeout,
                max_size=max_size,
            )
        except InvalidStatus as error:
            raise _refused(error) from error
        entered = socket.__enter__() if hasattr(socket, "__enter__") else socket
        return RealtimeConnection(entered)

    async def connect_async(
        self,
        *,
        model: str,
        server_url: Optional[str] = None,
        open_timeout: Optional[float] = 10,
        max_size: Optional[int] = _DEFAULT_MAX_SIZE,
        http_headers: Optional[Mapping[str, str]] = None,
        connect_fn: Optional[Callable[..., Any]] = None,
    ) -> AsyncRealtimeConnection:
        base_url = self._base_url(server_url)
        ws_url = realtime_url(base_url, model)
        headers = self._prepare_headers(base_url, ws_url, http_headers)
        opener = connect_fn if connect_fn is not None else connect_async
        try:
            socket = await opener(
                ws_url,
                additional_headers=headers,
                subprotocols=_PROTOCOLS,
                user_agent_header=self.sdk_configuration.user_agent,
                open_timeout=open_timeout,
                max_size=max_size,
            )
        except InvalidStatus as error:
            raise _refused(error) from error
        return AsyncRealtimeConnection(socket)

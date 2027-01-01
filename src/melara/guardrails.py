import json
import re
from typing import Any, Dict, List, Mapping, Optional, Tuple

from typing_extensions import Literal, NotRequired, TypedDict, Unpack

from melara.locales import en as messages
from melara import components, errors, utils
from melara._hooks import HookContext
from melara.types import OptionalNullable, UNSET
from melara.utils import get_security_from_env
from melara.utils.error_mapping import build_http_status_error
from .basesdk import BaseSDK


class GuardrailPattern(TypedDict):
    id: NotRequired[str]
    name: str
    pattern: str
    action: Literal["redact", "block"]


class DeleteGuard(TypedDict, total=False):
    action: Literal["flag", "block"]
    remote_folders: List[str]
    shell_tools: List[str]


class CommentGuard(TypedDict, total=False):
    action: Literal["flag", "keep", "drop", "refuse"]
    max_lines: int
    max_line_chars: int
    min_complexity: int
    write_tools: List[str]
    edit_tools: List[str]
    patch_tools: List[str]


class GuardrailFields(TypedDict, total=False):
    name: str
    description: Optional[str]
    status: Literal["active", "disabled"]
    budget: Optional[Dict[str, str]]
    allowed_models: Optional[List[str]]
    blocked_models: Optional[List[str]]
    require_zdr: bool
    require_verified_zdr: bool
    allow_safety_retention: bool
    allow_training: bool
    apply_to_all: bool
    content_filter_builtins: Optional[List[Dict[str, str]]]
    content_filters: Optional[List[GuardrailPattern]]
    content_filter_categories: Optional[List[Dict[str, str]]]
    content_filter_competitors: Optional[Dict[str, Any]]
    content_filter_languages: Optional[List[str]]
    delete_guard: Optional[DeleteGuard]
    comment_guard: Optional[CommentGuard]
    shell_tools: List[str]


class RequestOptions(TypedDict, total=False):
    retries: OptionalNullable[utils.RetryConfig]
    server_url: str
    timeout_ms: int
    http_headers: Mapping[str, str]


class _CreateArguments(GuardrailFields, RequestOptions):
    pass


class _UpdateArguments(_CreateArguments, total=False):
    expected_revision: int


_Operation = Tuple[str, List[str], Optional[Dict[str, Any]]]


def _split(arguments: Mapping[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    options = {k: v for k, v in arguments.items() if k in RequestOptions.__annotations__}
    fields = {k: v for k, v in arguments.items() if k not in options}
    return fields, options


def _assignments(
    key_ids: Optional[List[str]], member_ids: Optional[List[str]]
) -> Dict[str, Any]:
    pairs = (("key_ids", key_ids), ("member_ids", member_ids))
    return {name: value for name, value in pairs if value is not None}


def _segment(identifier: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", identifier):
        raise ValueError(messages.INVALID_IDENTIFIER)
    return identifier


class Guardrails(BaseSDK):
    r"""A workspace's guardrails. Needs a management key, not a model API key."""

    def list(self, *, workspace_id: str, **options: Unpack[RequestOptions]) -> Any:
        return self._send(workspace_id, ("GET", [], None), **options)

    async def list_async(
        self, *, workspace_id: str, **options: Unpack[RequestOptions]
    ) -> Any:
        return await self._send_async(workspace_id, ("GET", [], None), **options)

    def create(
        self, *, workspace_id: str, **arguments: Unpack[_CreateArguments]
    ) -> Any:
        fields, options = _split(arguments)
        return self._send(workspace_id, ("POST", [], fields), **options)

    async def create_async(
        self, *, workspace_id: str, **arguments: Unpack[_CreateArguments]
    ) -> Any:
        fields, options = _split(arguments)
        return await self._send_async(workspace_id, ("POST", [], fields), **options)

    def catalog(self, *, workspace_id: str, **options: Unpack[RequestOptions]) -> Any:
        return self._send(workspace_id, ("GET", ["catalog"], None), **options)

    async def catalog_async(
        self, *, workspace_id: str, **options: Unpack[RequestOptions]
    ) -> Any:
        return await self._send_async(
            workspace_id, ("GET", ["catalog"], None), **options
        )

    def get(
        self,
        *,
        workspace_id: str,
        guardrail_id: str,
        **options: Unpack[RequestOptions],
    ) -> Any:
        return self._send(workspace_id, ("GET", [guardrail_id], None), **options)

    async def get_async(
        self,
        *,
        workspace_id: str,
        guardrail_id: str,
        **options: Unpack[RequestOptions],
    ) -> Any:
        return await self._send_async(
            workspace_id, ("GET", [guardrail_id], None), **options
        )

    def update(
        self,
        *,
        workspace_id: str,
        guardrail_id: str,
        **arguments: Unpack[_UpdateArguments],
    ) -> Any:
        fields, options = _split(arguments)
        return self._send(workspace_id, ("PATCH", [guardrail_id], fields), **options)

    async def update_async(
        self,
        *,
        workspace_id: str,
        guardrail_id: str,
        **arguments: Unpack[_UpdateArguments],
    ) -> Any:
        fields, options = _split(arguments)
        return await self._send_async(
            workspace_id, ("PATCH", [guardrail_id], fields), **options
        )

    def delete(
        self,
        *,
        workspace_id: str,
        guardrail_id: str,
        **options: Unpack[RequestOptions],
    ) -> Any:
        return self._send(workspace_id, ("DELETE", [guardrail_id], None), **options)

    async def delete_async(
        self,
        *,
        workspace_id: str,
        guardrail_id: str,
        **options: Unpack[RequestOptions],
    ) -> Any:
        return await self._send_async(
            workspace_id, ("DELETE", [guardrail_id], None), **options
        )

    def set_assignments(
        self,
        *,
        workspace_id: str,
        guardrail_id: str,
        key_ids: Optional[List[str]] = None,
        member_ids: Optional[List[str]] = None,
        **options: Unpack[RequestOptions],
    ) -> Any:
        body = _assignments(key_ids, member_ids)
        return self._send(
            workspace_id, ("PATCH", [guardrail_id, "assignments"], body), **options
        )

    async def set_assignments_async(
        self,
        *,
        workspace_id: str,
        guardrail_id: str,
        key_ids: Optional[List[str]] = None,
        member_ids: Optional[List[str]] = None,
        **options: Unpack[RequestOptions],
    ) -> Any:
        body = _assignments(key_ids, member_ids)
        return await self._send_async(
            workspace_id, ("PATCH", [guardrail_id, "assignments"], body), **options
        )

    def add_pattern(
        self,
        *,
        workspace_id: str,
        guardrail_id: str,
        name: str,
        pattern: str,
        action: Literal["redact", "block"],
        **options: Unpack[RequestOptions],
    ) -> Any:
        body = {"name": name, "pattern": pattern, "action": action}
        return self._send(
            workspace_id, ("POST", [guardrail_id, "patterns"], body), **options
        )

    async def add_pattern_async(
        self,
        *,
        workspace_id: str,
        guardrail_id: str,
        name: str,
        pattern: str,
        action: Literal["redact", "block"],
        **options: Unpack[RequestOptions],
    ) -> Any:
        body = {"name": name, "pattern": pattern, "action": action}
        return await self._send_async(
            workspace_id, ("POST", [guardrail_id, "patterns"], body), **options
        )

    def remove_pattern(
        self,
        *,
        workspace_id: str,
        guardrail_id: str,
        pattern_id: str,
        **options: Unpack[RequestOptions],
    ) -> Any:
        rest = [guardrail_id, "patterns", pattern_id]
        return self._send(workspace_id, ("DELETE", rest, None), **options)

    async def remove_pattern_async(
        self,
        *,
        workspace_id: str,
        guardrail_id: str,
        pattern_id: str,
        **options: Unpack[RequestOptions],
    ) -> Any:
        rest = [guardrail_id, "patterns", pattern_id]
        return await self._send_async(workspace_id, ("DELETE", rest, None), **options)

    def test(
        self,
        *,
        workspace_id: str,
        guardrail_id: str,
        text: str,
        **options: Unpack[RequestOptions],
    ) -> Any:
        return self._send(
            workspace_id,
            ("POST", [guardrail_id, "test"], {"text": text}),
            **options,
        )

    async def test_async(
        self,
        *,
        workspace_id: str,
        guardrail_id: str,
        text: str,
        **options: Unpack[RequestOptions],
    ) -> Any:
        return await self._send_async(
            workspace_id,
            ("POST", [guardrail_id, "test"], {"text": text}),
            **options,
        )

    def _prepare(
        self,
        build: Any,
        workspace_id: str,
        operation: _Operation,
        options: Mapping[str, Any],
    ) -> Dict[str, Any]:
        method, rest, body = operation
        path = "/".join(
            ["/account/workspaces", _segment(workspace_id), "guardrails"]
            + [_segment(part) for part in rest]
        )
        base_url = options.get("server_url") or self._get_url(None, None)
        # The account routes sit beside the model routes, not under their `/v1`.
        base_url = re.sub(r"/v1/?$", "", base_url)

        timeout_ms = options.get("timeout_ms")
        if timeout_ms is None:
            timeout_ms = self.sdk_configuration.timeout_ms

        serialized = None
        if body is not None:
            serialized = utils.SerializedRequestBody(
                "application/json", content=json.dumps(body, allow_nan=False)
            )

        merged_headers: Dict[str, str] = {}
        caller_headers = options.get("http_headers") or {}
        lower_caller = {k.lower() for k in caller_headers}
        if self.sdk_configuration.globals.app_name and not ({"x-melara-app-name", "x-title"} & lower_caller):
            merged_headers["X-Melara-App-Name"] = self.sdk_configuration.globals.app_name
        if self.sdk_configuration.globals.app_url and not ({"x-melara-app-url", "http-referer"} & lower_caller):
            merged_headers["X-Melara-App-Url"] = self.sdk_configuration.globals.app_url
        merged_headers.update(caller_headers)

        request = build(
            method=method,
            path=path,
            base_url=base_url,
            url_variables=None,
            request=None,
            request_body_required=False,
            request_has_path_params=False,
            request_has_query_params=False,
            user_agent_header="user-agent",
            accept_header_value="application/json",
            http_headers=merged_headers or None,
            security=self.sdk_configuration.security,
            get_serialized_body=lambda: serialized,
            timeout_ms=timeout_ms,
        )

        retries = options.get("retries", UNSET)
        if retries == UNSET:
            if self.sdk_configuration.retry_config is not UNSET:
                retries = self.sdk_configuration.retry_config
            else:
                retries = utils.DEFAULT_RETRY_CONFIG
        retry_config = None
        if isinstance(retries, utils.RetryConfig):
            # A replayed write could save twice; only a rate limit means it did not run.
            codes = ["429"] if method == "POST" else utils.RETRY_STATUS_CODES
            retry_config = (retries, codes)

        return {
            "hook_ctx": HookContext(
                config=self.sdk_configuration,
                base_url=base_url or "",
                operation_id="guardrails",
                oauth2_scopes=None,
                security_source=get_security_from_env(
                    self.sdk_configuration.security, components.Security
                ),
                tags=["Guardrails"],
                extensions=None,
            ),
            "request": request,
            "is_error_status_code": lambda c: utils.match_status_codes(
                ["4XX", "5XX"], c
            ),
            "retry_config": retry_config,
        }

    def _decode_response(self, response: Any) -> Any:
        if response.status_code >= 400:
            raise build_http_status_error(response)
        if response.status_code == 204 or not response.content:
            return None
        try:
            return response.json()
        except ValueError as exc:
            raise errors.ResponseValidationError(
                messages.RESPONSE_VALIDATION_FAILED, response, exc, response.text
            ) from exc

    def _send(
        self, workspace_id: str, operation: _Operation, **options: Any
    ) -> Any:
        prepared = self._prepare(
            self._build_request, workspace_id, operation, options
        )
        response = self.do_request(**prepared)
        return self._decode_response(response)

    async def _send_async(
        self, workspace_id: str, operation: _Operation, **options: Any
    ) -> Any:
        prepared = self._prepare(
            self._build_request_async, workspace_id, operation, options
        )
        response = await self.do_request_async(**prepared)
        return self._decode_response(response)

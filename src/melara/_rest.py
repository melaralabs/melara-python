import datetime
import json
import re
from typing import Any, Callable, Dict, List, Mapping, Optional, Tuple
import posixpath
from urllib.parse import urlencode, urljoin, urlparse

import httpx
from pydantic import BaseModel

from melara import components, errors, utils
from melara._hooks import HookContext
from melara.basesdk import BaseSDK
from melara.locales import en as messages
from melara.types import UNSET
from melara.types.basemodel import Unset
from melara.utils import eventstreaming, get_security_from_env
from melara.utils.error_mapping import build_http_status_error, build_inline_stream_error, unwrap_error_holder
from melara.utils.url import _encode_path_param

_OPTION_KEYS = frozenset({"retries", "server_url", "timeout_ms", "http_headers"})
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def split_options(kwargs: Mapping[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    options = {k: v for k, v in kwargs.items() if k in _OPTION_KEYS}
    fields = {k: v for k, v in kwargs.items() if k not in _OPTION_KEYS}
    return fields, options


def encode_segment(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value or value.strip() != value:
        raise ValueError(messages.NON_EMPTY_STRING_REQUIRED.format(name=name))
    return _encode_path_param(value)


def require_non_empty_str(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(messages.NON_EMPTY_STRING_REQUIRED.format(name=name))
    return value


def validate_int_range(value: Any, low: int, high: Optional[int], err: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < low:
        raise ValueError(err)
    if high is not None and value > high:
        raise ValueError(err)
    return value


def is_iso_date(value: Any) -> bool:
    if not isinstance(value, str) or not _DATE_RE.fullmatch(value):
        return False
    try:
        datetime.date.fromisoformat(value)
        return True
    except ValueError:
        return False


def normalize_provider_in_body(body: Mapping[str, Any]) -> Dict[str, Any]:
    if "provider" not in body:
        return dict(body)
    raw_provider = body["provider"]
    if isinstance(raw_provider, Unset):
        return {k: v for k, v in body.items() if k != "provider"}
    if raw_provider is None:
        return dict(body)
    if isinstance(raw_provider, BaseModel):
        cleaned: Dict[str, Any] = raw_provider.model_dump()
    elif isinstance(raw_provider, Mapping):
        cleaned = dict(raw_provider)
    else:
        raise ValueError(messages.INVALID_VALUE.format(name="provider"))
    if "verifiedZdr" in cleaned:
        camel = cleaned.pop("verifiedZdr")
        if not isinstance(camel, Unset):
            if "verified_zdr" in cleaned and not isinstance(cleaned["verified_zdr"], Unset):
                snake = cleaned["verified_zdr"]
                if type(camel) is not type(snake) or camel != snake:
                    raise ValueError(messages.INVALID_VALUE.format(name="provider.verified_zdr"))
            else:
                cleaned["verified_zdr"] = camel
    if "verified_zdr" in cleaned:
        vz = cleaned["verified_zdr"]
        if vz is None or isinstance(vz, Unset):
            cleaned.pop("verified_zdr")
        elif type(vz) is not bool:
            raise ValueError(messages.INVALID_VALUE.format(name="provider.verified_zdr"))
    if "zdr" in cleaned:
        zv = cleaned["zdr"]
        if zv is None or isinstance(zv, Unset):
            cleaned.pop("zdr")
        elif type(zv) is not bool and (type(zv) is not str or zv != "verified"):
            raise ValueError(messages.INVALID_VALUE.format(name="provider.zdr"))
    return {**body, "provider": cleaned}


def _attribution_headers(sdk: BaseSDK, caller_headers: Optional[Mapping[str, str]]) -> Optional[Dict[str, str]]:
    merged: Dict[str, str] = {}
    headers = caller_headers or {}
    lower = {k.lower() for k in headers}
    if sdk.sdk_configuration.globals.app_name and not ({"x-melara-app-name", "x-title"} & lower):
        merged["X-Melara-App-Name"] = sdk.sdk_configuration.globals.app_name
    if sdk.sdk_configuration.globals.app_url and not ({"x-melara-app-url", "http-referer"} & lower):
        merged["X-Melara-App-Url"] = sdk.sdk_configuration.globals.app_url
    merged.update(headers)
    return merged or None


def _prepare(
    sdk: BaseSDK,
    build: Callable[..., httpx.Request],
    *,
    method: str,
    path: str,
    operation_id: str,
    tag: str,
    query: Optional[Mapping[str, Any]] = None,
    json_body: Optional[Any] = None,
    multipart: Optional[Tuple[Dict[str, Any], List[Tuple[str, Any]]]] = None,
    accept: str = "application/json",
    options: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    opts = options or {}
    base_url = opts.get("server_url") or sdk._get_url(None, None)
    timeout_ms = opts.get("timeout_ms")
    if timeout_ms is None:
        timeout_ms = sdk.sdk_configuration.timeout_ms

    serialized = None
    if multipart is not None:
        data, files = multipart
        if data and "provider" in data and data["provider"] is not None:
            raw_mp_provider = data["provider"]
            if isinstance(raw_mp_provider, str) and raw_mp_provider.strip():
                try:
                    parsed_mp = json.loads(raw_mp_provider)
                except ValueError as exc:
                    raise ValueError(messages.INVALID_VALUE.format(name="provider")) from exc
                normalized_mp = normalize_provider_in_body({"provider": parsed_mp})["provider"]
                data = {**data, "provider": json.dumps(normalized_mp, allow_nan=False)}
            elif not isinstance(raw_mp_provider, str):
                normalized_mp = normalize_provider_in_body({"provider": raw_mp_provider})["provider"]
                data = {**data, "provider": json.dumps(normalized_mp, allow_nan=False)}
        serialized = utils.SerializedRequestBody(
            "multipart/form-data", data=data or None, files=files or None
        )
    elif json_body is not None:
        payload_body = (
            normalize_provider_in_body(json_body)
            if isinstance(json_body, Mapping) and "provider" in json_body
            else json_body
        )
        serialized = utils.SerializedRequestBody(
            "application/json", content=json.dumps(payload_body, allow_nan=False)
        )

    url_override = None
    if query:
        filtered = [(k, str(v)) for k, v in query.items() if v is not None]
        if filtered:
            url_override = f"{base_url.rstrip('/')}{path}?{urlencode(filtered)}"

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
        accept_header_value=accept,
        url_override=url_override,
        http_headers=_attribution_headers(sdk, opts.get("http_headers")),
        security=sdk.sdk_configuration.security,
        get_serialized_body=lambda: serialized,
        timeout_ms=timeout_ms,
    )

    retries = opts.get("retries", UNSET)
    if retries == UNSET:
        retries = sdk.sdk_configuration.retry_config if sdk.sdk_configuration.retry_config is not UNSET else utils.DEFAULT_RETRY_CONFIG
    retry_config = None
    if isinstance(retries, utils.RetryConfig):
        # Only 429 is safe to replay for POST; other errors may follow billed execution.
        codes = ["429"] if method == "POST" else utils.RETRY_STATUS_CODES
        retry_config = (retries, codes)

    return {
        "hook_ctx": HookContext(
            config=sdk.sdk_configuration,
            base_url=base_url or "",
            operation_id=operation_id,
            oauth2_scopes=None,
            security_source=get_security_from_env(sdk.sdk_configuration.security, components.Security),
            tags=[tag],
            extensions=None,
        ),
        "request": request,
        "is_error_status_code": lambda c: utils.match_status_codes(["4XX", "5XX"], c),
        "retry_config": retry_config,
    }


def _decode_json(response: httpx.Response, raw_text: Optional[str] = None) -> Any:
    if response.status_code >= 400:
        raise build_http_status_error(response, raw_text)
    if response.status_code == 204 or (raw_text is None and not response.content):
        return None
    text = response.text if raw_text is None else raw_text
    if not text:
        return None
    try:
        return json.loads(text)
    except ValueError as exc:
        raise errors.ResponseValidationError(messages.RESPONSE_VALIDATION_FAILED, response, exc, text) from exc


def _decode_sse(raw: str, response: httpx.Response) -> Any:
    parsed = json.loads(raw)
    payload = parsed.get("data", parsed) if isinstance(parsed, dict) else parsed
    holder = unwrap_error_holder(payload)
    if holder is not None:
        raise build_inline_stream_error(holder, response, json.dumps(payload))
    return payload


def _origin_tuple(parsed: Any) -> Tuple[str, str, int]:
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower()
    port = parsed.port if parsed.port is not None else (443 if scheme == "https" else 80 if scheme == "http" else 0)
    return (scheme, host, port)


def _resolve_alias_redirect(base_url: str, response: httpx.Response, prefix_segment: str) -> str:
    location = response.headers.get("location")
    if not location:
        raise errors.ResponseValidationError(
            messages.TOOLS_REDIRECT_INVALID, response, ValueError(messages.TOOLS_REDIRECT_INVALID), ""
        )
    base_parsed = urlparse(base_url)
    target_url = urljoin(str(response.url), location)
    target_parsed = urlparse(target_url)
    allowed_prefix = f"{base_parsed.path.rstrip('/')}/{prefix_segment.strip('/')}/"
    normalized_path = posixpath.normpath(target_parsed.path)
    if (
        _origin_tuple(target_parsed) != _origin_tuple(base_parsed)
        or not normalized_path.startswith(allowed_prefix)
        or "\\" in location
    ):
        raise errors.ResponseValidationError(
            messages.TOOLS_REDIRECT_INVALID, response, ValueError(messages.TOOLS_REDIRECT_INVALID), location
        )
    return normalized_path[len(base_parsed.path.rstrip("/")):]


def _check_redirected_url(base_url: str, response: httpx.Response, prefix_segment: str) -> None:
    base_parsed = urlparse(base_url)
    final_parsed = urlparse(str(response.url))
    allowed_prefix = f"{base_parsed.path.rstrip('/')}/{prefix_segment.strip('/')}/"
    normalized_path = posixpath.normpath(final_parsed.path)
    if _origin_tuple(final_parsed) != _origin_tuple(base_parsed) or not normalized_path.startswith(allowed_prefix):
        raise errors.ResponseValidationError(
            messages.TOOLS_REDIRECT_INVALID, response, ValueError(messages.TOOLS_REDIRECT_INVALID), str(response.url)
        )


def send_json(sdk: BaseSDK, *, follow_alias_prefix: Optional[str] = None, **kwargs: Any) -> Any:
    base_url = (kwargs.get("options") or {}).get("server_url") or sdk._get_url(None, None)
    hops = 0
    while True:
        prepared = _prepare(sdk, sdk._build_request, **kwargs)
        response = sdk.do_request(**prepared)
        if follow_alias_prefix and response.status_code == 308:
            if hops >= 5:
                raise errors.ResponseValidationError(
                    messages.TOOLS_REDIRECT_INVALID, response, ValueError(messages.TOOLS_REDIRECT_INVALID), ""
                )
            kwargs["path"] = _resolve_alias_redirect(base_url, response, follow_alias_prefix)
            hops += 1
            continue
        if follow_alias_prefix and response.history:
            _check_redirected_url(base_url, response, follow_alias_prefix)
        return _decode_json(response)


async def send_json_async(sdk: BaseSDK, *, follow_alias_prefix: Optional[str] = None, **kwargs: Any) -> Any:
    base_url = (kwargs.get("options") or {}).get("server_url") or sdk._get_url(None, None)
    hops = 0
    while True:
        prepared = _prepare(sdk, sdk._build_request_async, **kwargs)
        response = await sdk.do_request_async(**prepared)
        if follow_alias_prefix and response.status_code == 308:
            if hops >= 5:
                raise errors.ResponseValidationError(
                    messages.TOOLS_REDIRECT_INVALID, response, ValueError(messages.TOOLS_REDIRECT_INVALID), ""
                )
            kwargs["path"] = _resolve_alias_redirect(base_url, response, follow_alias_prefix)
            hops += 1
            continue
        if follow_alias_prefix and response.history:
            _check_redirected_url(base_url, response, follow_alias_prefix)
        return _decode_json(response)


def send_bytes(sdk: BaseSDK, **kwargs: Any) -> bytes:
    kwargs.setdefault("accept", "application/octet-stream")
    prepared = _prepare(sdk, sdk._build_request, **kwargs)
    response = sdk.do_request(**prepared)
    if response.status_code >= 400:
        raise build_http_status_error(response)
    return response.content


async def send_bytes_async(sdk: BaseSDK, **kwargs: Any) -> bytes:
    kwargs.setdefault("accept", "application/octet-stream")
    prepared = _prepare(sdk, sdk._build_request_async, **kwargs)
    response = await sdk.do_request_async(**prepared)
    if response.status_code >= 400:
        raise build_http_status_error(response)
    return response.content


def send_sse(sdk: BaseSDK, **kwargs: Any) -> eventstreaming.EventStream[Dict[str, Any]]:
    kwargs.setdefault("accept", "text/event-stream")
    prepared = _prepare(sdk, sdk._build_request, **kwargs)
    response = sdk.do_request(**prepared, stream=True)
    if response.status_code >= 400:
        text = utils.stream_to_text(response)
        raise build_http_status_error(response, text)
    return eventstreaming.EventStream(
        response,
        lambda raw: _decode_sse(raw, response),
        sentinel="[DONE]",
        client_ref=sdk.parent_ref,
    )


async def send_sse_async(sdk: BaseSDK, **kwargs: Any) -> eventstreaming.EventStreamAsync[Dict[str, Any]]:
    kwargs.setdefault("accept", "text/event-stream")
    prepared = _prepare(sdk, sdk._build_request_async, **kwargs)
    response = await sdk.do_request_async(**prepared, stream=True)
    if response.status_code >= 400:
        text = await utils.stream_to_text_async(response)
        raise build_http_status_error(response, text)
    return eventstreaming.EventStreamAsync(
        response,
        lambda raw: _decode_sse(raw, response),
        sentinel="[DONE]",
        client_ref=sdk.parent_ref,
    )

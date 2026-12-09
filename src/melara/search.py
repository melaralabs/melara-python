import json
import math
from typing import Any, Dict, List, Mapping, Optional, Sequence, Union

from typing_extensions import Literal, NotRequired, TypeGuard, TypedDict, Unpack

from melara import components, errors, utils
from melara._hooks import HookContext
from melara.locales import en as messages
from melara.types import OptionalNullable, UNSET
from melara.utils import get_security_from_env
from melara.utils.error_mapping import build_http_status_error
from .basesdk import BaseSDK

SearchTimeRange = Literal["day", "week", "month", "year"]
SearchTopic = Literal["general", "news", "finance"]
SearchDepth = Literal["basic", "deep"]

_TIME_RANGES = frozenset({"day", "week", "month", "year"})
_TOPICS = frozenset({"general", "news", "finance"})
_DEPTHS = frozenset({"basic", "deep"})
_SEARCH_FIELDS = frozenset(
    {
        "max_results",
        "include_domains",
        "search_domain_filter",
        "exclude_domains",
        "country",
        "recency",
        "time_range",
        "topic",
        "search_depth",
        "include_content",
        "max_content_chars",
    }
)
_MAX_QUERIES = 5
_MAX_QUERY_CHARS = 2048
_MAX_DOMAINS = 20
_MIN_RESULTS = 1
_MAX_RESULTS = 20
_MIN_CONTENT_CHARS = 200
_MAX_CONTENT_CHARS = 16000


class SearchResult(TypedDict):
    title: str
    url: str
    snippet: str
    date: NotRequired[Optional[str]]
    last_updated: NotRequired[Optional[str]]
    content: NotRequired[Optional[str]]
    query_index: NotRequired[Optional[int]]


class SearchUsage(TypedDict):
    queries: int
    content_pages: int
    cost: float


class SearchResponse(TypedDict):
    object: Literal["search"]
    id: str
    results: List[SearchResult]
    usage: SearchUsage


class RequestOptions(TypedDict, total=False):
    retries: OptionalNullable[utils.RetryConfig]
    server_url: Optional[str]
    timeout_ms: Optional[int]
    http_headers: Optional[Mapping[str, str]]


class _SearchOptions(RequestOptions, total=False):
    max_results: Optional[int]
    include_domains: Optional[Sequence[str]]
    search_domain_filter: Optional[Sequence[str]]
    exclude_domains: Optional[Sequence[str]]
    country: Optional[str]
    recency: Optional[SearchTimeRange]
    time_range: Optional[SearchTimeRange]
    topic: Optional[SearchTopic]
    search_depth: Optional[SearchDepth]
    include_content: Optional[bool]
    max_content_chars: Optional[int]


def _validate_int(name: str, value: Any, low: int, high: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < low or value > high:
        raise ValueError(messages.SEARCH_INT_RANGE.format(name=name, low=low, high=high))
    return value


def _validate_domains(name: str, value: Any) -> List[str]:
    if isinstance(value, (str, bytes, bytearray)) or not isinstance(value, Sequence):
        raise ValueError(messages.SEARCH_DOMAINS_SEQUENCE.format(name=name))
    if len(value) > _MAX_DOMAINS:
        raise ValueError(messages.SEARCH_DOMAINS_LIMIT.format(name=name, limit=_MAX_DOMAINS))
    cleaned: List[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise ValueError(messages.SEARCH_DOMAIN_ENTRY_EMPTY.format(name=name))
        cleaned.append(item.strip())
    return cleaned


def _validate_query(query: Any) -> Union[str, List[str]]:
    if isinstance(query, str):
        trimmed = query.strip()
        if not trimmed or len(trimmed) > _MAX_QUERY_CHARS:
            raise ValueError(messages.SEARCH_QUERY_LENGTH)
        return trimmed
    if isinstance(query, (bytes, bytearray)) or not isinstance(query, Sequence):
        raise ValueError(messages.SEARCH_QUERY_TYPE)
    if not query or len(query) > _MAX_QUERIES:
        raise ValueError(messages.SEARCH_QUERY_COUNT)
    cleaned: List[str] = []
    for item in query:
        if not isinstance(item, str):
            raise ValueError(messages.SEARCH_QUERY_ITEM_TYPE)
        trimmed = item.strip()
        if not trimmed or len(trimmed) > _MAX_QUERY_CHARS:
            raise ValueError(messages.SEARCH_QUERY_ITEM_LENGTH)
        cleaned.append(trimmed)
    return cleaned


def _build_body(query: Union[str, Sequence[str]], fields: Mapping[str, Any]) -> Dict[str, Any]:
    unknown = sorted(set(fields) - _SEARCH_FIELDS)
    if unknown:
        raise TypeError(messages.SEARCH_UNEXPECTED_KWARGS.format(names=", ".join(unknown)))

    body: Dict[str, Any] = {"query": _validate_query(query)}

    if fields.get("include_domains") is not None and fields.get("search_domain_filter") is not None:
        raise ValueError(messages.SEARCH_DOMAINS_CONFLICT)

    if fields.get("recency") is not None and fields.get("time_range") is not None:
        raise ValueError(messages.SEARCH_TIME_RANGE_CONFLICT)

    if fields.get("max_results") is not None:
        body["max_results"] = _validate_int("max_results", fields["max_results"], _MIN_RESULTS, _MAX_RESULTS)

    for domain_field in ("include_domains", "search_domain_filter", "exclude_domains"):
        if fields.get(domain_field) is not None:
            body[domain_field] = _validate_domains(domain_field, fields[domain_field])

    if fields.get("country") is not None:
        country = fields["country"]
        if not isinstance(country, str) or len(country) != 2 or not country.isascii() or not country.isalpha():
            raise ValueError(messages.SEARCH_COUNTRY_INVALID)
        body["country"] = country.upper()

    for range_field in ("recency", "time_range"):
        if fields.get(range_field) is not None:
            val = fields[range_field]
            if not isinstance(val, str) or val not in _TIME_RANGES:
                raise ValueError(messages.SEARCH_TIME_RANGE_INVALID.format(name=range_field))
            body[range_field] = val

    if fields.get("topic") is not None:
        topic = fields["topic"]
        if not isinstance(topic, str) or topic not in _TOPICS:
            raise ValueError(messages.SEARCH_TOPIC_INVALID)
        body["topic"] = topic

    if fields.get("search_depth") is not None:
        depth = fields["search_depth"]
        if not isinstance(depth, str) or depth not in _DEPTHS:
            raise ValueError(messages.SEARCH_DEPTH_INVALID)
        body["search_depth"] = depth

    if fields.get("include_content") is not None:
        inc = fields["include_content"]
        if not isinstance(inc, bool):
            raise ValueError(messages.SEARCH_INCLUDE_CONTENT_INVALID)
        body["include_content"] = inc

    if fields.get("max_content_chars") is not None:
        body["max_content_chars"] = _validate_int(
            "max_content_chars", fields["max_content_chars"], _MIN_CONTENT_CHARS, _MAX_CONTENT_CHARS
        )

    return body


def _is_strict_int(value: Any) -> TypeGuard[int]:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_finite_number(value: Any) -> TypeGuard[Union[int, float]]:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _optional_str(item: Mapping[str, Any], name: str) -> Optional[str]:
    val = item[name]
    if val is not None and not isinstance(val, str):
        raise ValueError(messages.SEARCH_RESULT_FIELD_STRING.format(name=name))
    return val


def _validate_result_item(item: Any) -> SearchResult:
    if not isinstance(item, dict):
        raise ValueError(messages.SEARCH_RESULT_ITEM_OBJECT)
    for req in ("title", "url", "snippet"):
        if not isinstance(item.get(req), str):
            raise ValueError(messages.SEARCH_RESULT_MISSING_FIELD.format(name=req))
    out: SearchResult = {
        "title": item["title"],
        "url": item["url"],
        "snippet": item["snippet"],
    }
    if "date" in item:
        out["date"] = _optional_str(item, "date")
    if "last_updated" in item:
        out["last_updated"] = _optional_str(item, "last_updated")
    if "content" in item:
        out["content"] = _optional_str(item, "content")
    if "query_index" in item:
        qidx = item["query_index"]
        if qidx is not None and not _is_strict_int(qidx):
            raise ValueError(messages.SEARCH_RESULT_QUERY_INDEX)
        out["query_index"] = qidx
    return out


def _parse_response(response: Any) -> SearchResponse:
    if response.status_code < 200 or response.status_code >= 300:
        raise build_http_status_error(response)
    try:
        payload = response.json()
    except ValueError as exc:
        raise errors.ResponseValidationError(
            messages.RESPONSE_VALIDATION_FAILED, response, exc, response.text
        ) from exc
    try:
        if not isinstance(payload, dict) or payload.get("object") != "search":
            raise ValueError(messages.SEARCH_RESPONSE_OBJECT)
        search_id = payload.get("id")
        if not isinstance(search_id, str) or not search_id:
            raise ValueError(messages.SEARCH_RESPONSE_ID)
        raw_results = payload.get("results")
        if not isinstance(raw_results, list):
            raise ValueError(messages.SEARCH_RESULTS_LIST)
        results = [_validate_result_item(item) for item in raw_results]
        raw_usage = payload.get("usage")
        if not isinstance(raw_usage, dict):
            raise ValueError(messages.SEARCH_USAGE_OBJECT)
        queries = raw_usage.get("queries")
        content_pages = raw_usage.get("content_pages")
        cost = raw_usage.get("cost")
        if not _is_strict_int(queries) or not _is_strict_int(content_pages) or not _is_finite_number(cost):
            raise ValueError(messages.SEARCH_USAGE_FIELDS)
        return {
            "object": "search",
            "id": search_id,
            "results": results,
            "usage": {
                "queries": queries,
                "content_pages": content_pages,
                "cost": float(cost),
            },
        }
    except ValueError as exc:
        raise errors.ResponseValidationError(
            messages.RESPONSE_VALIDATION_FAILED, response, exc, response.text
        ) from exc


class Search(BaseSDK):
    r"""Web search endpoint (`POST /v1/search`)."""

    def create(
        self,
        *,
        query: Union[str, Sequence[str]],
        **arguments: Unpack[_SearchOptions],
    ) -> SearchResponse:
        options = {k: v for k, v in arguments.items() if k in RequestOptions.__annotations__}
        fields = {k: v for k, v in arguments.items() if k not in options}
        body = _build_body(query, fields)
        prepared = self._prepare(self._build_request, body, options)
        response = self.do_request(**prepared)
        return _parse_response(response)

    async def create_async(
        self,
        *,
        query: Union[str, Sequence[str]],
        **arguments: Unpack[_SearchOptions],
    ) -> SearchResponse:
        options = {k: v for k, v in arguments.items() if k in RequestOptions.__annotations__}
        fields = {k: v for k, v in arguments.items() if k not in options}
        body = _build_body(query, fields)
        prepared = self._prepare(self._build_request_async, body, options)
        response = await self.do_request_async(**prepared)
        return _parse_response(response)

    def _prepare(
        self,
        build: Any,
        body: Dict[str, Any],
        options: Mapping[str, Any],
    ) -> Dict[str, Any]:
        if "server_url" in options and options["server_url"] is not None:
            raw_url = options["server_url"]
            if not isinstance(raw_url, str) or not raw_url.strip():
                raise ValueError(messages.SEARCH_SERVER_URL_INVALID)
            base_url = raw_url.strip().rstrip("/")
        else:
            base_url = (self._get_url(None, None) or "").rstrip("/")

        timeout_ms = options.get("timeout_ms")
        if timeout_ms is None:
            timeout_ms = self.sdk_configuration.timeout_ms

        merged_headers: Dict[str, str] = {}
        caller_headers = options.get("http_headers") or {}
        lower_caller = {k.lower() for k in caller_headers}
        if self.sdk_configuration.globals.app_name and not ({"x-melara-app-name", "x-title"} & lower_caller):
            merged_headers["X-Melara-App-Name"] = self.sdk_configuration.globals.app_name
        if self.sdk_configuration.globals.app_url and not ({"x-melara-app-url", "http-referer"} & lower_caller):
            merged_headers["X-Melara-App-Url"] = self.sdk_configuration.globals.app_url
        merged_headers.update(caller_headers)

        serialized = utils.SerializedRequestBody(
            "application/json", content=json.dumps(body, allow_nan=False)
        )

        request = build(
            method="POST",
            path="/search",
            base_url=base_url,
            url_variables=None,
            request=None,
            request_body_required=True,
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
            retry_config = (retries, utils.RETRY_STATUS_CODES)

        return {
            "hook_ctx": HookContext(
                config=self.sdk_configuration,
                base_url=base_url,
                operation_id="createSearch",
                oauth2_scopes=None,
                security_source=get_security_from_env(
                    self.sdk_configuration.security, components.Security
                ),
                tags=["Search"],
                extensions=None,
            ),
            "request": request,
            "is_error_status_code": lambda c: utils.match_status_codes(["4XX", "5XX"], c),
            "retry_config": retry_config,
        }

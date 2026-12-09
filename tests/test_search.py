import asyncio
import json

import httpx
import pytest

from melara import Melara, errors
from melara.utils import BackoffStrategy, RetryConfig
from test_default_timeout_and_retries import async_client_answering, client_answering

SEARCH_URL = "https://gateway.invalid/v1/search"
SHORT_RETRY = RetryConfig("backoff", BackoffStrategy(1, 2, 1.0, 10), False)

SAMPLE_RESPONSE = {
    "object": "search",
    "id": "srch_123",
    "results": [
        {
            "title": "Example Result",
            "url": "https://example.com/article",
            "snippet": "Concise summary",
            "date": "2026-12-01",
            "last_updated": "2026-12-02",
            "content": "Full page text",
            "query_index": 0,
        }
    ],
    "usage": {"queries": 1, "content_pages": 1, "cost": 0.012},
}


def recording(seen: list, status: int = 200, answer: dict | None = None):
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content) if request.content else None
        seen.append((request.method, str(request.url), body, dict(request.headers)))
        return httpx.Response(status, json=SAMPLE_RESPONSE if answer is None else answer)

    return handler


def test_search_create_sync_and_async_wire_contract() -> None:
    seen: list = []
    client = client_answering(recording(seen))
    result = client.search.create(
        query="  melara web search  ",
        max_results=5,
        include_domains=[" example.com "],
        exclude_domains=["spam.example"],
        country="us",
        recency="week",
        topic="news",
        search_depth="deep",
        include_content=True,
        max_content_chars=2000,
    )
    assert result == SAMPLE_RESPONSE
    assert seen[0][:3] == (
        "POST",
        SEARCH_URL,
        {
            "query": "melara web search",
            "max_results": 5,
            "include_domains": ["example.com"],
            "exclude_domains": ["spam.example"],
            "country": "US",
            "recency": "week",
            "topic": "news",
            "search_depth": "deep",
            "include_content": True,
            "max_content_chars": 2000,
        },
    )

    async_seen: list = []
    async_client = async_client_answering(recording(async_seen))
    async_result = asyncio.run(
        async_client.search.create_async(
            query=["first query", "second query"],
            search_domain_filter=["docs.example.com"],
            time_range="month",
        )
    )
    assert async_result == SAMPLE_RESPONSE
    assert async_seen[0][:3] == (
        "POST",
        SEARCH_URL,
        {
            "query": ["first query", "second query"],
            "search_domain_filter": ["docs.example.com"],
            "time_range": "month",
        },
    )


def test_search_accepts_empty_zero_nullable_and_omitted_response_fields() -> None:
    empty_resp = {
        "object": "search",
        "id": "srch_empty",
        "results": [],
        "usage": {"queries": 1, "content_pages": 0, "cost": 0},
    }
    got = client_answering(recording([], 200, empty_resp)).search.create(query="zero")
    assert got == {
        "object": "search",
        "id": "srch_empty",
        "results": [],
        "usage": {"queries": 1, "content_pages": 0, "cost": 0.0},
    }

    nullable_resp = {
        "object": "search",
        "id": "srch_nulls",
        "results": [
            {"title": "Minimal", "url": "https://example.com", "snippet": "S"},
            {
                "title": "Explicit Nulls",
                "url": "https://example.com/2",
                "snippet": "S2",
                "date": None,
                "last_updated": None,
                "content": None,
                "query_index": 0,
            },
        ],
        "usage": {"queries": 2, "content_pages": 0, "cost": 0.02},
    }
    got2 = client_answering(recording([], 200, nullable_resp)).search.create(query=["a", "b"])
    assert got2["results"][0] == {"title": "Minimal", "url": "https://example.com", "snippet": "S"}
    assert got2["results"][1]["query_index"] == 0
    assert got2["results"][1]["date"] is None


def test_search_boundaries_cyrillic_idn_and_empty_domain_lists() -> None:
    seen: list = []
    client = client_answering(recording(seen))
    cyrillic = "\u043f" * 2048
    client.search.create(
        query=cyrillic,
        max_results=1,
        max_content_chars=200,
        include_domains=["\u043f\u0440\u0438\u043c\u0435\u0440.\u0440\u0444"],
        exclude_domains=[],
        country="ru",
    )
    client.search.create(
        query=["q1", "q2", "q3", "q4", "q5"],
        max_results=20,
        max_content_chars=16000,
        include_domains=[f"d{i}.example.com" for i in range(20)],
    )
    assert seen[0][2]["query"] == cyrillic
    assert seen[0][2]["include_domains"] == ["\u043f\u0440\u0438\u043c\u0435\u0440.\u0440\u0444"]
    assert seen[0][2]["exclude_domains"] == []
    assert seen[0][2]["country"] == "RU"
    assert len(seen[1][2]["query"]) == 5
    assert len(seen[1][2]["include_domains"]) == 20


def test_search_sends_attribution_headers_and_preserves_legacy_per_call_overrides() -> None:
    seen: list = []
    transport = httpx.MockTransport(recording(seen))
    client = Melara(
        api_key="test-key",
        server_url="https://gateway.invalid/v1/",
        app_name="GlobalApp",
        app_url="https://global.example",
        client=httpx.Client(transport=transport, follow_redirects=True),
    )
    client.search.create(query="hello")
    client.search.create(
        query="override",
        server_url="https://alt.invalid/proxy/v1/",
        http_headers={"X-Title": "PerCallApp", "HTTP-Referer": "https://percall.example"},
    )
    assert seen[0][1] == SEARCH_URL
    h0 = {k.lower(): v for k, v in seen[0][3].items()}
    assert h0["authorization"] == "Bearer test-key"
    assert h0["x-melara-app-name"] == "GlobalApp"
    assert h0["x-melara-app-url"] == "https://global.example"

    assert seen[1][1] == "https://alt.invalid/proxy/v1/search"
    h1 = {k.lower(): v for k, v in seen[1][3].items()}
    assert h1["x-melara-app-name"] == "PerCallApp"
    assert h1["x-melara-app-url"] == "https://percall.example"
    assert "x-title" not in h1
    assert "http-referer" not in h1


def test_search_honors_per_call_timeout_ms() -> None:
    timeouts: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        timeouts.append(dict(request.extensions["timeout"]))
        return httpx.Response(200, json=SAMPLE_RESPONSE)

    client_answering(handler).search.create(query="hello", timeout_ms=1500)
    assert timeouts[0]["read"] == 1.5 and timeouts[0]["connect"] == 1.5


@pytest.mark.parametrize(
    "status,code,expected_exc",
    [
        (302, "redirect", errors.MelaraDefaultError),
        (402, "no_credits", errors.PaymentRequiredResponseError),
        (403, "domain_not_allowed", errors.ForbiddenResponseError),
        (400, "invalid_request", errors.BadRequestResponseError),
    ],
)
def test_search_refusal_and_non_2xx_raises_sdk_error_without_retry(
    status: int, code: str, expected_exc: type[errors.MelaraError]
) -> None:
    seen: list = []
    client = client_answering(recording(seen, status, {"error": {"code": code}}))
    with pytest.raises(expected_exc) as raised:
        client.search.create(query="hello", retries=SHORT_RETRY)
    assert raised.value.status_code == status
    assert code in raised.value.body
    assert len(seen) == 1

    async_seen: list = []
    async_client = async_client_answering(recording(async_seen, status, {"error": {"code": code}}))
    with pytest.raises(expected_exc) as async_raised:
        asyncio.run(async_client.search.create_async(query="hello", retries=SHORT_RETRY))
    assert async_raised.value.status_code == status
    assert len(async_seen) == 1


@pytest.mark.parametrize("status", [429, 503])
def test_search_retries_transient_statuses_sync_and_async(status: int) -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(status, json={"error": {"code": "busy"}})
        return httpx.Response(200, json=SAMPLE_RESPONSE)

    assert client_answering(handler).search.create(query="hello", retries=SHORT_RETRY) == SAMPLE_RESPONSE
    assert calls == 2

    async_calls = 0

    def async_handler(request: httpx.Request) -> httpx.Response:
        nonlocal async_calls
        async_calls += 1
        if async_calls == 1:
            return httpx.Response(status, json={"error": {"code": "busy"}})
        return httpx.Response(200, json=SAMPLE_RESPONSE)

    got = asyncio.run(async_client_answering(async_handler).search.create_async(query="hello", retries=SHORT_RETRY))
    assert got == SAMPLE_RESPONSE
    assert async_calls == 2


@pytest.mark.parametrize(
    "payload",
    [
        None,
        {"object": "other", "id": "srch_1", "results": [], "usage": {"queries": 1, "content_pages": 0, "cost": 0.0}},
        {"object": "search", "id": "", "results": [], "usage": {"queries": 1, "content_pages": 0, "cost": 0.0}},
        {"object": "search", "id": "srch_1", "results": []},
        {"object": "search", "id": "srch_1", "results": [], "usage": None},
        {"object": "search", "id": "srch_1", "results": [], "usage": []},
        {"object": "search", "id": "srch_1", "results": [], "usage": {}},
        {"object": "search", "id": "srch_1", "results": [], "usage": {"queries": True, "content_pages": 0, "cost": 0.0}},
        {"object": "search", "id": "srch_1", "results": [None], "usage": {"queries": 1, "content_pages": 0, "cost": 0.0}},
        {"object": "search", "id": "srch_1", "results": [{}], "usage": {"queries": 1, "content_pages": 0, "cost": 0.0}},
        {
            "object": "search",
            "id": "srch_1",
            "results": [{"title": "T", "url": "https://e.co", "snippet": "S", "query_index": True}],
            "usage": {"queries": 1, "content_pages": 0, "cost": 0.0},
        },
    ],
)
def test_search_rejects_malformed_response_payload_with_validation_error(payload: object) -> None:
    if payload is None:
        handler = lambda _: httpx.Response(200, text="not-json", headers={"content-type": "application/json"})
    else:
        handler = recording([], 200, payload)  # type: ignore[arg-type]
    with pytest.raises(errors.ResponseValidationError) as raised:
        client_answering(handler).search.create(query="hello")
    assert raised.value.message == "Response validation failed"
    assert raised.value.status_code == 200


def test_search_rejects_unknown_keyword_arguments_before_sending() -> None:
    seen: list = []
    client = client_answering(recording(seen))
    with pytest.raises(TypeError, match="include_domain"):
        client.search.create(query="hello", include_domain=["trusted.com"])  # type: ignore[call-arg]
    with pytest.raises(TypeError, match="search_tool_name"):
        asyncio.run(async_client_answering(recording(seen)).search.create_async(query="hello", search_tool_name="raw"))  # type: ignore[call-arg]
    assert seen == []


@pytest.mark.parametrize(
    "kwargs",
    [
        {"query": ""},
        {"query": "   "},
        {"query": "a" * 2049},
        {"query": []},
        {"query": ["ok", "  "]},
        {"query": ["q1", "q2", "q3", "q4", "q5", "q6"]},
        {"query": "ok", "include_domains": ["a.com"], "search_domain_filter": ["b.com"]},
        {"query": "ok", "include_domains": [], "search_domain_filter": ["b.com"]},
        {"query": "ok", "recency": "day", "time_range": "week"},
        {"query": "ok", "max_results": 0},
        {"query": "ok", "max_results": 21},
        {"query": "ok", "max_results": True},
        {"query": "ok", "max_content_chars": 199},
        {"query": "ok", "max_content_chars": 16001},
        {"query": "ok", "max_content_chars": False},
        {"query": "ok", "country": "USA"},
        {"query": "ok", "country": "12"},
        {"query": "ok", "topic": "invalid"},
        {"query": "ok", "search_depth": "ultra"},
        {"query": "ok", "include_content": "yes"},
        {"query": "ok", "include_domains": [f"d{i}.example.com" for i in range(21)]},
        {"query": "ok", "server_url": ""},
        {"query": "ok", "server_url": "   "},
    ],
)
def test_search_rejects_invalid_inputs_before_sending(kwargs: dict) -> None:
    seen: list = []
    client = client_answering(recording(seen))
    with pytest.raises(ValueError):
        client.search.create(**kwargs)
    with pytest.raises(ValueError):
        asyncio.run(async_client_answering(recording(seen)).search.create_async(**kwargs))
    assert seen == []

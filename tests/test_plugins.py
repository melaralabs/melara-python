import asyncio
import json

import httpx
import pytest

from melara import components, errors
from test_default_timeout_and_retries import async_client_answering, client_answering

PLUGINS = [
    {"id": "web", "max_results": 3},
    {"id": "file-parser"},
    {"id": "response-healing", "enabled": False},
    {"id": "pareto-router"},
    {"id": "web-fetch", "allowed_domains": ["example.com"]},
]
REQUESTS = [
    (components.ChatRequest, {"messages": [{"role": "user", "content": "hi"}]}),
    (components.ResponsesRequest, {"input": "hi"}),
]


def recording(seen: list):
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(json.loads(request.content))
        return httpx.Response(400, json={"error": {"code": "bad_request"}})

    return handler


@pytest.mark.parametrize(("model", "required"), REQUESTS)
def test_a_request_keeps_the_plugins_it_is_given(model, required) -> None:
    request = model(**required, plugins=PLUGINS)
    assert request.model_dump(by_alias=True, exclude_none=True)["plugins"] == PLUGINS


@pytest.mark.parametrize(("model", "required"), REQUESTS)
def test_a_request_keeps_typed_plugins(model, required) -> None:
    typed = [components.WebSearchPlugin(id="web", max_results=2), components.FileParserPlugin(id="file-parser")]
    request = model(**required, plugins=typed)
    assert request.model_dump(by_alias=True, exclude_none=True)["plugins"] == [
        {"id": "web", "max_results": 2},
        {"id": "file-parser"},
    ]


@pytest.mark.parametrize(("model", "required"), REQUESTS)
def test_a_request_without_plugins_sends_none(model, required) -> None:
    assert "plugins" not in model(**required).model_dump(by_alias=True, exclude_none=True)


@pytest.mark.parametrize(("model", "required"), REQUESTS)
def test_a_plugin_without_an_id_is_refused(model, required) -> None:
    with pytest.raises(ValueError):
        model(**required, plugins=[{"enabled": True}])


def test_the_plugin_types_are_public() -> None:
    for name in ("ChatRequestPlugin", "ChatRequestPluginTypedDict", "ResponsesRequestPlugin", "ResponsesRequestPluginTypedDict"):
        assert hasattr(components, name)


def send_chat(client, **extra):
    return client.chat.send(model="maker/model", messages=[{"role": "user", "content": "hi"}], **extra)


def send_responses(client, **extra):
    return client.responses.send(model="maker/model", input="hi", **extra)


@pytest.mark.parametrize("send", [send_chat, send_responses])
def test_send_puts_the_plugins_in_the_body(send) -> None:
    seen: list = []
    with pytest.raises(errors.BadRequestResponseError):
        send(client_answering(recording(seen)), plugins=PLUGINS)
    with pytest.raises(errors.BadRequestResponseError):
        send(client_answering(recording(seen)))
    assert seen[0]["plugins"] == PLUGINS
    assert "plugins" not in seen[1]


@pytest.mark.parametrize("name", ["chat", "responses"])
def test_send_async_puts_the_plugins_in_the_body(name: str) -> None:
    seen: list = []
    client = async_client_answering(recording(seen))
    if name == "chat":
        call = client.chat.send_async(model="maker/model", messages=[{"role": "user", "content": "hi"}], plugins=PLUGINS)
    else:
        call = client.responses.send_async(model="maker/model", input="hi", plugins=PLUGINS)
    with pytest.raises(errors.BadRequestResponseError):
        asyncio.run(call)
    assert seen[0]["plugins"] == PLUGINS

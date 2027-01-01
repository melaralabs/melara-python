import asyncio
import json

import httpx
import pytest

from melara import errors
from melara.utils import BackoffStrategy, RetryConfig
from test_default_timeout_and_retries import async_client_answering, client_answering

BASE = "https://gateway.invalid/account/workspaces/w1/guardrails"
NAMED = {"workspace_id": "w1", "guardrail_id": "g1"}

MANAGEMENT = [
    ("list", {"workspace_id": "w1"}, "GET", BASE, None),
    ("create", {"workspace_id": "w1", "name": "strict-pii", "require_zdr": True},
     "POST", BASE, {"name": "strict-pii", "require_zdr": True}),
    ("create", {"workspace_id": "w1", "name": "verified-zdr", "require_verified_zdr": True, "allow_safety_retention": False},
     "POST", BASE, {"name": "verified-zdr", "require_verified_zdr": True, "allow_safety_retention": False}),
    ("catalog", {"workspace_id": "w1"}, "GET", f"{BASE}/catalog", None),
    ("get", NAMED, "GET", f"{BASE}/g1", None),
    ("update", {**NAMED, "allowed_models": None, "expected_revision": 3},
     "PATCH", f"{BASE}/g1", {"allowed_models": None, "expected_revision": 3}),
    ("delete", NAMED, "DELETE", f"{BASE}/g1", None),
    ("set_assignments", {**NAMED, "key_ids": ["k"]}, "PATCH", f"{BASE}/g1/assignments", {"key_ids": ["k"]}),
    ("add_pattern", {**NAMED, "name": "n", "pattern": "p", "action": "block"},
     "POST", f"{BASE}/g1/patterns", {"name": "n", "pattern": "p", "action": "block"}),
    ("remove_pattern", {**NAMED, "pattern_id": "p1"}, "DELETE", f"{BASE}/g1/patterns/p1", None),
    ("test", {**NAMED, "text": "hi"}, "POST", f"{BASE}/g1/test", {"text": "hi"}),
]


def recording(seen: list, status: int = 200, answer: dict | None = None):
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content) if request.content else None
        seen.append((request.method, str(request.url), body))
        return httpx.Response(status, json={"ok": True} if answer is None else answer)

    return handler


@pytest.mark.parametrize(("name", "arguments", "method", "url", "body"), MANAGEMENT)
def test_management_call(name, arguments, method, url, body) -> None:
    seen: list = []
    client = client_answering(recording(seen))
    assert getattr(client.guardrails, name)(**arguments) == {"ok": True}
    assert seen == [(method, url, body)]


@pytest.mark.parametrize(("name", "arguments", "method", "url", "body"), MANAGEMENT)
def test_management_call_async(name, arguments, method, url, body) -> None:
    seen: list = []
    client = async_client_answering(recording(seen))
    assert asyncio.run(getattr(client.guardrails, f"{name}_async")(**arguments)) == {"ok": True}
    assert seen == [(method, url, body)]


def test_tool_guard_settings_are_sent() -> None:
    seen: list = []
    client = client_answering(recording(seen))
    client.guardrails.update(
        workspace_id="w1",
        guardrail_id="g1",
        delete_guard={"action": "block", "remote_folders": ["~/ci"], "shell_tools": ["run_script"]},
        comment_guard={
            "action": "refuse",
            "max_lines": 2,
            "max_line_chars": 100,
            "min_complexity": 3,
            "write_tools": ["save_source"],
            "edit_tools": ["change_lines"],
            "patch_tools": ["apply_diff"],
        },
        shell_tools=["run_script"],
    )
    client.guardrails.create(
        workspace_id="w1", name="off", delete_guard=None, comment_guard=None, shell_tools=[]
    )
    assert [body for _, _, body in seen] == [
        {
            "delete_guard": {"action": "block", "remote_folders": ["~/ci"], "shell_tools": ["run_script"]},
            "comment_guard": {
                "action": "refuse",
                "max_lines": 2,
                "max_line_chars": 100,
                "min_complexity": 3,
                "write_tools": ["save_source"],
                "edit_tools": ["change_lines"],
                "patch_tools": ["apply_diff"],
            },
            "shell_tools": ["run_script"],
        },
        {"name": "off", "delete_guard": None, "comment_guard": None, "shell_tools": []},
    ]


def test_a_refusal_raises_the_sdk_error() -> None:
    client = client_answering(recording([], 403, {"error": {"code": "management_key_not_allowed"}}))
    with pytest.raises(errors.ForbiddenResponseError) as raised:
        client.guardrails.get(**NAMED)
    assert raised.value.status_code == 403
    assert "management_key_not_allowed" in raised.value.body


@pytest.mark.parametrize("identifier", ["", ".", "..", "../x", "g1/patterns/p1", "a%2Fb", "a?b", "a b"])
def test_a_bad_id_is_refused_before_sending(identifier: str) -> None:
    seen: list = []
    client = client_answering(recording(seen))
    with pytest.raises(ValueError):
        client.guardrails.get(workspace_id=identifier, guardrail_id="g1")
    with pytest.raises(ValueError):
        client.guardrails.delete(workspace_id="w1", guardrail_id=identifier)
    assert seen == []


@pytest.mark.parametrize("value", [float("nan"), float("inf")])
def test_a_number_json_cannot_carry_is_refused(value: float) -> None:
    seen: list = []
    with pytest.raises(ValueError):
        client_answering(recording(seen)).guardrails.update(**NAMED, budget=value)
    assert seen == []


SHORT = RetryConfig("backoff", BackoffStrategy(1, 2, 1.0, 40), True)


@pytest.mark.parametrize(("name", "arguments"), [
    ("create", {"workspace_id": "w1", "name": "n"}),
    ("add_pattern", {**NAMED, "name": "n", "pattern": "p", "action": "block"}),
])
def test_a_write_is_not_replayed_after_a_502(name: str, arguments: dict) -> None:
    seen: list = []
    client = client_answering(recording(seen, 502, {}))
    with pytest.raises(errors.MelaraDefaultError):
        getattr(client.guardrails, name)(**arguments, retries=SHORT)
    assert len(seen) == 1


def test_a_read_is_still_retried_after_a_502() -> None:
    seen: list = []
    client = client_answering(recording(seen, 502, {}))
    with pytest.raises(errors.MelaraDefaultError):
        client.guardrails.get(**NAMED, retries=SHORT)
    assert len(seen) >= 2


PER_REQUEST = {
    "chat": lambda c, g: c.chat.send(model="m", messages=[{"role": "user", "content": "hi"}], guardrails=g),
    "responses": lambda c, g: c.responses.send(model="m", input="hi", guardrails=g),
    "embeddings": lambda c, g: c.embeddings.generate(model="m", input="hi", guardrails=g),
    "images": lambda c, g: c.images.generate(model="m", prompt="a", guardrails=g),
    "speech": lambda c, g: c.tts.create_speech(model="m", input="a", voice="v", guardrails=g),
}


@pytest.mark.parametrize("operation", sorted(PER_REQUEST))
def test_names_are_sent_with_one_request(operation: str) -> None:
    seen: list = []
    client = client_answering(recording(seen, 400, {"error": {"message": "no", "code": 400}}))
    with pytest.raises(Exception):
        PER_REQUEST[operation](client, ["strict-pii"])
    assert seen[0][2]["guardrails"] == ["strict-pii"]


@pytest.mark.parametrize("operation", sorted(PER_REQUEST))
def test_nothing_is_sent_without_names(operation: str) -> None:
    seen: list = []
    client = client_answering(recording(seen, 400, {"error": {"message": "no", "code": 400}}))
    with pytest.raises(Exception):
        PER_REQUEST[operation](client, None)
    assert "guardrails" not in seen[0][2]


def uploaded(asynchronous: bool, **arguments) -> bytes:
    seen: list[bytes] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.read())
        return httpx.Response(400, json={"error": {"message": "no", "code": 400}})

    upload = {"model": "m", "file": {"file_name": "a.wav", "content": b"audio"}, **arguments}
    with pytest.raises(errors.MelaraError):
        if asynchronous:
            asyncio.run(async_client_answering(handler).stt.create_transcription_multipart_async(**upload))
        else:
            client_answering(handler).stt.create_transcription_multipart(**upload)
    return seen[0]


def parts(body: bytes, name: str) -> list[bytes]:
    marker = f'name="{name}"\r\n\r\n'.encode()
    return [piece.split(b"\r\n", 1)[0] for piece in body.split(marker)[1:]]


@pytest.mark.parametrize("asynchronous", [False, True])
def test_names_are_sent_with_one_transcription(asynchronous: bool) -> None:
    body = uploaded(asynchronous, guardrails=["strict-pii", "no-keys"])
    assert parts(body, "guardrails[]") == [b"strict-pii", b"no-keys"]
    assert parts(body, "guardrails") == []


@pytest.mark.parametrize("asynchronous", [False, True])
def test_a_transcription_without_names_sends_none(asynchronous: bool) -> None:
    assert b"guardrails" not in uploaded(asynchronous)


def test_a_transcription_sends_one_part_per_list_item() -> None:
    body = uploaded(False, keyterms=["Melara", "gateway"], timestamp_granularities=["word", "segment"])
    assert parts(body, "keyterms[]") == [b"Melara", b"gateway"]
    assert parts(body, "timestamp_granularities[]") == [b"word", b"segment"]


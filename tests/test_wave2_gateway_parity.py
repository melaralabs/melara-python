import base64
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Tuple
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from pydantic import ValidationError

from melara import Melara, components, errors
from melara.types import UNSET


def _make_server():
    recorded: List[Dict[str, Any]] = []
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def _record_and_route(self):
            length = int(self.headers.get("Content-Length") or "0")
            raw_body = self.rfile.read(length) if length else b""
            parsed = urlparse(self.path)
            with lock:
                recorded.append(
                    {
                        "method": self.command,
                        "path": parsed.path,
                        "query": parse_qs(parsed.query, keep_blank_values=True),
                        "raw_query": parsed.query,
                        "content_type": self.headers.get("Content-Type", ""),
                        "auth": self.headers.get("Authorization", ""),
                        "app_name": self.headers.get("X-Melara-App-Name", ""),
                        "body": raw_body,
                    }
                )

            def send_json(status: int, obj: Any):
                data = json.dumps(obj).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            p = parsed.path
            if p == "/v1/videos" and self.command == "POST":
                return send_json(200, {"id": "video_123", "status": "queued"})
            if p == "/v1/videos" and self.command == "GET":
                return send_json(200, {"data": [{"id": "video_123"}]})
            if p == "/v1/videos/video_123" and self.command == "GET":
                return send_json(200, {"id": "video_123", "status": "completed"})
            if p == "/v1/videos/video_123/content" and self.command == "GET":
                blob = b"\x00\x01MP4DATA"
                self.send_response(200)
                self.send_header("Content-Type", "video/mp4")
                self.send_header("Content-Length", str(len(blob)))
                self.end_headers()
                self.wfile.write(blob)
                return
            if p == "/v1/videos/video_409/content":
                return send_json(409, {"error": {"code": "video_not_ready", "message": "not ready"}})
            if p == "/v1/videos/video_410/content":
                return send_json(410, {"error": {"code": "video_expired", "message": "expired"}})
            if p == "/v1/videos/models":
                if parsed.query:
                    return send_json(400, {"error": {"code": "invalid_request", "message": "no query"}})
                return send_json(200, {"data": [{"id": "vid-1"}]})
            if p == "/v1/images/edits" and self.command == "POST":
                ctype = self.headers.get("Content-Type", "")
                if "application/json" in ctype:
                    req = json.loads(raw_body)
                    if "mask" in req or "mask[]" in req:
                        return send_json(400, {"error": {"code": "invalid_request", "message": "mask forbidden"}})
                    if req.get("stream"):
                        return send_json(400, {"error": {"code": "invalid_request", "message": "inline stream forbidden"}})
                elif self.headers.get("Accept") == "text/event-stream":
                    chunks = b'data: {"type":"image_edit.completed"}\n\ndata: [DONE]\n\n'
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.send_header("Content-Length", str(len(chunks)))
                    self.end_headers()
                    self.wfile.write(chunks)
                    return
                return send_json(
                    200,
                    {
                        "created": 1700000000,
                        "expires_at": 1700086400,
                        "data": [{"url": "https://cdn.example/img.png", "media_type": "image/png", "b64_json": None}],
                    },
                )
            if p == "/v1/images/models":
                return send_json(200, {"data": [{"id": "img-1"}]})
            if p == "/v1/audio/speech/models":
                return send_json(200, {"data": [{"id": "tts-1"}]})
            if p == "/v1/audio/speech" and self.command == "POST":
                req = json.loads(raw_body)
                if req.get("output_delivery") == "url":
                    return send_json(
                        200,
                        {"url": "https://cdn.example/audio.mp3", "expires_at": 1700086400, "media_type": "audio/mpeg"},
                    )
                audio = b"ID3AUDIO"
                self.send_response(200)
                self.send_header("Content-Type", "audio/mpeg")
                self.send_header("Content-Length", str(len(audio)))
                self.end_headers()
                self.wfile.write(audio)
                return
            if p == "/v1/batches" and self.command in ("POST", "GET"):
                return send_json(200, {"id": "batch-123", "object": "batch"})
            if p == "/v1/batches/batch-123" and self.command == "GET":
                return send_json(200, {"id": "batch-123", "status": "completed"})
            if p == "/v1/batches/batch-123/results":
                return send_json(200, {"object": "list", "data": [{"ok": True}], "has_more": False, "next_cursor": None})
            if p == "/v1/batches/batch-409/results":
                return send_json(409, {"error": {"code": "batch_results_not_ready", "message": "pending"}})
            if p == "/v1/batches/batch-410/results":
                return send_json(410, {"error": {"code": "batch_results_expired", "message": "expired"}})
            if p == "/v1/batches/batch-413/results":
                return send_json(413, {"error": {"code": "batch_result_too_large", "message": "too big"}})
            if p == "/v1/batches/batch-123/cancel" and self.command == "POST":
                return send_json(200, {"id": "batch-123", "status": "cancelling"})
            if p == "/v1/batches/batch-123" and self.command == "DELETE":
                return send_json(200, {"id": "batch-123", "object": "batch", "deleted": True})
            if p == "/v1/rerank" and self.command == "POST":
                return send_json(200, {"results": [{"index": 0, "relevance_score": 0.9}]})
            if p == "/v1/decisions" and self.command == "POST":
                return send_json(200, {"model": "dec-1", "answers": [{"type": "predicate", "value": True}]})
            if p == "/v1/systemone" and self.command == "POST":
                return send_json(200, {"model": "sys-1", "answers": {"safe": {"type": "noul", "noul": 0.85}}})
            if p == "/v1/extractions" and self.command == "POST":
                req = json.loads(raw_body)
                if "questions" in req:
                    return send_json(400, {"error": {"code": "invalid_request", "message": "questions forbidden"}})
                for spec in (req.get("assets") or {}).values():
                    if set(spec.keys()) - {"format", "data_base64", "type"} or "data_base64" not in spec:
                        return send_json(400, {"error": {"code": "invalid_request", "message": "bad asset schema"}})
                return send_json(200, {"id": "ext-1", "model": "ext-m", "answers": {"total": {"value": 42}}})
            if p == "/v1/responses/compact" and self.command == "POST":
                return send_json(200, {"output": [{"type": "compaction", "encrypted_content": "opaque"}]})
            if p == "/v1/messages" and self.command == "POST":
                req = json.loads(raw_body)
                if req.get("stream"):
                    chunks = (
                        b'data: {"type":"message_start","message":{"id":"msg_1"}}\n\n'
                        b'data: {"type":"message_stop"}\n\n'
                        b"data: [DONE]\n\n"
                    )
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.send_header("Content-Length", str(len(chunks)))
                    self.end_headers()
                    self.wfile.write(chunks)
                    return
                return send_json(200, {"id": "msg_1", "role": "assistant", "usage": {"input_tokens": 5, "output_tokens": 2}})
            if p == "/v1/generation" and self.command == "GET":
                return send_json(
                    200,
                    {"id": "req_1", "model": "m1", "inputTokens": 10, "outputTokens": 4, "cacheWriteTokens": 2, "currency": "USD"},
                )
            if p == "/v1/tools" and self.command == "GET":
                return send_json(200, {"data": [{"id": "web_search"}], "links": {"next": None}, "total_count": 1})
            if p == "/v1/tools/old_alias" and self.command == "GET":
                self.send_response(308)
                self.send_header("Location", "/v1/tools/web_search")
                self.end_headers()
                return
            if p == "/v1/tools/evil_alias" and self.command == "GET":
                self.send_response(308)
                self.send_header("Location", "https://evil.example/v1/tools/web_search")
                self.end_headers()
                return
            if p == "/v1/tools/offpath_alias" and self.command == "GET":
                self.send_response(308)
                self.send_header("Location", "/v1/tools/../other")
                self.end_headers()
                return
            if p == "/v1/tools/web_search" and self.command == "GET":
                return send_json(200, {"data": {"id": "web_search", "status": "available"}})
            if p == "/v1/tools/a%2Fb" or p == "/v1/videos/a%2Fb" or p == "/v1/batches/a%2Fb":
                return send_json(200, {"encoded": True})
            return send_json(404, {"error": {"code": "not_found", "message": p}})

        do_GET = _record_and_route
        do_POST = _record_and_route
        do_DELETE = _record_and_route

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}/v1"
    return server, base, recorded


def test_wave2_sync_routes_and_headers():
    server, base, recorded = _make_server()
    try:
        with Melara(api_key="test-key", server_url=base, app_name="wave2-app") as client:
            assert client.videos.create(model="v1", prompt="waves")["id"] == "video_123"
            assert client.videos.create(model="v1", input_reference=("f.png", b"png", "image/png"))["id"] == "video_123"
            assert client.videos.list(limit=5)["data"][0]["id"] == "video_123"
            assert client.videos.get("video_123")["status"] == "completed"
            assert client.videos.content("video_123") == b"\x00\x01MP4DATA"
            assert client.videos.list_models()["data"][0]["id"] == "vid-1"
            assert client.videos.get("a/b")["encoded"] is True

            assert client.images.edit(model="img", prompt="cat", image=("c.png", b"abc", "image/png"))["expires_at"] == 1700086400
            assert client.images.edit(
                model="img",
                prompt="cat",
                image=(("a.png", b"a", "image/png"), ("b.png", b"b", "image/png")),
                mask=(("m1.png", b"1", "image/png"), ("m2.png", b"2", "image/png")),
            )["expires_at"] == 1700086400
            assert client.images.edit(model="img", prompt="cat", images=[{"image_url": "data:image/png;base64,AA=="}])["data"][0]["media_type"] == "image/png"
            with client.images.edit(model="img", prompt="cat", image=("c.png", b"abc", "image/png"), stream=True) as img_stream:
                assert [ev["type"] for ev in img_stream] == ["image_edit.completed"]
            assert client.images.list_models()["data"][0]["id"] == "img-1"

            speech_url = client.tts.create_speech(model="tts-1", input="hi", output_delivery="url")
            assert speech_url.json()["media_type"] == "audio/mpeg"
            assert client.tts.list_models()["data"][0]["id"] == "tts-1"

            assert client.batches.create(endpoint="/v1/chat/completions")["id"] == "batch-123"
            assert client.batches.list(limit=10)["id"] == "batch-123"
            assert client.batches.get("batch-123")["status"] == "completed"
            cursor = "a" * 32
            assert client.batches.results("batch-123", limit=50, cursor=cursor)["object"] == "list"
            assert client.batches.cancel("batch-123")["status"] == "cancelling"
            assert client.batches.delete("batch-123")["deleted"] is True

            assert client.rerank.create(model="rr-1", query="q", documents=["d1"])["results"][0]["index"] == 0
            assert client.decisions.create(model="dec-1", input="text", questions=[{"type": "predicate"}])["answers"][0]["value"] is True
            assert client.decisions.systemone(model="sys-1", state="ok", questions={"safe": {"type": "noul"}})["answers"]["safe"]["noul"] == 0.85

            raw_b64 = base64.b64encode(b"hello").decode()
            assert client.extractions.create(
                model="ext-m",
                fields={"total": {"type": "number"}},
                state="see doc",
                assets={"doc": {"format": "png", "data_base64": raw_b64}},
                reference_date="2026-12-31",
            )["id"] == "ext-1"

            assert client.responses.compact(model="m1", input=[{"role": "user", "content": "hi"}])["output"][0]["type"] == "compaction"
            assert client.messages.create(model="m1", messages=[{"role": "user", "content": "hi"}], max_tokens=16)["usage"]["output_tokens"] == 2
            with client.messages.create(model="m1", messages=[{"role": "user", "content": "hi"}], max_tokens=16, stream=True) as stream:
                events = list(stream)
            assert [e["type"] for e in events] == ["message_start", "message_stop"]

            assert client.generations.get(id="req_1")["cacheWriteTokens"] == 2
            assert client.tools.list(offset=0, limit=10, api_format="responses")["total_count"] == 1
            assert client.tools.get("old_alias")["data"]["id"] == "web_search"
            assert client.tools.get("a/b")["encoded"] is True

            for status, vid in ((409, "video_409"), (410, "video_410")):
                with pytest.raises(errors.MelaraError) as exc:
                    client.videos.content(vid)
                assert exc.value.status_code == status

            for status, bid in ((409, "batch-409"), (410, "batch-410"), (413, "batch-413")):
                with pytest.raises(errors.MelaraError) as exc:
                    client.batches.results(bid)
                assert exc.value.status_code == status

        assert any(r["app_name"] == "wave2-app" and r["auth"] == "Bearer test-key" for r in recorded)
        alias_reqs = [r for r in recorded if r["path"] in ("/v1/tools/old_alias", "/v1/tools/web_search")]
        assert all(r["auth"] == "Bearer test-key" for r in alias_reqs)
        tuple_edit = [r for r in recorded if r["path"] == "/v1/images/edits" and b'name="image[]"' in r["body"]]
        assert tuple_edit and b'name="mask[]"' in tuple_edit[0]["body"]

        with httpx.Client(follow_redirects=False) as no_redirect:
            with Melara(api_key="test-key", server_url=base, client=no_redirect) as strict_client:
                assert strict_client.tools.get("old_alias")["data"]["id"] == "web_search"
                with pytest.raises(errors.ResponseValidationError):
                    strict_client.tools.get("evil_alias")
                with pytest.raises(errors.ResponseValidationError):
                    strict_client.tools.get("offpath_alias")
    finally:
        server.shutdown()
        server.server_close()


@pytest.mark.asyncio
async def test_wave2_async_routes():
    server, base, _ = _make_server()
    try:
        async with Melara(api_key="async-key", server_url=base) as client:
            assert (await client.videos.get_async("video_123"))["id"] == "video_123"
            assert await client.videos.content_async("video_123") == b"\x00\x01MP4DATA"
            assert (await client.videos.list_models_async())["data"][0]["id"] == "vid-1"
            assert (await client.images.list_models_async())["data"][0]["id"] == "img-1"
            assert (await client.tts.list_models_async())["data"][0]["id"] == "tts-1"
            speech_url = await client.tts.create_speech_async(model="tts-1", input="hi", output_delivery="url")
            assert speech_url.json()["media_type"] == "audio/mpeg"
            assert (await client.batches.results_async("batch-123", limit=5))["has_more"] is False
            assert (await client.rerank.create_async(model="rr", query="q", documents=["a"]))["results"][0]["index"] == 0
            assert (await client.decisions.systemone_async(model="s1", state="x", questions={"q": {}}))["model"] == "sys-1"
            assert (await client.extractions.create_async(model="e1", fields={"f": {}}, state="hello"))["id"] == "ext-1"
            assert (await client.responses.compact_async(model="m1", input="hi"))["output"][0]["type"] == "compaction"
            assert (await client.generations.get_async(id="req_1"))["inputTokens"] == 10
            assert (await client.tools.get_async("old_alias"))["data"]["id"] == "web_search"
            async with await client.messages.create_async(
                model="m1", messages=[{"role": "user", "content": "hi"}], max_tokens=8, stream=True
            ) as stream:
                events = [ev async for ev in stream]
            assert len(events) == 2
    finally:
        server.shutdown()
        server.server_close()


def test_wave2_validation_and_models():
    client = Melara(api_key="k", server_url="http://127.0.0.1:1/v1")
    for bad in (".", ".."):
        with pytest.raises(ValueError):
            client.videos.get(bad)
        with pytest.raises(ValueError):
            client.batches.get(bad)
        with pytest.raises(ValueError):
            client.tools.get(bad)

    with pytest.raises(ValueError):
        client.videos.create(model="v1", prompt="hi", promptText="bad")
    with pytest.raises(ValueError):
        client.videos.create(model="v1", prompt="hi", prompt_text="bad")
    with pytest.raises(ValueError):
        client.videos.create(model="v1")
    with pytest.raises(ValueError):
        client.videos.list_models(foo="bar")
    with pytest.raises(ValueError):
        client.images.list_models(foo="bar")
    with pytest.raises(ValueError):
        client.tts.list_models(foo="bar")

    with pytest.raises(ValueError):
        client.images.edit(model="m", image=("a.png", b"x", "image/png"), images=[{"image_url": "https://x"}])
    with pytest.raises(ValueError):
        client.images.edit(model="m", image=("a.png", b"x", "image/png"), mask=("m.png", b"x", "image/png"), **{"mask[]": []})
    with pytest.raises(ValueError):
        client.images.edit(model="m", images=[{"image_url": "data:image/png;base64,AA=="}], mask=("m.png", b"x", "image/png"))
    with pytest.raises(ValueError):
        client.images.edit(model="m", image=("a.png", b"x" * (30 * 1024 * 1024), "image/png"), mask=("m.png", b"y" * (3 * 1024 * 1024), "image/png"))
    with pytest.raises(ValueError):
        client.images.edit(model="m", image=("a.png", b"x", "image/png"), response_format="b64_json", stream=True)
    with pytest.raises(ValueError):
        client.images.edit(model="m", image=("a.png", b"x", "image/png"), **{"response_format": "b64_json", "stream": True})
    with pytest.raises(ValueError):
        client.images.edit(model="m", images=[{"image_url": "data:image/png;base64,AA=="}], stream=True)
    with pytest.raises(ValueError):
        client.images.edit(model="m", images=[{"image_url": "data:image/png;base64,AA=="}], **{"stream": True})

    with pytest.raises(ValueError):
        client.rerank.create(model="rr", query="q", documents="hello")
    with pytest.raises(ValueError):
        client.rerank.create(model="rr", query="q", documents=b"hello")

    with pytest.raises(ValueError):
        client.batches.results("b1", limit=0)
    with pytest.raises(ValueError):
        client.batches.results("b1", limit=True)
    with pytest.raises(ValueError):
        client.batches.results("b1", cursor="short")

    with pytest.raises(ValueError):
        client.extractions.create(model="e1", fields={"a": {}}, state="x", questions=[])
    with pytest.raises(ValueError):
        client.extractions.create(model="e1", fields={"a": {}}, assets={"doc": {"format": "png", "data": "AA=="}})
    with pytest.raises(ValueError):
        client.extractions.create(model="e1", fields={"a": {}}, assets={"doc": {"format": "png", "base64": "AA=="}})
    with pytest.raises(ValueError):
        client.extractions.create(model="e1", fields={"a": {}}, assets={"doc": {"format": "png", "data_base64": ""}})
    with pytest.raises(ValueError):
        client.extractions.create(model="e1", fields={"a": {}}, assets={"doc": {"format": "png", "data_base64": "data:image/png;base64,AA=="}})
    with pytest.raises(ValueError):
        client.extractions.create(model="e1", fields={"a": {}}, assets={"doc": {"format": "png", "data_base64": "AA==\n"}})
    with pytest.raises(ValueError):
        client.extractions.create(model="e1", fields={"a": {}}, state="x", reference_date="2026-99-99")

    with pytest.raises(ValueError):
        client.decisions.systemone(model="s1", state="x", questions={"a": {}}, stream=True)
    with pytest.raises(ValueError):
        client.generations.get(id="  ")
    with pytest.raises(ValueError):
        client.tools.list(offset=-1)
    with pytest.raises(ValueError):
        client.tools.list(limit=101)
    with pytest.raises(ValueError):
        client.tts.create_speech(model="t", input="hi", output_delivery="invalid")

    prefs = components.ProviderPreferences(zdr=True)
    assert prefs.model_dump() == {"zdr": True}
    prefs_false = components.ProviderPreferences(zdr=False, verified_zdr=False)
    assert prefs_false.model_dump() == {"zdr": False, "verified_zdr": False}
    prefs_verified = components.ProviderPreferences(zdr="verified", verified_zdr=True)
    assert prefs_verified.model_dump() == {"zdr": "verified", "verified_zdr": True}
    assert components.ProviderPreferences(zdr=None, verified_zdr=None).model_dump() == {}
    assert components.ProviderPreferences(zdr=UNSET, verified_zdr=UNSET).model_dump() == {}
    assert components.ProviderPreferences().zdr == UNSET
    assert components.ProviderPreferences().verified_zdr == UNSET
    assert components.ProviderPreferences.model_validate({"verifiedZdr": True}).model_dump() == {"verified_zdr": True}
    with pytest.raises(ValidationError):
        components.ProviderPreferences.model_validate({"verifiedZdr": True, "verified_zdr": False})
    with pytest.raises(ValidationError):
        components.ProviderPreferences.model_validate({"verifiedZdr": 1, "verified_zdr": True})
    with pytest.raises(ValidationError):
        components.ProviderPreferences.model_validate({"verifiedZdr": "true"})
    for bad_zdr in ("true", "invalid", 1, 0):
        with pytest.raises(ValidationError):
            components.ProviderPreferences(zdr=bad_zdr)
    for bad_verified in ("true", "verified", 1, 0):
        with pytest.raises(ValidationError):
            components.ProviderPreferences(verified_zdr=bad_verified)

    class _SubStr(str):
        pass

    class _EqualVerified:
        def __eq__(self, other):
            return other == "verified"

    for bad_provider in (
        "yes",
        {"verified_zdr": "true"},
        {"verified_zdr": 1},
        {"zdr": "true"},
        {"zdr": "other"},
        {"zdr": 1},
        {"zdr": _SubStr("verified")},
        {"zdr": _EqualVerified()},
    ):
        with pytest.raises(ValueError):
            client.extractions.create(model="e1", fields={"a": {}}, state="x", provider=bad_provider)

    srv, base, recorded = _make_server()
    try:
        with Melara(api_key="k", server_url=base) as ec:
            res = ec.extractions.create(
                model="e1",
                fields={"a": {}},
                state="x",
                provider={"zdr": "verified", "verified_zdr": True},
            )
            assert res["id"] == "ext-1"
            res_model = ec.extractions.create(
                model="e1",
                fields={"a": {}},
                state="x",
                provider=components.ProviderPreferences(zdr="verified", verified_zdr=True),
            )
            assert res_model["id"] == "ext-1"
            res_norm = ec.extractions.create(
                model="e1",
                fields={"a": {}},
                state="x",
                provider={"verifiedZdr": True, "zdr": None},
            )
            assert res_norm["id"] == "ext-1"
            res_msg = ec.messages.create(
                model="m1",
                messages=[{"role": "user", "content": "hi"}],
                max_tokens=8,
                provider={"verifiedZdr": True, "zdr": None},
            )
            assert res_msg["usage"]["output_tokens"] == 2
            with pytest.raises(ValueError):
                ec.extractions.create(
                    model="e1",
                    fields={"a": {}},
                    state="x",
                    provider={"verifiedZdr": True, "verified_zdr": False},
                )
        assert json.loads(recorded[0]["body"])["provider"] == {"zdr": "verified", "verified_zdr": True}
        assert json.loads(recorded[1]["body"])["provider"] == {"zdr": "verified", "verified_zdr": True}
        assert json.loads(recorded[2]["body"])["provider"] == {"verified_zdr": True}
        assert json.loads(recorded[3]["body"])["provider"] == {"verified_zdr": True}
    finally:
        srv.shutdown()
        srv.server_close()
    usage = components.ChatUsage(
        prompt_tokens=1,
        completion_tokens=1,
        total_tokens=2,
        server_tool_use_details=components.ServerToolUseDetails(web_fetch_requests=3),
        prompt_tokens_details=components.ChatUsagePromptTokensDetails(
            cache_write_tokens_details=components.CacheWriteTokensDetails(ttl_30m_tokens=4, ttl_12h_tokens=5)
        ),
    )
    dumped = usage.model_dump()
    assert dumped["server_tool_use_details"]["web_fetch_requests"] == 3
    assert dumped["prompt_tokens_details"]["cache_write_tokens_details"] == {"ttl_30m_tokens": 4, "ttl_12h_tokens": 5}
    vid = components.InputVideo(type="input_video", video_url="https://x/v.mp4", video_metadata={"fps": 2.0, "start_offset": "1s", "end_offset": "5s"})
    assert vid.model_dump()["video_metadata"]["fps"] == 2.0
    aud = components.InputAudio(type="input_audio", input_audio={"audio_url": "https://x/a.mp3"})
    assert aud.model_dump()["input_audio"] == {"audio_url": "https://x/a.mp3"}
    img_res = components.ImageGenerationResponse.model_validate(
        {"created": 1, "expires_at": 99, "data": [{"url": "https://x/i.png", "media_type": "image/png", "b64_json": None}]}
    )
    assert img_res.expires_at == 99

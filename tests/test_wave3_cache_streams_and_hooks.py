import asyncio
import io
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Literal, Optional, Union

import httpx
import pytest
from pydantic import BaseModel, Field

from melara import Melara
from melara._hooks.types import BeforeRequestContext, BeforeRequestHook, HookContext
from melara.utils.serializer_cache import (
    SERIALIZER_MODEL_CACHE_SIZE,
    clear_serializer_cache,
    get_wrapper_model,
)
from melara.agent_hooks import HookContextData, HookDecision, HooksManager
from melara.call_model import AgentTool
from melara.doom_loop import DoomLoopDetector
from melara.utils import eventstreaming, retries, serializers


def test_serializer_cache_reuses_models_and_preserves_order_and_literals(monkeypatch):
    clear_serializer_cache()
    calls = []
    real_create_model = serializers.create_model

    def spy_create_model(*args, **kwargs):
        calls.append(kwargs.get("body"))
        return real_create_model(*args, **kwargs)

    monkeypatch.setattr(serializers, "create_model", spy_create_model)

    assert serializers.unmarshal(1, Union[int, str]) == 1
    assert serializers.unmarshal(2, Union[int, str]) == 2
    assert len(calls) == 1

    # Distinct union order must produce distinct cache entries.
    k1 = get_wrapper_model("U", Union[int, str], lambda: object())
    k2 = get_wrapper_model("U", Union[str, int], lambda: object())
    assert k1 is not k2

    # Literal[True] and Literal[1] must not collide in the cache.
    lit_true = get_wrapper_model("L", Literal[True], lambda: object())
    lit_one = get_wrapper_model("L", Literal[1], lambda: object())
    assert lit_true is not lit_one

    # Cache stays bounded at SERIALIZER_MODEL_CACHE_SIZE.
    clear_serializer_cache()
    seen = []
    for i in range(SERIALIZER_MODEL_CACHE_SIZE + 5):
        marker = type(f"M{i}", (), {})
        seen.append(get_wrapper_model("B", marker, lambda m=marker: m))
    assert len(seen) == SERIALIZER_MODEL_CACHE_SIZE + 5
    evicted = get_wrapper_model("B", seen[0], lambda: "rebuilt")
    assert evicted == "rebuilt"


def test_event_stream_early_close_closes_generators():
    closed_flags = []

    class DummyResponse:
        def __init__(self):
            self.headers = {"content-type": "text/event-stream"}

        def iter_bytes(self):
            try:
                yield b'data: {"n": 1}\n\n'
                yield b'data: {"n": 2}\n\n'
                yield b"data: [DONE]\n\n"
            finally:
                closed_flags.append("gen")

        def close(self):
            closed_flags.append("resp")

    stream = eventstreaming.EventStream(DummyResponse(), json.loads, sentinel="[DONE]")
    first = next(iter(stream))
    assert first["data"]["n"] == 1
    stream.close()
    assert "gen" in closed_flags and "resp" in closed_flags


@pytest.mark.asyncio
async def test_event_stream_async_early_close_closes_generators():
    closed_flags = []

    class DummyAsyncResponse:
        def __init__(self):
            self.headers = {"content-type": "text/event-stream"}

        async def aiter_bytes(self):
            try:
                yield b'data: {"n": 1}\n\n'
                yield b'data: {"n": 2}\n\n'
                yield b"data: [DONE]\n\n"
            finally:
                closed_flags.append("agen")

        async def aclose(self):
            closed_flags.append("aresp")

    stream = eventstreaming.EventStreamAsync(DummyAsyncResponse(), json.loads, sentinel="[DONE]")
    first = await stream.__anext__()
    assert first["data"]["n"] == 1
    await stream.close()
    assert "agen" in closed_flags and "aresp" in closed_flags


def test_upload_replayability_check():
    byte_req = httpx.Request("POST", "https://example.com/upload", content=b"abc")
    assert retries.is_request_replayable(byte_req) is True

    def gen():
        yield b"chunk"

    stream_req = httpx.Request("POST", "https://example.com/upload", content=gen())
    assert retries.is_request_replayable(stream_req) is False


def _make_loop_server(responses: List[Dict[str, Any]]):
    idx_lock = threading.Lock()
    state = {"idx": 0}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or "0")
            _ = self.rfile.read(length) if length else b""
            with idx_lock:
                payload = responses[min(state["idx"], len(responses) - 1)]
                state["idx"] += 1
            data = json.dumps(payload).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}/v1", state


def test_hooks_fail_closed_and_args_update_sync():
    called_args: List[Any] = []
    post_events: List[str] = []

    def bad_prompt_hook(_ctx: HookContextData):
        raise RuntimeError("boom")

    block_hooks = HooksManager()
    block_hooks.register("user_prompt_submit", bad_prompt_hook)

    server, base, state = _make_loop_server([{"status": "completed", "output": []}])
    try:
        with Melara(api_key="k", server_url=base) as client:
            blocked = client.call_model(model="m1", prompt="hi", hooks=block_hooks)
            assert blocked.status == "stopped"
            assert state["idx"] == 0

            tool_hooks = HooksManager()
            tool_hooks.register(
                "pre_tool_use",
                lambda ctx: HookDecision(allow=True, updated_args={"x": ctx.args["x"] * 10}, has_updated_args=True),
                matcher="calc",
            )
            tool_hooks.register("post_tool_use", lambda ctx: post_events.append(ctx.tool_name or ""))

            server2, base2, _ = _make_loop_server(
                [
                    {
                        "status": "completed",
                        "output": [{"type": "function_call", "call_id": "c1", "name": "calc", "arguments": '{"x": 3}'}],
                    },
                    {
                        "status": "completed",
                        "output": [{"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "done"}]}],
                    },
                ]
            )
            try:
                tool = AgentTool(
                    name="calc",
                    description="calc",
                    parameters={"type": "object", "properties": {"x": {"type": "integer"}}, "required": ["x"]},
                    execute=lambda args: (called_args.append(args) or args["x"]),
                )
                with Melara(api_key="k", server_url=base2) as c2:
                    res = c2.call_model(model="m1", prompt="go", tools=[tool], hooks=tool_hooks)
                assert res.status == "completed"
                assert called_args == [{"x": 30}]
                assert post_events == ["calc"]
            finally:
                server2.shutdown()
                server2.server_close()
    finally:
        server.shutdown()
        server.server_close()


def test_doom_loop_stops_identical_calls_sync_and_async():
    repeated = {
        "status": "completed",
        "output": [{"type": "function_call", "call_id": "c1", "name": "ping", "arguments": '{"v": 1}'}],
    }
    tool = AgentTool(
        name="ping",
        description="ping",
        parameters={"type": "object", "properties": {"v": {"type": "integer"}}},
        execute=lambda _args: {"ok": True},
    )
    server, base, _ = _make_loop_server([repeated] * 10)
    try:
        with Melara(api_key="k", server_url=base) as client:
            res = client.call_model(
                model="m1",
                prompt="loop",
                tools=[tool],
                max_turns=10,
                doom_loop=DoomLoopDetector(threshold=3, window_size=6),
            )
        assert res.status == "stopped"
        assert res.turns == 3
    finally:
        server.shutdown()
        server.server_close()

    async def _run_async():
        s2, b2, _ = _make_loop_server([repeated] * 10)
        try:
            async with Melara(api_key="k", server_url=b2) as client:
                return await client.call_model_async(
                    model="m1",
                    prompt="loop",
                    tools=[tool],
                    max_turns=10,
                    doom_loop=DoomLoopDetector(threshold=3, window_size=6),
                )
        finally:
            s2.shutdown()
            s2.server_close()

    ares = asyncio.run(_run_async())
    assert ares.status == "stopped"
    assert ares.turns == 3


class _CalcInput(BaseModel):
    x: int


def _assert_all_function_calls_matched(items: List[Dict[str, Any]]) -> None:
    call_ids = {
        item.get("call_id")
        for item in items
        if item.get("type") == "function_call" and item.get("call_id")
    }
    output_ids = {
        item.get("call_id")
        for item in items
        if item.get("type") == "function_call_output" and item.get("call_id")
    }
    assert call_ids <= output_ids


def test_approval_resume_hooks_and_doom_loop_sync_and_async():
    def _run_case(is_async: bool):
        def _make_tools(received: List[Any]):
            return [
                AgentTool(
                    name="calc",
                    description="calc",
                    input_model=_CalcInput,
                    require_approval=True,
                    execute=lambda args: (received.append(args) or {"val": args.x}),
                ),
                AgentTool(
                    name="other",
                    description="other",
                    parameters={"type": "object", "properties": {}},
                    require_approval=True,
                    execute=lambda _args: {"ok": True},
                ),
            ]

        first_turn = {
            "status": "completed",
            "output": [{"type": "function_call", "call_id": "a1", "name": "calc", "arguments": '{"x": 2}'}],
        }
        final_turn = {
            "status": "completed",
            "output": [{"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "ok"}]}],
        }

        def _exec(responses, run_fn):
            server, base, _ = _make_loop_server(responses)
            try:
                return run_fn(base)
            finally:
                server.shutdown()
                server.server_close()

        def _deny_rewrite_invalid(base: str):
            received: List[Any] = []
            posts: List[str] = []
            tools = _make_tools(received)

            deny_hooks = HooksManager()
            deny_hooks.register("pre_tool_use", lambda _ctx: HookDecision(allow=False, reason="blocked"))
            deny_hooks.register("post_tool_use", lambda ctx: posts.append(ctx.tool_name or ""))

            rewrite_hooks = HooksManager()
            rewrite_hooks.register(
                "pre_tool_use",
                lambda _ctx: HookDecision(allow=True, updated_args={"x": 42}, has_updated_args=True),
            )
            rewrite_hooks.register("post_tool_use", lambda ctx: posts.append(ctx.tool_name or ""))

            bad_rewrite_hooks = HooksManager()
            bad_rewrite_hooks.register(
                "pre_tool_use",
                lambda _ctx: HookDecision(allow=True, updated_args={"x": "bad"}, has_updated_args=True),
            )

            doom_hooks = HooksManager()
            doom_hooks.register("pre_tool_use", lambda _ctx: HookDecision(allow=True))

            async def _async_flow():
                async with Melara(api_key="k", server_url=base) as c:
                    paused = await c.call_model_async(model="m1", prompt="go", tools=tools, hooks=deny_hooks)
                    assert paused.status == "awaiting_approval"
                    denied = await paused.resume_async(approve_tool_calls=["a1"])
                    assert denied.status == "completed"
                    assert denied.tool_results[0].rejected is True
                    assert received == []

                    p2 = await c.call_model_async(model="m1", prompt="go", tools=tools, hooks=rewrite_hooks)
                    ok = await p2.resume_async(approve_tool_calls=["a1"])
                    assert ok.status == "completed"
                    assert len(received) == 1 and isinstance(received[0], _CalcInput) and received[0].x == 42
                    assert posts == ["calc"]

                    p3 = await c.call_model_async(model="m1", prompt="go", tools=tools, hooks=bad_rewrite_hooks)
                    bad = await p3.resume_async(approve_tool_calls=["a1"])
                    assert bad.status == "completed"
                    assert bad.tool_results[0].error is not None
                    assert len(received) == 1

                    dd = DoomLoopDetector(threshold=2, window_size=4)
                    dd.record("calc", {"x": 2}, None)
                    p4 = await c.call_model_async(model="m1", prompt="go", tools=tools, hooks=doom_hooks, doom_loop=dd)
                    assert p4.status == "awaiting_approval"
                    stopped = await p4.resume_async(approve_tool_calls=["a1"])
                    assert stopped.status == "stopped"
                    assert stopped.pending_approvals == []
                    _assert_all_function_calls_matched(stopped.state.input)

            def _sync_flow():
                with Melara(api_key="k", server_url=base) as c:
                    paused = c.call_model(model="m1", prompt="go", tools=tools, hooks=deny_hooks)
                    assert paused.status == "awaiting_approval"
                    denied = paused.resume(approve_tool_calls=["a1"])
                    assert denied.status == "completed"
                    assert denied.tool_results[0].rejected is True
                    assert received == []

                    p2 = c.call_model(model="m1", prompt="go", tools=tools, hooks=rewrite_hooks)
                    ok = p2.resume(approve_tool_calls=["a1"])
                    assert ok.status == "completed"
                    assert len(received) == 1 and isinstance(received[0], _CalcInput) and received[0].x == 42
                    assert posts == ["calc"]

                    p3 = c.call_model(model="m1", prompt="go", tools=tools, hooks=bad_rewrite_hooks)
                    bad = p3.resume(approve_tool_calls=["a1"])
                    assert bad.status == "completed"
                    assert bad.tool_results[0].error is not None
                    assert len(received) == 1

                    dd = DoomLoopDetector(threshold=2, window_size=4)
                    dd.record("calc", {"x": 2}, None)
                    p4 = c.call_model(model="m1", prompt="go", tools=tools, hooks=doom_hooks, doom_loop=dd)
                    assert p4.status == "awaiting_approval"
                    stopped = p4.resume(approve_tool_calls=["a1"])
                    assert stopped.status == "stopped"
                    assert stopped.pending_approvals == []
                    _assert_all_function_calls_matched(stopped.state.input)

            if is_async:
                asyncio.run(_async_flow())
            else:
                _sync_flow()

        _exec(
            [first_turn, final_turn, first_turn, final_turn, first_turn, final_turn, first_turn, final_turn],
            _deny_rewrite_invalid,
        )

    _run_case(False)
    _run_case(True)


def test_prompt_hook_receives_both_inputs_and_excludes_denied_from_state():
    seen_prompts: List[Any] = []
    requests_seen: List[Dict[str, Any]] = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or "0")
            body = json.loads(self.rfile.read(length).decode())
            requests_seen.append(body)
            data = json.dumps({"status": "completed", "output": []}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}/v1"
    try:
        hooks = HooksManager()

        def _check_prompt(ctx: HookContextData):
            seen_prompts.append(ctx.prompt)
            if isinstance(ctx.prompt, dict):
                return HookDecision(allow=False, reason="blocked-combined")
            return HookDecision(allow=True)

        hooks.register("user_prompt_submit", _check_prompt)
        with Melara(api_key="k", server_url=base) as client:
            denied = client.call_model(
                model="m1",
                prompt="hello",
                input=[{"role": "user", "content": "secret-input"}],
                hooks=hooks,
            )
            assert denied.status == "stopped"
            assert seen_prompts == [{"prompt": "hello", "input": [{"role": "user", "content": "secret-input"}]}]
            assert denied.state.input == []
            assert requests_seen == []

            allowed = client.call_model(model="m1", prompt="safe", state=denied.state, hooks=hooks)
            assert allowed.status == "completed"
            assert len(requests_seen) == 1
            assert requests_seen[0]["input"] == [{"role": "user", "content": "safe"}]
    finally:
        server.shutdown()
        server.server_close()


def test_async_hook_cancelled_error_propagates():
    server, base, state = _make_loop_server([
        {
            "status": "completed",
            "output": [{"type": "function_call", "call_id": "c1", "name": "ping", "arguments": "{}"}],
        }
    ])
    try:
        async def _run():
            prompt_entered = asyncio.Event()
            tool_entered = asyncio.Event()

            async def _hang_prompt(_ctx: HookContextData):
                prompt_entered.set()
                await asyncio.sleep(5)
                return HookDecision(allow=True)

            async def _hang_tool(_ctx: HookContextData):
                tool_entered.set()
                await asyncio.sleep(5)
                return HookDecision(allow=True)

            prompt_hooks = HooksManager()
            prompt_hooks.register("user_prompt_submit", _hang_prompt)
            tool_hooks = HooksManager()
            tool_hooks.register("pre_tool_use", _hang_tool)
            tool = AgentTool(name="ping", description="ping", execute=lambda _args: {"ok": True})

            async with Melara(api_key="k", server_url=base) as client:
                t1 = asyncio.create_task(client.call_model_async(model="m1", prompt="hi", hooks=prompt_hooks))
                await asyncio.wait_for(prompt_entered.wait(), timeout=2.0)
                t1.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await t1
                assert state["idx"] == 0

                t2 = asyncio.create_task(client.call_model_async(model="m1", prompt="hi", tools=[tool], hooks=tool_hooks))
                await asyncio.wait_for(tool_entered.wait(), timeout=2.0)
                t2.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await t2
                assert state["idx"] == 1

        asyncio.run(_run())
    finally:
        server.shutdown()
        server.server_close()


def test_doom_loop_full_payload_error_calls_and_pending_consistency():
    dd = DoomLoopDetector(threshold=2, window_size=4)
    prefix = "a" * 70000
    assert dd.record("write", {"body": prefix + "1"}) is False
    assert dd.record("write", {"body": prefix + "2"}) is False
    assert dd.record("write", {"body": prefix + "2"}) is True

    bad_arg_resp = {
        "status": "completed",
        "output": [{"type": "function_call", "call_id": "b1", "name": "calc", "arguments": '{"x":"bad"}'}],
    }
    mixed_resp = {
        "status": "completed",
        "output": [
            {"type": "function_call", "call_id": "u1", "name": "unknown_tool", "arguments": "{}"},
            {"type": "function_call", "call_id": "p1", "name": "approve_me", "arguments": "{}"},
        ],
    }
    tools = [
        AgentTool(name="calc", description="calc", input_model=_CalcInput, execute=lambda args: args.x),
        AgentTool(name="approve_me", description="approve", require_approval=True, execute=lambda _args: {"ok": True}),
    ]
    server, base, _ = _make_loop_server([bad_arg_resp, bad_arg_resp, bad_arg_resp])
    try:
        with Melara(api_key="k", server_url=base) as client:
            res = client.call_model(
                model="m1",
                prompt="go",
                tools=tools,
                max_turns=6,
                doom_loop=DoomLoopDetector(threshold=2, window_size=4),
            )
            assert res.status == "stopped"
            assert res.turns == 2
    finally:
        server.shutdown()
        server.server_close()

    server2, base2, _ = _make_loop_server([mixed_resp, mixed_resp])
    try:
        with Melara(api_key="k", server_url=base2) as client:
            dd_mixed = DoomLoopDetector(threshold=2, window_size=4)
            dd_mixed.record("unknown_tool", {}, "err")
            mixed = client.call_model(
                model="m1",
                prompt="go",
                tools=tools,
                max_turns=6,
                doom_loop=dd_mixed,
            )
            assert mixed.status == "stopped"
            assert mixed.pending_approvals == []
            assert any(r.call_id == "p1" and r.rejected for r in mixed.tool_results)
            _assert_all_function_calls_matched(mixed.state.input)
    finally:
        server2.shutdown()
        server2.server_close()

    deny_hooks = HooksManager()
    deny_hooks.register("pre_tool_use", lambda _ctx: HookDecision(allow=False, reason="nope"))
    ok_resp = {
        "status": "completed",
        "output": [{"type": "function_call", "call_id": "c1", "name": "calc", "arguments": '{"x":1}'}],
    }
    server3, base3, _ = _make_loop_server([ok_resp, ok_resp, ok_resp])
    try:
        async def _run_async_denied():
            async with Melara(api_key="k", server_url=base3) as client:
                return await client.call_model_async(
                    model="m1",
                    prompt="go",
                    tools=tools,
                    hooks=deny_hooks,
                    max_turns=6,
                    doom_loop=DoomLoopDetector(threshold=2, window_size=4),
                )

        ares = asyncio.run(_run_async_denied())
        assert ares.status == "stopped"
        assert ares.turns == 2
    finally:
        server3.shutdown()
        server3.server_close()


def test_retries_multipart_seekable_non_seekable_and_post_hook_body():
    received_bodies: List[bytes] = []
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def do_POST(self):
            te = (self.headers.get("Transfer-Encoding") or "").lower()
            if "chunked" in te:
                chunks = []
                while True:
                    size_line = self.rfile.readline().strip()
                    if not size_line:
                        break
                    size = int(size_line, 16)
                    if size == 0:
                        _ = self.rfile.readline()
                        break
                    chunks.append(self.rfile.read(size))
                    _ = self.rfile.read(2)
                raw = b"".join(chunks)
            else:
                length = int(self.headers.get("Content-Length") or "0")
                raw = self.rfile.read(length) if length else b""
            with lock:
                received_bodies.append(raw)
                count = len(received_bodies)
            status = 500 if count == 1 else 200
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"{}")

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    cfg = retries.RetryConfig("backoff", retries.BackoffStrategy(1, 5, 1.0, 2000, jitter_ms=0), False)
    try:
        with Melara(api_key="k", server_url=base) as client:
            hook_ctx = HookContext(
                config=client.sdk_configuration,
                base_url=base,
                operation_id="upload",
                oauth2_scopes=None,
                security_source=None,
                tags=[],
                extensions={},
            )

            received_bodies.clear()
            mp_req = client.sdk_configuration.client.build_request(
                "POST", f"{base}/upload", files={"file": ("a.txt", b"hello-bytes", "text/plain")}
            )
            res = client.do_request(hook_ctx, mp_req, lambda code: code >= 400, retry_config=(cfg, ["500"]))
            assert res.status_code == 200
            assert len(received_bodies) == 2
            assert b"hello-bytes" in received_bodies[0] and b"hello-bytes" in received_bodies[1]

            received_bodies.clear()
            bio = io.BytesIO(b"0123456789")
            bio.seek(3)
            seek_req = client.sdk_configuration.client.build_request(
                "POST", f"{base}/upload", content=bio, headers={"Content-Length": "7"}
            )
            res2 = client.do_request(hook_ctx, seek_req, lambda code: code >= 400, retry_config=(cfg, ["500"]))
            assert res2.status_code == 200
            assert received_bodies == [b"3456789", b"3456789"]

            received_bodies.clear()

            def _gen():
                yield b"once"

            gen_req = client.sdk_configuration.client.build_request("POST", f"{base}/upload", content=_gen())
            res3 = client.do_request(hook_ctx, gen_req, lambda code: code >= 400, retry_config=(cfg, ["500"]))
            assert res3.status_code == 500
            assert len(received_bodies) == 1

            class _ReplaceWithNonSeekable(BeforeRequestHook):
                def before_request(self, hook_ctx: BeforeRequestContext, request: httpx.Request):
                    def _hook_gen():
                        yield b"hook-stream"

                    return httpx.Request("POST", str(request.url), content=_hook_gen())

            client.sdk_configuration.__dict__["_hooks"].register_before_request_hook(_ReplaceWithNonSeekable())
            received_bodies.clear()
            orig_req = client.sdk_configuration.client.build_request("POST", f"{base}/upload", content=b"replayable")
            res4 = client.do_request(hook_ctx, orig_req, lambda code: code >= 400, retry_config=(cfg, ["500"]))
            assert res4.status_code == 500
            assert len(received_bodies) == 1

        async def _async_checks():
            async with Melara(api_key="k", server_url=base) as client:
                hook_ctx = HookContext(
                    config=client.sdk_configuration,
                    base_url=base,
                    operation_id="upload",
                    oauth2_scopes=None,
                    security_source=None,
                    tags=[],
                    extensions={},
                )
                received_bodies.clear()
                mp_req = client.sdk_configuration.async_client.build_request(
                    "POST", f"{base}/upload", files={"file": ("a.txt", b"async-bytes", "text/plain")}
                )
                res = await client.do_request_async(hook_ctx, mp_req, lambda code: code >= 400, retry_config=(cfg, ["500"]))
                assert res.status_code == 200
                assert len(received_bodies) == 2
                assert b"async-bytes" in received_bodies[0] and b"async-bytes" in received_bodies[1]

                received_bodies.clear()

                class _AsyncSeekable:
                    def __init__(self, data: bytes, start: int = 0) -> None:
                        self._bio = io.BytesIO(data)
                        self._bio.seek(start)

                    async def aread(self, size: int = -1) -> bytes:
                        return self._bio.read(size)

                    def __aiter__(self):
                        return self

                    async def __anext__(self) -> bytes:
                        chunk = await self.aread(65536)
                        if not chunk:
                            raise StopAsyncIteration
                        return chunk

                    def seekable(self) -> bool:
                        return True

                    def tell(self) -> int:
                        return self._bio.tell()

                    def seek(self, offset: int, whence: int = 0) -> int:
                        return self._bio.seek(offset, whence)

                seek_req = client.sdk_configuration.async_client.build_request(
                    "POST", f"{base}/upload", content=_AsyncSeekable(b"abcdef", start=2), headers={"Content-Length": "4"}
                )
                res2 = await client.do_request_async(hook_ctx, seek_req, lambda code: code >= 400, retry_config=(cfg, ["500"]))
                assert res2.status_code == 200
                assert received_bodies == [b"cdef", b"cdef"]

        asyncio.run(_async_checks())
    finally:
        server.shutdown()
        server.server_close()


def test_event_stream_cross_thread_and_cross_task_close():
    entered = threading.Event()
    release = threading.Event()
    resp_closed = []

    class ThreadResp:
        headers = {"content-type": "text/event-stream"}

        def iter_bytes(self):
            entered.set()
            release.wait(timeout=2)
            yield b'data: {"n": 1}\n\n'
            yield b"data: [DONE]\n\n"

        def close(self):
            resp_closed.append("sync")

    es = eventstreaming.EventStream(ThreadResp(), json.loads, sentinel="[DONE]")
    t = threading.Thread(target=lambda: list(es))
    t.start()
    assert entered.wait(timeout=2)
    es.close()
    release.set()
    t.join(timeout=2)
    assert "sync" in resp_closed

    async def _async_close_race():
        aentered = asyncio.Event()
        arelease = asyncio.Event()
        aclosed = []

        class AsyncResp:
            headers = {"content-type": "text/event-stream"}

            async def aiter_bytes(self):
                aentered.set()
                await arelease.wait()
                yield b'data: {"n": 1}\n\n'
                yield b"data: [DONE]\n\n"

            async def aclose(self):
                aclosed.append("async")

        aes = eventstreaming.EventStreamAsync(AsyncResp(), json.loads, sentinel="[DONE]")
        task = asyncio.create_task(aes.__anext__())
        await asyncio.wait_for(aentered.wait(), timeout=2)
        await aes.close()
        arelease.set()
        try:
            await asyncio.wait_for(task, timeout=2)
        except StopAsyncIteration:
            pass
        assert "async" in aclosed

    asyncio.run(_async_close_race())


class _AliasedInput(BaseModel):
    user_id: int = Field(alias="userId")


def test_wave3_r2_alias_fp_and_replay_guards():
    seen_models: List[_AliasedInput] = []
    alias_tool = AgentTool(
        name="lookup",
        description="lookup",
        input_model=_AliasedInput,
        require_approval=True,
        execute=lambda args: (seen_models.append(args) or {"user_id": args.user_id}),
    )
    alias_hooks = HooksManager()
    alias_hooks.register(
        "pre_tool_use",
        lambda _ctx: HookDecision(allow=True, updated_args=_AliasedInput(userId=7), has_updated_args=True),
    )
    bad_arg_hooks = HooksManager()
    bad_arg_hooks.register(
        "pre_tool_use",
        lambda _ctx: HookDecision(allow=True, updated_args={"userId": "bad"}, has_updated_args=True),
    )
    first_turn = {
        "status": "completed",
        "output": [{"type": "function_call", "call_id": "u1", "name": "lookup", "arguments": '{"userId": 1}'}],
    }
    final_turn = {
        "status": "completed",
        "output": [{"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "ok"}]}],
    }
    server, base, _ = _make_loop_server([first_turn, final_turn, first_turn, first_turn])
    try:
        with Melara(api_key="k", server_url=base) as client:
            paused = client.call_model(model="m1", prompt="go", tools=[alias_tool], hooks=alias_hooks)
            res = paused.resume(approve_tool_calls=["u1"])
            assert res.status == "completed"
            assert len(seen_models) == 1 and seen_models[0].user_id == 7

            dd_sync = DoomLoopDetector(threshold=2, window_size=4)
            dd_sync.record("lookup", {"userId": "bad"}, "err")
            p_sync = client.call_model(
                model="m1", prompt="go", tools=[alias_tool], hooks=bad_arg_hooks, doom_loop=dd_sync
            )
            assert p_sync.status == "awaiting_approval"
            stopped_sync = p_sync.resume(approve_tool_calls=["u1"])
            assert stopped_sync.status == "stopped"

        async def _async_bad_fp():
            async with Melara(api_key="k", server_url=base) as client:
                dd_async = DoomLoopDetector(threshold=2, window_size=4)
                dd_async.record("lookup", {"userId": "bad"}, "err")
                p_async = await client.call_model_async(
                    model="m1", prompt="go", tools=[alias_tool], hooks=bad_arg_hooks, doom_loop=dd_async
                )
                assert p_async.status == "awaiting_approval"
                return await p_async.resume_async(approve_tool_calls=["u1"])

        stopped_async = asyncio.run(_async_bad_fp())
        assert stopped_async.status == "stopped"
    finally:
        server.shutdown()
        server.server_close()

    class _TellRaises:
        def seekable(self) -> bool:
            return True

        def seek(self, offset: int, whence: int = 0) -> int:
            return offset

        def tell(self) -> int:
            raise OSError("no tell")

        def read(self, size: int = -1) -> bytes:
            return b""

        def __iter__(self):
            return iter(())

    class _AsyncSeek:
        def seekable(self) -> bool:
            return True

        async def seek(self, offset: int, whence: int = 0) -> int:
            return offset

        def tell(self) -> int:
            return 0

        def read(self, size: int = -1) -> bytes:
            return b""

        def __iter__(self):
            return iter(())

    class _AsyncTell:
        def seekable(self) -> bool:
            return True

        def seek(self, offset: int, whence: int = 0) -> int:
            return offset

        async def tell(self) -> int:
            return 0

        def read(self, size: int = -1) -> bytes:
            return b""

        def __iter__(self):
            return iter(())

    class _AsyncSeekableFlag:
        async def seekable(self) -> bool:
            return True

        def seek(self, offset: int, whence: int = 0) -> int:
            return offset

        def tell(self) -> int:
            return 0

        def read(self, size: int = -1) -> bytes:
            return b""

        def __iter__(self):
            return iter(())

    for bad_stream in (_TellRaises(), _AsyncSeek(), _AsyncTell(), _AsyncSeekableFlag()):
        bad_req = httpx.Request("POST", "https://example.com/upload", content=bad_stream)
        ok, _ = retries.prepare_request_replay(bad_req)
        assert ok is False

    seen_count = {"n": 0}
    lock = threading.Lock()

    class _Always500(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def do_POST(self):
            te = (self.headers.get("Transfer-Encoding") or "").lower()
            if "chunked" in te:
                while True:
                    line = self.rfile.readline().strip()
                    if not line:
                        break
                    sz = int(line, 16)
                    if sz == 0:
                        _ = self.rfile.readline()
                        break
                    _ = self.rfile.read(sz)
                    _ = self.rfile.read(2)
            else:
                length = int(self.headers.get("Content-Length") or "0")
                _ = self.rfile.read(length) if length else b""
            with lock:
                seen_count["n"] += 1
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"{}")

    s500 = ThreadingHTTPServer(("127.0.0.1", 0), _Always500)
    threading.Thread(target=s500.serve_forever, daemon=True).start()
    b500 = f"http://127.0.0.1:{s500.server_address[1]}"
    cfg = retries.RetryConfig("backoff", retries.BackoffStrategy(1, 5, 1.0, 2000, jitter_ms=0), False)
    try:
        with Melara(api_key="k", server_url=b500) as client:
            calls = {"n": 0}

            class _SwapOnSecondAttempt(BeforeRequestHook):
                def before_request(self, hook_ctx: BeforeRequestContext, request: httpx.Request):
                    calls["n"] += 1
                    if calls["n"] >= 2:
                        def _gen():
                            yield b"non-replayable"

                        return httpx.Request("POST", str(request.url), content=_gen())
                    return request

            client.sdk_configuration.__dict__["_hooks"].register_before_request_hook(_SwapOnSecondAttempt())
            hctx = HookContext(
                config=client.sdk_configuration,
                base_url=b500,
                operation_id="upload",
                oauth2_scopes=None,
                security_source=None,
                tags=[],
                extensions={},
            )
            req = client.sdk_configuration.client.build_request("POST", f"{b500}/upload", content=b"ok")
            res = client.do_request(hctx, req, lambda code: code >= 400, retry_config=(cfg, ["500"]))
            assert res.status_code == 500
            assert seen_count["n"] == 2
    finally:
        s500.shutdown()
        s500.server_close()

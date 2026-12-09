# Melara Python SDK

English | [Русский](https://github.com/melaralabs/melara-python/blob/main/README.ru.md)

The official Python client for the Melara API, with sync and async clients, streaming and realtime sessions. Python 3.10 or later is required.

```bash
pip install melara
```

## Quick start

```python
import os
from melara import Melara

with Melara(api_key=os.environ["MELARA_API_KEY"],
            app_name="Example app", app_url="https://app.example") as client:
    result = client.chat.send(
        model="your-model-id",
        messages=[{"role": "user", "content": "Hello"}],
    )
    print(result.choices[0].message.content)
```

## Configuration

The client calls Melara's API by default. To use another base URL, set `server_url` or the `MELARA_BASE_URL` environment variable, including `/v1`. An explicit value takes precedence over the environment. The API key comes from `api_key` or `MELARA_API_KEY`; you can also pass a function that returns the key, and it is called for each request.

`app_name` and `app_url` identify your app on every request (sent as `X-Melara-App-Name` and `X-Melara-App-Url`), and can be overridden per call.

## Timeouts and retries

The client waits as long as a reply takes; only connecting is limited, to 10 seconds. To set a limit of your own, pass `timeout_ms` to the client or to a call.

A chat, responses, embeddings, image, speech, transcription or model list request that gets a rate limit (429) or a server error (500, 502 or 503) is tried again for up to 10 seconds, after the wait the server asks for when it gives one; if that wait does not fit in the 10 seconds, the error is returned straight away. Any other error, such as a model that is not found, is not retried, and neither is an image request whose result was already billed. A connection that never reached the server is tried again. A request that times out or loses its connection after it was sent is never sent again, because the first attempt may already have been billed. Realtime requests are never retried. Pass `retry_config=None` to turn retries off, or your own `RetryConfig` to change them.

## What you can call

- `chat.send` and `responses.send` (`beta.responses` is a deprecated alias)
- `call_model` and `call_model_async` for multi-turn tool orchestration, approval gates, manual client tools, and streaming events
- `search.create` for paid web search
- `embeddings.generate`
- `models.list` (supports `include_metadata=True`), which returns the model records in `response.result`
- `images.generate`, which returns URL or base64 images
- `tts.create_speech` for text to speech
- `stt.create_transcription_multipart` for speech to text, with an uploaded audio file
- `client.realtime` for live voice and text sessions (below)
- `melara.testing.ScriptedMelara` for deterministic offline testing without network calls

Every method has an `_async` counterpart.

## Guardrails

To check one request against guardrails saved in your workspace, name them: `guardrails=["strict-pii"]` on chat, responses, embeddings, image, speech and transcription requests. Named guardrails come on top of your key and workspace rules and can never lift them. On transcription their model, routing, privacy and spending rules apply; the audio and the transcript are not checked for content. Realtime sessions take no names; your key and workspace rules still apply there.

To manage them, create a client with a management key and use `client.guardrails`:

```python
admin = Melara(api_key=os.environ["MELARA_MANAGEMENT_KEY"])
listed = admin.guardrails.list(workspace_id=workspace_id)
admin.guardrails.create(workspace_id=workspace_id, name="strict-pii", require_zdr=True)
```

It also has `get`, `update`, `delete`, `catalog`, `set_assignments`, `add_pattern`, `remove_pattern` and `test`. Answers are the decoded JSON.

Delete Guard and Comment Guard are settings of a saved guardrail. They check the tool calls a model sends back, before your app runs them:

```python
admin.guardrails.create(
    workspace_id=workspace_id,
    name="strict-tools",
    delete_guard={"action": "block"},
    comment_guard={"action": "refuse", "max_lines": 2},
    shell_tools=["run_script"],
)
```

`shell_tools` names your own shell tools, and `None` turns a guard off in that guardrail. Secrets Guard is the `secrets` entry of `content_filter_builtins`; an `update` that changes it needs `expected_revision`. To use them on one request, name the saved guardrail in `guardrails`.

## Streaming

Pass `stream=True` to `chat.send` or `responses.send` and iterate the result. Use the stream as a context manager, or close it when you are done. If you pass in your own HTTPX client, you stay responsible for closing it, and its timeouts apply.

## Realtime

`client.realtime.connect(model=...)` opens a voice and text session from your server. Send events as dictionaries and iterate the session to receive events. Iteration ends when the server closes the session normally; an abnormal close raises `RealtimeError` with its `code` and `reason`. `connect_async` is the asyncio version.

```python
with Melara(api_key=os.environ["MELARA_API_KEY"]) as client:
    with client.realtime.connect(model="your-realtime-model") as session:
        session.send({"type": "response.create", "response": {"output_modalities": ["text"]}})
        for event in session:
            if event["type"] == "response.output_text.delta":
                print(event["delta"], end="")
            if event["type"] == "response.done":
                break
```

For a browser app, call `client.realtime.client_secrets.create(model=...)` on your server and hand the returned `value` and `url` to the page. The secret is short-lived and opens one session without exposing your API key.

## Errors

```python
from melara import errors

try:
    result = client.chat.send(model="your-model-id", messages=[])
except errors.PaymentRequiredResponseError as error:
    print(error.data.error.code)  # for example no_credits or credits_exhausted
```

Errors keep the Melara error code, the message, the HTTP status, the headers and the raw response. Error details are meant for developers; show your own message to end users.

## License

Apache-2.0

from typing import Any, Dict, Sequence, Tuple

from melara._rest import (
    require_non_empty_str,
    send_json,
    send_json_async,
    send_sse,
    send_sse_async,
    split_options,
)
from melara.basesdk import BaseSDK


def _prepare(
    model: str,
    chat_messages: Sequence[Any],
    max_tokens: int,
    stream: bool,
    kwargs: Dict[str, Any],
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    require_non_empty_str(model, "model")
    fields, options = split_options(kwargs)
    body: Dict[str, Any] = {
        "model": model,
        "messages": list(chat_messages),
        "max_tokens": max_tokens,
        **fields,
    }
    if stream:
        body["stream"] = True
    return body, options


class Messages(BaseSDK):
    def create(
        self,
        *,
        model: str,
        messages: Sequence[Any],
        max_tokens: int,
        stream: bool = False,
        **kwargs: Any,
    ) -> Any:
        body, options = _prepare(model, messages, max_tokens, stream, kwargs)
        sender = send_sse if stream else send_json
        return sender(
            self,
            method="POST",
            path="/messages",
            operation_id="createMessage",
            tag="Messages",
            json_body=body,
            options=options,
        )

    async def create_async(
        self,
        *,
        model: str,
        messages: Sequence[Any],
        max_tokens: int,
        stream: bool = False,
        **kwargs: Any,
    ) -> Any:
        body, options = _prepare(model, messages, max_tokens, stream, kwargs)
        sender = send_sse_async if stream else send_json_async
        return await sender(
            self,
            method="POST",
            path="/messages",
            operation_id="createMessage",
            tag="Messages",
            json_body=body,
            options=options,
        )

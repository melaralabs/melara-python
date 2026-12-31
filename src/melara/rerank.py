from typing import Any, Sequence

from melara._rest import require_non_empty_str, send_json, send_json_async, split_options
from melara.basesdk import BaseSDK
from melara.locales import en as messages


class Rerank(BaseSDK):
    def create(
        self,
        *,
        model: str,
        query: str,
        documents: Sequence[Any],
        **kwargs: Any,
    ) -> Any:
        require_non_empty_str(model, "model")
        require_non_empty_str(query, "query")
        if isinstance(documents, (str, bytes, bytearray)) or not isinstance(documents, Sequence):
            raise ValueError(messages.INVALID_VALUE.format(name="documents"))
        fields, options = split_options(kwargs)
        body = {**fields, "model": model, "query": query, "documents": list(documents)}
        return send_json(
            self,
            method="POST",
            path="/rerank",
            operation_id="createRerank",
            tag="Rerank",
            json_body=body,
            options=options,
        )

    async def create_async(
        self,
        *,
        model: str,
        query: str,
        documents: Sequence[Any],
        **kwargs: Any,
    ) -> Any:
        require_non_empty_str(model, "model")
        require_non_empty_str(query, "query")
        if isinstance(documents, (str, bytes, bytearray)) or not isinstance(documents, Sequence):
            raise ValueError(messages.INVALID_VALUE.format(name="documents"))
        fields, options = split_options(kwargs)
        body = {**fields, "model": model, "query": query, "documents": list(documents)}
        return await send_json_async(
            self,
            method="POST",
            path="/rerank",
            operation_id="createRerank",
            tag="Rerank",
            json_body=body,
            options=options,
        )

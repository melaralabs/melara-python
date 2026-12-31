import re
from typing import Any, Dict, Optional

from melara._rest import (
    encode_segment,
    send_json,
    send_json_async,
    split_options,
    validate_int_range,
)
from melara.basesdk import BaseSDK
from melara.locales import en as messages

_CURSOR_RE = re.compile(r"^[A-Za-z0-9_-]{32}$")


def _results_query(limit: Optional[int], cursor: Optional[str]) -> Dict[str, Any]:
    query: Dict[str, Any] = {}
    if limit is not None:
        query["limit"] = validate_int_range(limit, 1, 1000, messages.BATCH_LIMIT_INVALID)
    if cursor is not None:
        if not isinstance(cursor, str) or not _CURSOR_RE.fullmatch(cursor):
            raise ValueError(messages.BATCH_CURSOR_INVALID)
        query["cursor"] = cursor
    return query


class Batches(BaseSDK):
    def create(self, **kwargs: Any) -> Any:
        body, options = split_options(kwargs)
        return send_json(
            self,
            method="POST",
            path="/batches",
            operation_id="createBatch",
            tag="Batches",
            json_body=body,
            options=options,
        )

    async def create_async(self, **kwargs: Any) -> Any:
        body, options = split_options(kwargs)
        return await send_json_async(
            self,
            method="POST",
            path="/batches",
            operation_id="createBatch",
            tag="Batches",
            json_body=body,
            options=options,
        )

    def list(self, **kwargs: Any) -> Any:
        query, options = split_options(kwargs)
        return send_json(
            self,
            method="GET",
            path="/batches",
            operation_id="listBatches",
            tag="Batches",
            query=query,
            options=options,
        )

    async def list_async(self, **kwargs: Any) -> Any:
        query, options = split_options(kwargs)
        return await send_json_async(
            self,
            method="GET",
            path="/batches",
            operation_id="listBatches",
            tag="Batches",
            query=query,
            options=options,
        )

    def get(self, batch_id: str, **options: Any) -> Any:
        seg = encode_segment(batch_id, "batch_id")
        return send_json(
            self,
            method="GET",
            path=f"/batches/{seg}",
            operation_id="getBatch",
            tag="Batches",
            options=options,
        )

    async def get_async(self, batch_id: str, **options: Any) -> Any:
        seg = encode_segment(batch_id, "batch_id")
        return await send_json_async(
            self,
            method="GET",
            path=f"/batches/{seg}",
            operation_id="getBatch",
            tag="Batches",
            options=options,
        )

    def results(
        self,
        batch_id: str,
        *,
        limit: Optional[int] = None,
        cursor: Optional[str] = None,
        **options: Any,
    ) -> Any:
        seg = encode_segment(batch_id, "batch_id")
        query = _results_query(limit, cursor)
        return send_json(
            self,
            method="GET",
            path=f"/batches/{seg}/results",
            operation_id="getBatchResults",
            tag="Batches",
            query=query,
            options=options,
        )

    async def results_async(
        self,
        batch_id: str,
        *,
        limit: Optional[int] = None,
        cursor: Optional[str] = None,
        **options: Any,
    ) -> Any:
        seg = encode_segment(batch_id, "batch_id")
        query = _results_query(limit, cursor)
        return await send_json_async(
            self,
            method="GET",
            path=f"/batches/{seg}/results",
            operation_id="getBatchResults",
            tag="Batches",
            query=query,
            options=options,
        )

    def cancel(self, batch_id: str, **options: Any) -> Any:
        seg = encode_segment(batch_id, "batch_id")
        return send_json(
            self,
            method="POST",
            path=f"/batches/{seg}/cancel",
            operation_id="cancelBatch",
            tag="Batches",
            options=options,
        )

    async def cancel_async(self, batch_id: str, **options: Any) -> Any:
        seg = encode_segment(batch_id, "batch_id")
        return await send_json_async(
            self,
            method="POST",
            path=f"/batches/{seg}/cancel",
            operation_id="cancelBatch",
            tag="Batches",
            options=options,
        )

    def delete(self, batch_id: str, **options: Any) -> Any:
        seg = encode_segment(batch_id, "batch_id")
        return send_json(
            self,
            method="DELETE",
            path=f"/batches/{seg}",
            operation_id="deleteBatch",
            tag="Batches",
            options=options,
        )

    async def delete_async(self, batch_id: str, **options: Any) -> Any:
        seg = encode_segment(batch_id, "batch_id")
        return await send_json_async(
            self,
            method="DELETE",
            path=f"/batches/{seg}",
            operation_id="deleteBatch",
            tag="Batches",
            options=options,
        )

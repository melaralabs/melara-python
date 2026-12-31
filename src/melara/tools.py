from typing import Any, Dict, Optional

from melara._rest import encode_segment, send_json, send_json_async, validate_int_range
from melara.basesdk import BaseSDK
from melara.locales import en as messages


def _list_query(offset: int, limit: int, api_format: Optional[str]) -> Dict[str, Any]:
    query: Dict[str, Any] = {
        "offset": validate_int_range(offset, 0, None, messages.TOOLS_OFFSET_INVALID),
        "limit": validate_int_range(limit, 1, 100, messages.TOOLS_LIMIT_INVALID),
    }
    if api_format is not None:
        query["api_format"] = api_format
    return query


class Tools(BaseSDK):
    def list(
        self,
        *,
        offset: int = 0,
        limit: int = 50,
        api_format: Optional[str] = None,
        **options: Any,
    ) -> Any:
        query = _list_query(offset, limit, api_format)
        return send_json(
            self,
            method="GET",
            path="/tools",
            operation_id="listTools",
            tag="Tools",
            query=query,
            options=options,
        )

    async def list_async(
        self,
        *,
        offset: int = 0,
        limit: int = 50,
        api_format: Optional[str] = None,
        **options: Any,
    ) -> Any:
        query = _list_query(offset, limit, api_format)
        return await send_json_async(
            self,
            method="GET",
            path="/tools",
            operation_id="listTools",
            tag="Tools",
            query=query,
            options=options,
        )

    def get(self, name: str, **options: Any) -> Any:
        seg = encode_segment(name, "name")
        return send_json(
            self,
            follow_alias_prefix="tools",
            method="GET",
            path=f"/tools/{seg}",
            operation_id="getTool",
            tag="Tools",
            options=options,
        )

    async def get_async(self, name: str, **options: Any) -> Any:
        seg = encode_segment(name, "name")
        return await send_json_async(
            self,
            follow_alias_prefix="tools",
            method="GET",
            path=f"/tools/{seg}",
            operation_id="getTool",
            tag="Tools",
            options=options,
        )

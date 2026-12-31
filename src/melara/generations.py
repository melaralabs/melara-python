from typing import Any

from melara._rest import send_json, send_json_async
from melara.basesdk import BaseSDK
from melara.locales import en as messages


def _require_id(generation_id: Any) -> str:
    if not isinstance(generation_id, str) or not generation_id.strip():
        raise ValueError(messages.GENERATION_ID_REQUIRED)
    return generation_id.strip()


class Generations(BaseSDK):
    def get(self, *, id: str, **options: Any) -> Any:
        req_id = _require_id(id)
        return send_json(
            self,
            method="GET",
            path="/generation",
            operation_id="getGeneration",
            tag="Generations",
            query={"id": req_id},
            options=options,
        )

    async def get_async(self, *, id: str, **options: Any) -> Any:
        req_id = _require_id(id)
        return await send_json_async(
            self,
            method="GET",
            path="/generation",
            operation_id="getGeneration",
            tag="Generations",
            query={"id": req_id},
            options=options,
        )

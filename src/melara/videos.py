import json
from typing import Any, Dict, List, Mapping, Optional, Tuple

from melara._rest import (
    encode_segment,
    require_non_empty_str,
    send_bytes,
    send_bytes_async,
    send_json,
    send_json_async,
    split_options,
)
from melara.basesdk import BaseSDK
from melara.locales import en as messages


def _prepare_create(
    model: str,
    prompt: Optional[str],
    input_reference: Any,
    input_references: Any,
    frame_images: Any,
    kwargs: Mapping[str, Any],
) -> Tuple[Optional[Dict[str, Any]], Optional[Tuple[Dict[str, Any], List[Tuple[str, Any]]]], Dict[str, Any]]:
    fields, options = split_options(kwargs)
    if "promptText" in fields or "prompt_text" in fields:
        raise ValueError(messages.VIDEO_PROMPT_ALIAS_FORBIDDEN)
    require_non_empty_str(model, "model")
    has_media = input_reference is not None or bool(input_references) or bool(frame_images)
    if (prompt is None or not str(prompt).strip()) and not has_media:
        raise ValueError(messages.VIDEO_PROMPT_REQUIRED)

    payload: Dict[str, Any] = {**fields, "model": model}
    if prompt is not None:
        payload["prompt"] = prompt
    if input_references is not None:
        payload["input_references"] = input_references
    if frame_images is not None:
        payload["frame_images"] = frame_images

    if input_reference is None:
        return payload, None, options

    data: Dict[str, str] = {}
    for key, val in payload.items():
        if val is None:
            continue
        data[key] = val if isinstance(val, str) else json.dumps(val, allow_nan=False)
    return None, (data, [("input_reference", input_reference)]), options


class Videos(BaseSDK):
    def create(
        self,
        *,
        model: str,
        prompt: Optional[str] = None,
        input_reference: Any = None,
        input_references: Any = None,
        frame_images: Any = None,
        **kwargs: Any,
    ) -> Any:
        json_body, multipart, options = _prepare_create(
            model, prompt, input_reference, input_references, frame_images, kwargs
        )
        return send_json(
            self,
            method="POST",
            path="/videos",
            operation_id="createVideo",
            tag="Videos",
            json_body=json_body,
            multipart=multipart,
            options=options,
        )

    async def create_async(
        self,
        *,
        model: str,
        prompt: Optional[str] = None,
        input_reference: Any = None,
        input_references: Any = None,
        frame_images: Any = None,
        **kwargs: Any,
    ) -> Any:
        json_body, multipart, options = _prepare_create(
            model, prompt, input_reference, input_references, frame_images, kwargs
        )
        return await send_json_async(
            self,
            method="POST",
            path="/videos",
            operation_id="createVideo",
            tag="Videos",
            json_body=json_body,
            multipart=multipart,
            options=options,
        )

    def list(self, **kwargs: Any) -> Any:
        query, options = split_options(kwargs)
        return send_json(
            self,
            method="GET",
            path="/videos",
            operation_id="listVideos",
            tag="Videos",
            query=query,
            options=options,
        )

    async def list_async(self, **kwargs: Any) -> Any:
        query, options = split_options(kwargs)
        return await send_json_async(
            self,
            method="GET",
            path="/videos",
            operation_id="listVideos",
            tag="Videos",
            query=query,
            options=options,
        )

    def get(self, video_id: str, **options: Any) -> Any:
        seg = encode_segment(video_id, "video_id")
        return send_json(
            self,
            method="GET",
            path=f"/videos/{seg}",
            operation_id="getVideo",
            tag="Videos",
            options=options,
        )

    async def get_async(self, video_id: str, **options: Any) -> Any:
        seg = encode_segment(video_id, "video_id")
        return await send_json_async(
            self,
            method="GET",
            path=f"/videos/{seg}",
            operation_id="getVideo",
            tag="Videos",
            options=options,
        )

    def content(self, video_id: str, **options: Any) -> bytes:
        seg = encode_segment(video_id, "video_id")
        return send_bytes(
            self,
            method="GET",
            path=f"/videos/{seg}/content",
            operation_id="getVideoContent",
            tag="Videos",
            options=options,
        )

    async def content_async(self, video_id: str, **options: Any) -> bytes:
        seg = encode_segment(video_id, "video_id")
        return await send_bytes_async(
            self,
            method="GET",
            path=f"/videos/{seg}/content",
            operation_id="getVideoContent",
            tag="Videos",
            options=options,
        )

    def list_models(self, **kwargs: Any) -> Any:
        extra, options = split_options(kwargs)
        if extra:
            raise ValueError(messages.MODEL_LIST_NO_QUERY)
        return send_json(
            self,
            method="GET",
            path="/videos/models",
            operation_id="listVideoModels",
            tag="Videos",
            options=options,
        )

    async def list_models_async(self, **kwargs: Any) -> Any:
        extra, options = split_options(kwargs)
        if extra:
            raise ValueError(messages.MODEL_LIST_NO_QUERY)
        return await send_json_async(
            self,
            method="GET",
            path="/videos/models",
            operation_id="listVideoModels",
            tag="Videos",
            options=options,
        )

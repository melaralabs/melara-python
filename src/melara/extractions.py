import base64
import binascii
from typing import Any, Dict, Mapping, Optional, Tuple

from melara._rest import (
    is_iso_date,
    normalize_provider_in_body,
    require_non_empty_str,
    send_json,
    send_json_async,
    split_options,
)
from melara.basesdk import BaseSDK
from melara.locales import en as messages
from melara.types import BaseModel

_ALLOWED_FORMATS = frozenset({"png", "jpg", "jpeg", "webp", "pdf"})
_ALLOWED_ASSET_KEYS = frozenset({"format", "data_base64", "type"})
_MAX_FIELDS = 128
_MAX_STATE_CHARS = 512000
_MAX_ASSETS = 8
_MAX_ASSET_BYTES = 4 * 1024 * 1024
_MAX_TOTAL_ASSET_BYTES = 8 * 1024 * 1024


def _validate_assets(assets: Any) -> Dict[str, Any]:
    if not isinstance(assets, Mapping) or len(assets) > _MAX_ASSETS:
        raise ValueError(messages.EXTRACTIONS_ASSETS_LIMIT)
    total = 0
    cleaned: Dict[str, Any] = {}
    for name, spec in assets.items():
        if not isinstance(name, str) or not isinstance(spec, Mapping):
            raise ValueError(messages.EXTRACTIONS_ASSET_INVALID.format(name=name))
        if not set(spec.keys()).issubset(_ALLOWED_ASSET_KEYS) or "data_base64" not in spec:
            raise ValueError(messages.EXTRACTIONS_ASSET_INVALID.format(name=name))
        fmt = spec.get("format")
        if isinstance(fmt, str) and "/" in fmt:
            fmt = fmt.rsplit("/", 1)[-1]
        raw = spec.get("data_base64")
        if (
            not isinstance(fmt, str)
            or fmt.lower() not in _ALLOWED_FORMATS
            or not isinstance(raw, str)
            or not raw
            or raw.lower().startswith("data:")
            or any(ch.isspace() for ch in raw)
        ):
            raise ValueError(messages.EXTRACTIONS_ASSET_INVALID.format(name=name))
        try:
            decoded = base64.b64decode(raw, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise ValueError(messages.EXTRACTIONS_ASSET_INVALID.format(name=name)) from exc
        if not decoded:
            raise ValueError(messages.EXTRACTIONS_ASSET_INVALID.format(name=name))
        if len(decoded) > _MAX_ASSET_BYTES:
            raise ValueError(messages.EXTRACTIONS_ASSET_TOO_LARGE)
        total += len(decoded)
        if total > _MAX_TOTAL_ASSET_BYTES:
            raise ValueError(messages.EXTRACTIONS_ASSET_TOO_LARGE)
        cleaned[name] = dict(spec)
    return cleaned


def _prepare(
    model: str,
    fields: Mapping[str, Any],
    state: Optional[str],
    assets: Optional[Mapping[str, Any]],
    reference_date: Optional[str],
    kwargs: Mapping[str, Any],
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    extra, options = split_options(kwargs)
    if "questions" in extra:
        raise ValueError(messages.EXTRACTIONS_QUESTIONS_FORBIDDEN)
    require_non_empty_str(model, "model")
    if not isinstance(fields, Mapping) or not fields or len(fields) > _MAX_FIELDS:
        raise ValueError(messages.EXTRACTIONS_FIELDS_INVALID)
    has_state = isinstance(state, str) and bool(state.strip())
    if isinstance(state, str) and state.strip() and len(state) > _MAX_STATE_CHARS:
        raise ValueError(messages.INVALID_VALUE.format(name="state"))
    if not has_state and not assets:
        raise ValueError(messages.EXTRACTIONS_INPUT_REQUIRED)
    if reference_date is not None and not is_iso_date(reference_date):
        raise ValueError(messages.EXTRACTIONS_REFERENCE_DATE_INVALID)

    body: Dict[str, Any] = {**extra, "model": model, "fields": dict(fields)}
    if "provider" in body:
        body = normalize_provider_in_body(body)
    if state is not None:
        body["state"] = state
    if assets is not None:
        body["assets"] = _validate_assets(assets)
    if reference_date is not None:
        body["reference_date"] = reference_date
    return body, options


class Extractions(BaseSDK):
    def create(
        self,
        *,
        model: str,
        fields: Mapping[str, Any],
        state: Optional[str] = None,
        assets: Optional[Mapping[str, Any]] = None,
        reference_date: Optional[str] = None,
        **kwargs: Any,
    ) -> Any:
        body, options = _prepare(model, fields, state, assets, reference_date, kwargs)
        return send_json(
            self,
            method="POST",
            path="/extractions",
            operation_id="createExtraction",
            tag="Extractions",
            json_body=body,
            options=options,
        )

    async def create_async(
        self,
        *,
        model: str,
        fields: Mapping[str, Any],
        state: Optional[str] = None,
        assets: Optional[Mapping[str, Any]] = None,
        reference_date: Optional[str] = None,
        **kwargs: Any,
    ) -> Any:
        body, options = _prepare(model, fields, state, assets, reference_date, kwargs)
        return await send_json_async(
            self,
            method="POST",
            path="/extractions",
            operation_id="createExtraction",
            tag="Extractions",
            json_body=body,
            options=options,
        )

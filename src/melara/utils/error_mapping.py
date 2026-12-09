import json
from typing import Any, Dict, Optional, Tuple, Type

import httpx
from pydantic import ValidationError

from melara import errors
from melara.locales import en as messages


def _error_pair_by_code(code: Any) -> Optional[Tuple[Type[Any], Type[Any]]]:
    if code in ("invalid_request", 400, "400"):
        return (errors.BadRequestResponseError, errors.BadRequestResponseErrorData)
    if code in ("unauthorized", 401, "401"):
        return (errors.UnauthorizedResponseError, errors.UnauthorizedResponseErrorData)
    if code in ("no_credits", "credits_exhausted", 402, "402"):
        return (errors.PaymentRequiredResponseError, errors.PaymentRequiredResponseErrorData)
    if code in ("files_disabled", "route_not_allowed", "guardrail_blocked", "forbidden", 403, "403"):
        return (errors.ForbiddenResponseError, errors.ForbiddenResponseErrorData)
    if code in ("not_found", 404, "404"):
        return (errors.NotFoundResponseError, errors.NotFoundResponseErrorData)
    if code in ("request_timeout", "timeout", 408, "408"):
        return (errors.RequestTimeoutResponseError, errors.RequestTimeoutResponseErrorData)
    if code in ("payload_too_large", 413, "413"):
        return (errors.PayloadTooLargeResponseError, errors.PayloadTooLargeResponseErrorData)
    if code in ("unprocessable_entity", 422, "422"):
        return (errors.UnprocessableEntityResponseError, errors.UnprocessableEntityResponseErrorData)
    if code in ("rate_limit_exceeded", 429, "429"):
        return (errors.TooManyRequestsResponseError, errors.TooManyRequestsResponseErrorData)
    if code in ("internal_server_error", 500, "500"):
        return (errors.InternalServerResponseError, errors.InternalServerResponseErrorData)
    if code in ("bad_gateway", 502, "502"):
        return (errors.BadGatewayResponseError, errors.BadGatewayResponseErrorData)
    if code in ("service_unavailable", 503, "503"):
        return (errors.ServiceUnavailableResponseError, errors.ServiceUnavailableResponseErrorData)
    if code in ("gateway_timeout", 504, "504"):
        return (errors.GatewayTimeoutResponseError, errors.GatewayTimeoutResponseErrorData)
    if code in ("edge_network_timeout", 524, "524"):
        return (errors.EdgeNetworkTimeoutResponseError, errors.EdgeNetworkTimeoutResponseErrorData)
    if code in ("provider_overloaded", "overloaded", 529, "529"):
        return (errors.ProviderOverloadedResponseError, errors.ProviderOverloadedResponseErrorData)
    return None


def unwrap_error_holder(payload: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(payload, dict):
        return None
    if isinstance(payload.get("error"), dict):
        return payload
    detail = payload.get("detail")
    if isinstance(detail, dict) and isinstance(detail.get("error"), dict):
        return detail
    return None


def build_inline_stream_error(
    error_holder: Dict[str, Any],
    response: httpx.Response,
    body: str,
) -> errors.MelaraError:
    code = error_holder["error"].get("code")
    pair = _error_pair_by_code(code)
    if pair is not None:
        err_cls, data_cls = pair
        try:
            validated = data_cls.model_validate(error_holder)
            return err_cls(validated, response, body=body)
        except ValidationError:
            pass
    return errors.MelaraError(str(code or response.status_code), response, body=body)


def build_http_status_error(response: httpx.Response, body: Optional[str] = None) -> errors.MelaraError:
    text = response.text if body is None else body
    try:
        parsed = json.loads(text) if text else None
    except ValueError:
        parsed = None
    holder = unwrap_error_holder(parsed)
    if holder is not None:
        code = holder["error"].get("code")
        pair = _error_pair_by_code(response.status_code) or _error_pair_by_code(code)
        if pair is not None:
            err_cls, data_cls = pair
            try:
                validated = data_cls.model_validate(holder)
                return err_cls(validated, response, body=text)
            except ValidationError:
                pass
    return errors.MelaraDefaultError(messages.API_ERROR_OCCURRED, response, text)

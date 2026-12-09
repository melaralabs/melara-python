from typing import Any, Optional, Type, TypeVar, overload

import httpx

from .serializers import unmarshal_json
from melara.locales import en as messages
from melara import errors

T = TypeVar("T")


@overload
def unmarshal_json_response(
    typ: Type[T], http_res: httpx.Response, body: Optional[str] = None
) -> T: ...


@overload
def unmarshal_json_response(
    typ: Any, http_res: httpx.Response, body: Optional[str] = None
) -> Any: ...


def unmarshal_json_response(
    typ: Any, http_res: httpx.Response, body: Optional[str] = None
) -> Any:
    if body is None:
        body = http_res.text
    try:
        return unmarshal_json(body, typ)
    except Exception as e:
        raise errors.ResponseValidationError(
            messages.RESPONSE_VALIDATION_FAILED,
            http_res,
            e,
            body,
        ) from e

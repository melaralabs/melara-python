from .melaraerror import MelaraError
from typing import Any, TYPE_CHECKING

from melara.utils.dynamic_imports import lazy_getattr, lazy_dir

if TYPE_CHECKING:
    from .badgatewayresponse_error import (
        BadGatewayResponseError,
        BadGatewayResponseErrorData,
    )
    from .badrequestresponse_error import (
        BadRequestResponseError,
        BadRequestResponseErrorData,
    )
    from .edgenetworktimeoutresponse_error import (
        EdgeNetworkTimeoutResponseError,
        EdgeNetworkTimeoutResponseErrorData,
    )
    from .forbiddenresponse_error import (
        ForbiddenResponseError,
        ForbiddenResponseErrorData,
    )
    from .gatewaytimeoutresponse_error import (
        GatewayTimeoutResponseError,
        GatewayTimeoutResponseErrorData,
    )
    from .internalserverresponse_error import (
        InternalServerResponseError,
        InternalServerResponseErrorData,
    )
    from .no_response_error import NoResponseError
    from .notfoundresponse_error import NotFoundResponseError, NotFoundResponseErrorData
    from .melaradefaulterror import MelaraDefaultError
    from .payloadtoolargeresponse_error import (
        PayloadTooLargeResponseError,
        PayloadTooLargeResponseErrorData,
    )
    from .paymentrequiredresponse_error import (
        PaymentRequiredResponseError,
        PaymentRequiredResponseErrorData,
    )
    from .provideroverloadedresponse_error import (
        ProviderOverloadedResponseError,
        ProviderOverloadedResponseErrorData,
    )
    from .requesttimeoutresponse_error import (
        RequestTimeoutResponseError,
        RequestTimeoutResponseErrorData,
    )
    from .responsevalidationerror import ResponseValidationError
    from .serviceunavailableresponse_error import (
        ServiceUnavailableResponseError,
        ServiceUnavailableResponseErrorData,
    )
    from .toomanyrequestsresponse_error import (
        TooManyRequestsResponseError,
        TooManyRequestsResponseErrorData,
    )
    from .unauthorizedresponse_error import (
        UnauthorizedResponseError,
        UnauthorizedResponseErrorData,
    )
    from .unprocessableentityresponse_error import (
        UnprocessableEntityResponseError,
        UnprocessableEntityResponseErrorData,
    )

__all__ = [
    "BadGatewayResponseError",
    "BadGatewayResponseErrorData",
    "BadRequestResponseError",
    "BadRequestResponseErrorData",
    "EdgeNetworkTimeoutResponseError",
    "EdgeNetworkTimeoutResponseErrorData",
    "ForbiddenResponseError",
    "ForbiddenResponseErrorData",
    "GatewayTimeoutResponseError",
    "GatewayTimeoutResponseErrorData",
    "InternalServerResponseError",
    "InternalServerResponseErrorData",
    "NoResponseError",
    "NotFoundResponseError",
    "NotFoundResponseErrorData",
    "MelaraDefaultError",
    "PayloadTooLargeResponseError",
    "PayloadTooLargeResponseErrorData",
    "PaymentRequiredResponseError",
    "PaymentRequiredResponseErrorData",
    "ProviderOverloadedResponseError",
    "ProviderOverloadedResponseErrorData",
    "RequestTimeoutResponseError",
    "RequestTimeoutResponseErrorData",
    "ResponseValidationError",
    "ServiceUnavailableResponseError",
    "ServiceUnavailableResponseErrorData",
    "TooManyRequestsResponseError",
    "TooManyRequestsResponseErrorData",
    "UnauthorizedResponseError",
    "UnauthorizedResponseErrorData",
    "UnprocessableEntityResponseError",
    "UnprocessableEntityResponseErrorData"
]

_dynamic_imports: dict[str, str] = {
    "BadGatewayResponseError": ".badgatewayresponse_error",
    "BadGatewayResponseErrorData": ".badgatewayresponse_error",
    "BadRequestResponseError": ".badrequestresponse_error",
    "BadRequestResponseErrorData": ".badrequestresponse_error",
    "EdgeNetworkTimeoutResponseError": ".edgenetworktimeoutresponse_error",
    "EdgeNetworkTimeoutResponseErrorData": ".edgenetworktimeoutresponse_error",
    "ForbiddenResponseError": ".forbiddenresponse_error",
    "ForbiddenResponseErrorData": ".forbiddenresponse_error",
    "GatewayTimeoutResponseError": ".gatewaytimeoutresponse_error",
    "GatewayTimeoutResponseErrorData": ".gatewaytimeoutresponse_error",
    "InternalServerResponseError": ".internalserverresponse_error",
    "InternalServerResponseErrorData": ".internalserverresponse_error",
    "NoResponseError": ".no_response_error",
    "NotFoundResponseError": ".notfoundresponse_error",
    "NotFoundResponseErrorData": ".notfoundresponse_error",
    "MelaraDefaultError": ".melaradefaulterror",
    "PayloadTooLargeResponseError": ".payloadtoolargeresponse_error",
    "PayloadTooLargeResponseErrorData": ".payloadtoolargeresponse_error",
    "PaymentRequiredResponseError": ".paymentrequiredresponse_error",
    "PaymentRequiredResponseErrorData": ".paymentrequiredresponse_error",
    "ProviderOverloadedResponseError": ".provideroverloadedresponse_error",
    "ProviderOverloadedResponseErrorData": ".provideroverloadedresponse_error",
    "RequestTimeoutResponseError": ".requesttimeoutresponse_error",
    "RequestTimeoutResponseErrorData": ".requesttimeoutresponse_error",
    "ResponseValidationError": ".responsevalidationerror",
    "ServiceUnavailableResponseError": ".serviceunavailableresponse_error",
    "ServiceUnavailableResponseErrorData": ".serviceunavailableresponse_error",
    "TooManyRequestsResponseError": ".toomanyrequestsresponse_error",
    "TooManyRequestsResponseErrorData": ".toomanyrequestsresponse_error",
    "UnauthorizedResponseError": ".unauthorizedresponse_error",
    "UnauthorizedResponseErrorData": ".unauthorizedresponse_error",
    "UnprocessableEntityResponseError": ".unprocessableentityresponse_error",
    "UnprocessableEntityResponseErrorData": ".unprocessableentityresponse_error"
}


def __getattr__(attr_name: str) -> Any:
    return lazy_getattr(
        attr_name, package=__package__, dynamic_imports=_dynamic_imports
    )


def __dir__():
    return lazy_dir(dynamic_imports=_dynamic_imports)

from .sdkconfiguration import SDKConfiguration
import httpx
from melara.locales import en as messages
from melara import components, errors, utils
from melara._hooks import (
    AfterErrorContext,
    AfterSuccessContext,
    BeforeRequestContext,
    HookContext,
)
from melara.utils import (
    RetryConfig,
    SerializedRequestBody,
    get_body_content,
    run_sync_in_thread,
)
from melara.utils.retries import prepare_request_replay
from typing import Callable, Dict, List, Mapping, Optional, Tuple
from urllib.parse import parse_qs, urlparse


def _redact_headers(headers: httpx.Headers) -> Dict[str, str]:
    redacted: Dict[str, str] = {}
    for key, value in headers.items():
        if key.lower() in (
            "authorization",
            "proxy-authorization",
            "cookie",
            "set-cookie",
            "x-api-key",
            "api-key",
        ):
            redacted[key] = "[secure]"
        else:
            redacted[key] = value
    return redacted


class BaseSDK:
    sdk_configuration: SDKConfiguration
    parent_ref: Optional[object] = None
    """
    Reference to the root SDK instance, if any. This will prevent it from
    being garbage collected while there are active streams.
    """

    def __init__(
        self,
        sdk_config: SDKConfiguration,
        parent_ref: Optional[object] = None,
    ) -> None:
        self.sdk_configuration = sdk_config
        self.parent_ref = parent_ref

    def _get_url(self, base_url, url_variables):
        sdk_url, sdk_variables = self.sdk_configuration.get_server_details()

        if base_url is None:
            base_url = sdk_url

        if url_variables is None:
            url_variables = sdk_variables

        return utils.template_url(base_url, url_variables)

    def _build_request_async(
        self,
        method,
        path,
        base_url,
        url_variables,
        request,
        request_body_required,
        request_has_path_params,
        request_has_query_params,
        user_agent_header,
        accept_header_value,
        _globals=None,
        security=None,
        timeout_ms: Optional[int] = None,
        get_serialized_body: Optional[
            Callable[[], Optional[SerializedRequestBody]]
        ] = None,
        url_override: Optional[str] = None,
        http_headers: Optional[Mapping[str, str]] = None,
        allow_empty_value: Optional[List[str]] = None,
        allowed_fields: Optional[List[str]] = None,
    ) -> httpx.Request:
        client = self.sdk_configuration.async_client
        return self._build_request_with_client(
            client,
            method,
            path,
            base_url,
            url_variables,
            request,
            request_body_required,
            request_has_path_params,
            request_has_query_params,
            user_agent_header,
            accept_header_value,
            _globals,
            security,
            timeout_ms,
            get_serialized_body,
            url_override,
            http_headers,
            allow_empty_value,
            allowed_fields,
        )

    def _build_request(
        self,
        method,
        path,
        base_url,
        url_variables,
        request,
        request_body_required,
        request_has_path_params,
        request_has_query_params,
        user_agent_header,
        accept_header_value,
        _globals=None,
        security=None,
        timeout_ms: Optional[int] = None,
        get_serialized_body: Optional[
            Callable[[], Optional[SerializedRequestBody]]
        ] = None,
        url_override: Optional[str] = None,
        http_headers: Optional[Mapping[str, str]] = None,
        allow_empty_value: Optional[List[str]] = None,
        allowed_fields: Optional[List[str]] = None,
    ) -> httpx.Request:
        client = self.sdk_configuration.client
        return self._build_request_with_client(
            client,
            method,
            path,
            base_url,
            url_variables,
            request,
            request_body_required,
            request_has_path_params,
            request_has_query_params,
            user_agent_header,
            accept_header_value,
            _globals,
            security,
            timeout_ms,
            get_serialized_body,
            url_override,
            http_headers,
            allow_empty_value,
            allowed_fields,
        )

    def _build_request_with_client(
        self,
        client,
        method,
        path,
        base_url,
        url_variables,
        request,
        request_body_required,
        request_has_path_params,
        request_has_query_params,
        user_agent_header,
        accept_header_value,
        _globals=None,
        security=None,
        timeout_ms: Optional[int] = None,
        get_serialized_body: Optional[
            Callable[[], Optional[SerializedRequestBody]]
        ] = None,
        url_override: Optional[str] = None,
        http_headers: Optional[Mapping[str, str]] = None,
        allow_empty_value: Optional[List[str]] = None,
        allowed_fields: Optional[List[str]] = None,
    ) -> httpx.Request:
        query_params = {}

        url = url_override
        if url is None:
            url = utils.generate_url(
                self._get_url(base_url, url_variables),
                path,
                request if request_has_path_params else None,
                _globals if request_has_path_params else None,
            )

            query_params = utils.get_query_params(
                request if request_has_query_params else None,
                _globals if request_has_query_params else None,
                allow_empty_value,
            )
        else:
            # Pick up the query parameter from the override so they can be
            # preserved when building the request later on (necessary as of
            # httpx 0.28).
            parsed_override = urlparse(str(url_override))
            query_params = parse_qs(parsed_override.query, keep_blank_values=True)

        headers = utils.get_headers(request, _globals)
        headers["Accept"] = accept_header_value
        headers[user_agent_header] = self.sdk_configuration.user_agent

        if security is not None:
            if callable(security):
                security = security()
        security = utils.get_security_from_env(security, components.Security)
        if security is not None:
            security_headers, security_query_params = utils.get_security(
                security, allowed_fields
            )
            headers = {**headers, **security_headers}
            query_params = {**query_params, **security_query_params}

        serialized_request_body = SerializedRequestBody()
        if get_serialized_body is not None:
            rb = get_serialized_body()
            if request_body_required and rb is None:
                raise ValueError(messages.REQUEST_BODY_IS_REQUIRED)

            if rb is not None:
                serialized_request_body = rb

        if (
            serialized_request_body.media_type is not None
            and serialized_request_body.media_type
            not in (
                "multipart/form-data",
                "multipart/mixed",
            )
        ):
            headers["content-type"] = serialized_request_body.media_type

        # Normalize attribution at the shared sync and async request boundary.
        attribution = {
            "http-referer": "X-Melara-App-Url",
            "x-title": "X-Melara-App-Name",
        }
        request_headers = httpx.Headers(headers)
        if http_headers is not None:
            explicit_headers = {header.lower() for header in http_headers}
            for header, value in http_headers.items():
                canonical = attribution.get(header.lower())
                if canonical is not None and canonical.lower() in explicit_headers:
                    continue
                request_headers[canonical or header] = value

        timeout = timeout_ms / 1000 if timeout_ms is not None else None

        return client.build_request(
            method,
            url,
            params=query_params,
            content=serialized_request_body.content,
            data=serialized_request_body.data,
            files=serialized_request_body.files,
            headers=request_headers,
            timeout=timeout if timeout is not None else httpx.USE_CLIENT_DEFAULT,
        )

    def do_request(
        self,
        hook_ctx: HookContext,
        request: httpx.Request,
        is_error_status_code: Callable[[int], bool],
        stream: bool = False,
        retry_config: Optional[Tuple[RetryConfig, List[str]]] = None,
    ) -> httpx.Response:
        client = self.sdk_configuration.client
        logger = self.sdk_configuration.debug_logger

        hooks = self.sdk_configuration.__dict__["_hooks"]

        replay_req: Optional[httpx.Request] = None
        replay_ok = False
        replay_rewind: Callable[[], None] = lambda: None

        def do():
            nonlocal replay_req, replay_ok, replay_rewind
            http_res = None
            try:
                req = hooks.before_request(BeforeRequestContext(hook_ctx), request)
                if req is not replay_req:
                    replay_ok, replay_rewind = prepare_request_replay(req)
                    replay_req = req
                else:
                    replay_rewind()
                if "timeout" in request.extensions and "timeout" not in req.extensions:
                    req.extensions["timeout"] = request.extensions["timeout"]
                logger.debug(
                    messages.REQUEST_METHOD_S_URL_S_HEADERS_S_BODY_S,
                    req.method,
                    req.url,
                    _redact_headers(req.headers),
                    get_body_content(req),
                )

                if client is None:
                    raise ValueError(messages.CLIENT_IS_REQUIRED)

                http_res = client.send(req, stream=stream)
            except Exception as e:
                _, e = hooks.after_error(AfterErrorContext(hook_ctx), None, e)
                if e is not None:
                    logger.debug(messages.REQUEST_EXCEPTION, exc_info=True)
                    raise e

            if http_res is None:
                logger.debug(messages.RAISING_NO_RESPONSE_SDK_ERROR)
                raise errors.NoResponseError(messages.NO_RESPONSE_RECEIVED)

            logger.debug(
                messages.RESPONSE_STATUS_CODE_S_URL_S_HEADERS_S_BODY,
                http_res.status_code,
                http_res.url,
                _redact_headers(http_res.headers),
                messages.STREAMING_RESPONSE if stream else http_res.text,
            )

            return http_res

        if retry_config is not None:
            http_res = utils.retry(
                do,
                utils.Retries(retry_config[0], retry_config[1]),
                should_retry=lambda: replay_ok,
            )
        else:
            http_res = do()

        if is_error_status_code(http_res.status_code):
            result, err = hooks.after_error(AfterErrorContext(hook_ctx), http_res, None)
            if err is not None:
                logger.debug(messages.REQUEST_EXCEPTION, exc_info=True)
                raise err
            if result is not None:
                http_res = result
            else:
                logger.debug(messages.RAISING_UNEXPECTED_SDK_ERROR)
                raise errors.MelaraDefaultError(
                    messages.UNEXPECTED_ERROR_OCCURRED, http_res
                )
        else:
            http_res = hooks.after_success(AfterSuccessContext(hook_ctx), http_res)

        return http_res

    async def do_request_async(
        self,
        hook_ctx: HookContext,
        request: httpx.Request,
        is_error_status_code: Callable[[int], bool],
        stream: bool = False,
        retry_config: Optional[Tuple[RetryConfig, List[str]]] = None,
    ) -> httpx.Response:
        client = self.sdk_configuration.async_client
        logger = self.sdk_configuration.debug_logger

        hooks = self.sdk_configuration.__dict__["_hooks"]

        replay_req: Optional[httpx.Request] = None
        replay_ok = False
        replay_rewind: Callable[[], None] = lambda: None

        async def do():
            nonlocal replay_req, replay_ok, replay_rewind
            http_res = None
            try:
                req = await run_sync_in_thread(
                    hooks.before_request, BeforeRequestContext(hook_ctx), request
                )
                if req is not replay_req:
                    replay_ok, replay_rewind = prepare_request_replay(req)
                    replay_req = req
                else:
                    replay_rewind()

                if "timeout" in request.extensions and "timeout" not in req.extensions:
                    req.extensions["timeout"] = request.extensions["timeout"]
                logger.debug(
                    messages.REQUEST_METHOD_S_URL_S_HEADERS_S_BODY_S,
                    req.method,
                    req.url,
                    _redact_headers(req.headers),
                    get_body_content(req),
                )

                if client is None:
                    raise ValueError(messages.CLIENT_IS_REQUIRED)

                http_res = await client.send(req, stream=stream)
            except Exception as e:
                _, e = await run_sync_in_thread(
                    hooks.after_error, AfterErrorContext(hook_ctx), None, e
                )

                if e is not None:
                    logger.debug(messages.REQUEST_EXCEPTION, exc_info=True)
                    raise e

            if http_res is None:
                logger.debug(messages.RAISING_NO_RESPONSE_SDK_ERROR)
                raise errors.NoResponseError(messages.NO_RESPONSE_RECEIVED)

            logger.debug(
                messages.RESPONSE_STATUS_CODE_S_URL_S_HEADERS_S_BODY,
                http_res.status_code,
                http_res.url,
                _redact_headers(http_res.headers),
                messages.STREAMING_RESPONSE if stream else http_res.text,
            )

            return http_res

        if retry_config is not None:
            http_res = await utils.retry_async(
                do,
                utils.Retries(retry_config[0], retry_config[1]),
                should_retry=lambda: replay_ok,
            )
        else:
            http_res = await do()

        if is_error_status_code(http_res.status_code):
            result, err = await run_sync_in_thread(
                hooks.after_error, AfterErrorContext(hook_ctx), http_res, None
            )

            if err is not None:
                logger.debug(messages.REQUEST_EXCEPTION, exc_info=True)
                raise err
            if result is not None:
                http_res = result
            else:
                logger.debug(messages.RAISING_UNEXPECTED_SDK_ERROR)
                raise errors.MelaraDefaultError(
                    messages.UNEXPECTED_ERROR_OCCURRED, http_res
                )
        else:
            http_res = await run_sync_in_thread(
                hooks.after_success, AfterSuccessContext(hook_ctx), http_res
            )

        return http_res

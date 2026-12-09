from melara.locales import en as messages
from .basesdk import BaseSDK
from melara import components, errors, operations, utils
from melara._hooks import HookContext
from melara.types import OptionalNullable, UNSET
from melara.utils import get_security_from_env
from melara.utils.error_mapping import build_http_status_error
from melara.utils.unmarshal_json_response import unmarshal_json_response
from typing import Any, Mapping, Optional


class Models(BaseSDK):
    r"""Model information endpoints"""



    def list(
        self,
        *,
        app_url: Optional[str] = None,
        app_name: Optional[str] = None,
        include_metadata: Optional[bool] = None,
        retries: OptionalNullable[utils.RetryConfig] = UNSET,
        server_url: Optional[str] = None,
        timeout_ms: Optional[int] = None,
        http_headers: Optional[Mapping[str, str]] = None,
    ) -> Optional[operations.GetModelsResponse]:
        r"""List all models and their properties

        :param app_url: The app URL sent with request attribution.

        :param app_name: The app name sent with request attribution.
        :param retries: Override the default retry configuration for this method
        :param server_url: Override the default server URL for this method
        :param timeout_ms: Override the default request timeout configuration for this method in milliseconds
        :param http_headers: Additional headers to set or replace on requests.
        """
        base_url = None
        url_variables = None
        if timeout_ms is None:
            timeout_ms = self.sdk_configuration.timeout_ms

        if server_url is not None:
            base_url = server_url
        else:
            base_url = self._get_url(base_url, url_variables)

        request = operations.GetModelsRequest(
            app_url=app_url,
            app_name=app_name,
            include_metadata=include_metadata,
        )

        req = self._build_request(
            method="GET",
            path="/models",
            base_url=base_url,
            url_variables=url_variables,
            request=request,
            request_body_required=False,
            request_has_path_params=False,
            request_has_query_params=include_metadata is not None,
            user_agent_header="user-agent",
            accept_header_value="application/json",
            http_headers=http_headers,
            _globals=operations.GetModelsGlobals(
                app_url=self.sdk_configuration.globals.app_url,
                app_name=self.sdk_configuration.globals.app_name,
                
            ),
            security=self.sdk_configuration.security,
            allow_empty_value=None,
            timeout_ms=timeout_ms,
        )

        if retries == UNSET:
            if self.sdk_configuration.retry_config is not UNSET:
                retries = self.sdk_configuration.retry_config
            else:
                retries = utils.DEFAULT_RETRY_CONFIG

        retry_config = None
        if isinstance(retries, utils.RetryConfig):
            retry_config = (retries, utils.RETRY_STATUS_CODES)

        http_res = self.do_request(
            hook_ctx=HookContext(
                config=self.sdk_configuration,
                base_url=base_url or "",
                operation_id="getModels",
                oauth2_scopes=None,
                security_source=get_security_from_env(
                    self.sdk_configuration.security, components.Security
                ),
                tags=["Models"],
                extensions=None,
            ),
            request=req,
            is_error_status_code=lambda c: utils.match_status_codes(["4XX", "5XX"], c),
            retry_config=retry_config,
        )

        def next_func() -> Optional[operations.GetModelsResponse]:
            return None




        response_data: Any = None
        if utils.match_response(http_res, "200", "application/json"):
            return operations.GetModelsResponse(
                result=unmarshal_json_response(components.ModelsListResponse, http_res),
                next=next_func,
            )
        if utils.match_response(http_res, "400", "application/json"):
            response_data = unmarshal_json_response(
                errors.BadRequestResponseErrorData, http_res
            )
            raise errors.BadRequestResponseError(response_data, http_res)
        if utils.match_response(http_res, "403", "application/json"):
            response_data = unmarshal_json_response(
                errors.ForbiddenResponseErrorData, http_res
            )
            raise errors.ForbiddenResponseError(response_data, http_res)
        if utils.match_response(http_res, "500", "application/json"):
            response_data = unmarshal_json_response(
                errors.InternalServerResponseErrorData, http_res
            )
            raise errors.InternalServerResponseError(response_data, http_res)
        if utils.match_response(http_res, "4XX", "*"):
            http_res_text = utils.stream_to_text(http_res)
            raise build_http_status_error(http_res, http_res_text)
        if utils.match_response(http_res, "5XX", "*"):
            http_res_text = utils.stream_to_text(http_res)
            raise build_http_status_error(http_res, http_res_text)

        raise errors.MelaraDefaultError(messages.UNEXPECTED_RESPONSE_RECEIVED, http_res)

    async def list_async(
        self,
        *,
        app_url: Optional[str] = None,
        app_name: Optional[str] = None,
        include_metadata: Optional[bool] = None,
        retries: OptionalNullable[utils.RetryConfig] = UNSET,
        server_url: Optional[str] = None,
        timeout_ms: Optional[int] = None,
        http_headers: Optional[Mapping[str, str]] = None,
    ) -> Optional[operations.GetModelsResponse]:
        r"""List all models and their properties

        :param app_url: The app URL sent with request attribution.

        :param app_name: The app name sent with request attribution.
        :param retries: Override the default retry configuration for this method
        :param server_url: Override the default server URL for this method
        :param timeout_ms: Override the default request timeout configuration for this method in milliseconds
        :param http_headers: Additional headers to set or replace on requests.
        """
        base_url = None
        url_variables = None
        if timeout_ms is None:
            timeout_ms = self.sdk_configuration.timeout_ms

        if server_url is not None:
            base_url = server_url
        else:
            base_url = self._get_url(base_url, url_variables)

        request = operations.GetModelsRequest(
            app_url=app_url,
            app_name=app_name,
            include_metadata=include_metadata,
        )

        req = self._build_request_async(
            method="GET",
            path="/models",
            base_url=base_url,
            url_variables=url_variables,
            request=request,
            request_body_required=False,
            request_has_path_params=False,
            request_has_query_params=include_metadata is not None,
            user_agent_header="user-agent",
            accept_header_value="application/json",
            http_headers=http_headers,
            _globals=operations.GetModelsGlobals(
                app_url=self.sdk_configuration.globals.app_url,
                app_name=self.sdk_configuration.globals.app_name,
                
            ),
            security=self.sdk_configuration.security,
            allow_empty_value=None,
            timeout_ms=timeout_ms,
        )

        if retries == UNSET:
            if self.sdk_configuration.retry_config is not UNSET:
                retries = self.sdk_configuration.retry_config
            else:
                retries = utils.DEFAULT_RETRY_CONFIG

        retry_config = None
        if isinstance(retries, utils.RetryConfig):
            retry_config = (retries, utils.RETRY_STATUS_CODES)

        http_res = await self.do_request_async(
            hook_ctx=HookContext(
                config=self.sdk_configuration,
                base_url=base_url or "",
                operation_id="getModels",
                oauth2_scopes=None,
                security_source=get_security_from_env(
                    self.sdk_configuration.security, components.Security
                ),
                tags=["Models"],
                extensions=None,
            ),
            request=req,
            is_error_status_code=lambda c: utils.match_status_codes(["4XX", "5XX"], c),
            retry_config=retry_config,
        )

        async def next_func() -> Optional[operations.GetModelsResponse]:
            return None





        response_data: Any = None
        if utils.match_response(http_res, "200", "application/json"):
            return operations.GetModelsResponse(
                result=unmarshal_json_response(components.ModelsListResponse, http_res),
                next=next_func,
            )
        if utils.match_response(http_res, "400", "application/json"):
            response_data = unmarshal_json_response(
                errors.BadRequestResponseErrorData, http_res
            )
            raise errors.BadRequestResponseError(response_data, http_res)
        if utils.match_response(http_res, "403", "application/json"):
            response_data = unmarshal_json_response(
                errors.ForbiddenResponseErrorData, http_res
            )
            raise errors.ForbiddenResponseError(response_data, http_res)
        if utils.match_response(http_res, "500", "application/json"):
            response_data = unmarshal_json_response(
                errors.InternalServerResponseErrorData, http_res
            )
            raise errors.InternalServerResponseError(response_data, http_res)
        if utils.match_response(http_res, "4XX", "*"):
            http_res_text = await utils.stream_to_text_async(http_res)
            raise build_http_status_error(http_res, http_res_text)
        if utils.match_response(http_res, "5XX", "*"):
            http_res_text = await utils.stream_to_text_async(http_res)
            raise build_http_status_error(http_res, http_res_text)

        raise errors.MelaraDefaultError(messages.UNEXPECTED_RESPONSE_RECEIVED, http_res)




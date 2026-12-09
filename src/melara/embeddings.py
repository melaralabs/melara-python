from .basesdk import BaseSDK
from enum import Enum
from melara.locales import en as messages
from melara import components, errors, operations, utils
from melara._hooks import HookContext
from melara.types import OptionalNullable, UNSET
from melara.utils import get_security_from_env
from melara.utils.unmarshal_json_response import unmarshal_json_response
from typing import Any, List, Mapping, Optional, Union


class GenerateAcceptEnum(str, Enum):
    APPLICATION_JSON = "application/json"
    TEXT_EVENT_STREAM = "text/event-stream"


class Embeddings(BaseSDK):
    r"""Text embedding endpoints"""

    def generate(
        self,
        *,
        input: Union[operations.InputUnion, operations.InputUnionTypedDict],
        model: str,
        app_url: Optional[str] = None,
        app_name: Optional[str] = None,
        
        dimensions: Optional[int] = None,
        encoding_format: Optional[operations.EncodingFormat] = None,
        input_type: Optional[str] = None,
        provider: OptionalNullable[
            Union[
                components.ProviderPreferences, components.ProviderPreferencesTypedDict
            ]
        ] = UNSET,
        session_id: Optional[str] = None,
        trace: Optional[
            Union[components.TraceConfig, components.TraceConfigTypedDict]
        ] = None,
        user: Optional[str] = None,
        guardrails: Optional[List[str]] = None,
        retries: OptionalNullable[utils.RetryConfig] = UNSET,
        server_url: Optional[str] = None,
        accept_header_override: Optional[GenerateAcceptEnum] = None,
        timeout_ms: Optional[int] = None,
        http_headers: Optional[Mapping[str, str]] = None,
    ) -> operations.CreateEmbeddingsResponse:
        r"""Submit an embedding request

        Submits an embedding request to the embeddings router

        :param input: Text, token, or multimodal input(s) to embed
        :param model: The model to use for embeddings
        :param app_url: The app URL sent with request attribution.

        :param app_name: The app name sent with request attribution.
        :param dimensions: The number of dimensions for the output embeddings
        :param encoding_format: The format of the output embeddings
        :param input_type: The type of input (e.g. search_query, search_document)
        :param session_id: A unique identifier for grouping related requests (e.g., a conversation or agent workflow). Used for observability grouping in Broadcast and private logging; never sent upstream. If provided in both the request body and the x-session-id header, the body value takes precedence. Maximum of 256 characters.
        :param trace: Metadata for observability and tracing. Known keys (trace_id, trace_name, span_name, generation_name, parent_span_id) have special handling. Additional keys are passed through as custom metadata to configured broadcast destinations.
        :param user: A unique identifier for the end-user
        :param retries: Override the default retry configuration for this method
        :param server_url: Override the default server URL for this method
        :param timeout_ms: Override the default request timeout configuration for this method in milliseconds
        :param accept_header_override: Override the default accept header for this method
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

        request = operations.CreateEmbeddingsRequest(
            app_url=app_url,
            app_name=app_name,
            
            request_body=operations.CreateEmbeddingsRequestBody(
                dimensions=dimensions,
                encoding_format=encoding_format,
                input=utils.get_pydantic_model(input, operations.InputUnion),
                input_type=input_type,
                model=model,
                provider=utils.get_pydantic_model(
                    provider, OptionalNullable[components.ProviderPreferences]
                ),
                session_id=session_id,
                trace=utils.get_pydantic_model(trace, Optional[components.TraceConfig]),
                user=user,
                guardrails=guardrails,
            ),
        )

        req = self._build_request(
            method="POST",
            path="/embeddings",
            base_url=base_url,
            url_variables=url_variables,
            request=request,
            request_body_required=True,
            request_has_path_params=False,
            request_has_query_params=True,
            user_agent_header="user-agent",
            accept_header_value=accept_header_override.value
            if accept_header_override is not None
            else "application/json;q=1, text/event-stream;q=0",
            http_headers=http_headers,
            _globals=operations.CreateEmbeddingsGlobals(
                app_url=self.sdk_configuration.globals.app_url,
                app_name=self.sdk_configuration.globals.app_name,
                
            ),
            security=self.sdk_configuration.security,
            get_serialized_body=lambda: utils.serialize_request_body(
                request.request_body,
                False,
                False,
                "json",
                operations.CreateEmbeddingsRequestBody,
            ),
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
                operation_id="createEmbeddings",
                oauth2_scopes=None,
                security_source=get_security_from_env(
                    self.sdk_configuration.security, components.Security
                ),
                tags=["Embeddings"],
                extensions=None,
            ),
            request=req,
            is_error_status_code=lambda c: utils.match_status_codes(["4XX", "5XX"], c),
            retry_config=retry_config,
        )

        response_data: Any = None
        if utils.match_response(http_res, "200", "application/json"):
            return unmarshal_json_response(
                operations.CreateEmbeddingsResponseBody, http_res
            )
        if utils.match_response(http_res, "200", "text/event-stream"):
            return http_res.text
        if utils.match_response(http_res, "400", "application/json"):
            response_data = unmarshal_json_response(
                errors.BadRequestResponseErrorData, http_res
            )
            raise errors.BadRequestResponseError(response_data, http_res)
        if utils.match_response(http_res, "401", "application/json"):
            response_data = unmarshal_json_response(
                errors.UnauthorizedResponseErrorData, http_res
            )
            raise errors.UnauthorizedResponseError(response_data, http_res)
        if utils.match_response(http_res, "402", "application/json"):
            response_data = unmarshal_json_response(
                errors.PaymentRequiredResponseErrorData, http_res
            )
            raise errors.PaymentRequiredResponseError(response_data, http_res)
        if utils.match_response(http_res, "403", "application/json"):
            response_data = unmarshal_json_response(
                errors.ForbiddenResponseErrorData, http_res
            )
            raise errors.ForbiddenResponseError(response_data, http_res)
        if utils.match_response(http_res, "404", "application/json"):
            response_data = unmarshal_json_response(
                errors.NotFoundResponseErrorData, http_res
            )
            raise errors.NotFoundResponseError(response_data, http_res)
        if utils.match_response(http_res, "408", "application/json"):
            response_data = unmarshal_json_response(
                errors.RequestTimeoutResponseErrorData, http_res
            )
            raise errors.RequestTimeoutResponseError(response_data, http_res)
        if utils.match_response(http_res, "413", "application/json"):
            response_data = unmarshal_json_response(
                errors.PayloadTooLargeResponseErrorData, http_res
            )
            raise errors.PayloadTooLargeResponseError(response_data, http_res)
        if utils.match_response(http_res, "429", "application/json"):
            response_data = unmarshal_json_response(
                errors.TooManyRequestsResponseErrorData, http_res
            )
            raise errors.TooManyRequestsResponseError(response_data, http_res)
        if utils.match_response(http_res, "500", "application/json"):
            response_data = unmarshal_json_response(
                errors.InternalServerResponseErrorData, http_res
            )
            raise errors.InternalServerResponseError(response_data, http_res)
        if utils.match_response(http_res, "502", "application/json"):
            response_data = unmarshal_json_response(
                errors.BadGatewayResponseErrorData, http_res
            )
            raise errors.BadGatewayResponseError(response_data, http_res)
        if utils.match_response(http_res, "503", "application/json"):
            response_data = unmarshal_json_response(
                errors.ServiceUnavailableResponseErrorData, http_res
            )
            raise errors.ServiceUnavailableResponseError(response_data, http_res)
        if utils.match_response(http_res, "504", "application/json"):
            response_data = unmarshal_json_response(
                errors.GatewayTimeoutResponseErrorData, http_res
            )
            raise errors.GatewayTimeoutResponseError(response_data, http_res)
        if utils.match_response(http_res, "524", "application/json"):
            response_data = unmarshal_json_response(
                errors.EdgeNetworkTimeoutResponseErrorData, http_res
            )
            raise errors.EdgeNetworkTimeoutResponseError(response_data, http_res)
        if utils.match_response(http_res, "529", "application/json"):
            response_data = unmarshal_json_response(
                errors.ProviderOverloadedResponseErrorData, http_res
            )
            raise errors.ProviderOverloadedResponseError(response_data, http_res)
        if utils.match_response(http_res, "4XX", "*"):
            http_res_text = utils.stream_to_text(http_res)
            raise errors.MelaraDefaultError(
                messages.API_ERROR_OCCURRED, http_res, http_res_text
            )
        if utils.match_response(http_res, "5XX", "*"):
            http_res_text = utils.stream_to_text(http_res)
            raise errors.MelaraDefaultError(
                messages.API_ERROR_OCCURRED, http_res, http_res_text
            )

        raise errors.MelaraDefaultError(messages.UNEXPECTED_RESPONSE_RECEIVED, http_res)

    async def generate_async(
        self,
        *,
        input: Union[operations.InputUnion, operations.InputUnionTypedDict],
        model: str,
        app_url: Optional[str] = None,
        app_name: Optional[str] = None,
        
        dimensions: Optional[int] = None,
        encoding_format: Optional[operations.EncodingFormat] = None,
        input_type: Optional[str] = None,
        provider: OptionalNullable[
            Union[
                components.ProviderPreferences, components.ProviderPreferencesTypedDict
            ]
        ] = UNSET,
        session_id: Optional[str] = None,
        trace: Optional[
            Union[components.TraceConfig, components.TraceConfigTypedDict]
        ] = None,
        user: Optional[str] = None,
        guardrails: Optional[List[str]] = None,
        retries: OptionalNullable[utils.RetryConfig] = UNSET,
        server_url: Optional[str] = None,
        accept_header_override: Optional[GenerateAcceptEnum] = None,
        timeout_ms: Optional[int] = None,
        http_headers: Optional[Mapping[str, str]] = None,
    ) -> operations.CreateEmbeddingsResponse:
        r"""Submit an embedding request

        Submits an embedding request to the embeddings router

        :param input: Text, token, or multimodal input(s) to embed
        :param model: The model to use for embeddings
        :param app_url: The app URL sent with request attribution.

        :param app_name: The app name sent with request attribution.
        :param dimensions: The number of dimensions for the output embeddings
        :param encoding_format: The format of the output embeddings
        :param input_type: The type of input (e.g. search_query, search_document)
        :param session_id: A unique identifier for grouping related requests (e.g., a conversation or agent workflow). Used for observability grouping in Broadcast and private logging; never sent upstream. If provided in both the request body and the x-session-id header, the body value takes precedence. Maximum of 256 characters.
        :param trace: Metadata for observability and tracing. Known keys (trace_id, trace_name, span_name, generation_name, parent_span_id) have special handling. Additional keys are passed through as custom metadata to configured broadcast destinations.
        :param user: A unique identifier for the end-user
        :param retries: Override the default retry configuration for this method
        :param server_url: Override the default server URL for this method
        :param timeout_ms: Override the default request timeout configuration for this method in milliseconds
        :param accept_header_override: Override the default accept header for this method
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

        request = operations.CreateEmbeddingsRequest(
            app_url=app_url,
            app_name=app_name,
            
            request_body=operations.CreateEmbeddingsRequestBody(
                dimensions=dimensions,
                encoding_format=encoding_format,
                input=utils.get_pydantic_model(input, operations.InputUnion),
                input_type=input_type,
                model=model,
                provider=utils.get_pydantic_model(
                    provider, OptionalNullable[components.ProviderPreferences]
                ),
                session_id=session_id,
                trace=utils.get_pydantic_model(trace, Optional[components.TraceConfig]),
                user=user,
                guardrails=guardrails,
            ),
        )

        req = self._build_request_async(
            method="POST",
            path="/embeddings",
            base_url=base_url,
            url_variables=url_variables,
            request=request,
            request_body_required=True,
            request_has_path_params=False,
            request_has_query_params=True,
            user_agent_header="user-agent",
            accept_header_value=accept_header_override.value
            if accept_header_override is not None
            else "application/json;q=1, text/event-stream;q=0",
            http_headers=http_headers,
            _globals=operations.CreateEmbeddingsGlobals(
                app_url=self.sdk_configuration.globals.app_url,
                app_name=self.sdk_configuration.globals.app_name,
                
            ),
            security=self.sdk_configuration.security,
            get_serialized_body=lambda: utils.serialize_request_body(
                request.request_body,
                False,
                False,
                "json",
                operations.CreateEmbeddingsRequestBody,
            ),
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
                operation_id="createEmbeddings",
                oauth2_scopes=None,
                security_source=get_security_from_env(
                    self.sdk_configuration.security, components.Security
                ),
                tags=["Embeddings"],
                extensions=None,
            ),
            request=req,
            is_error_status_code=lambda c: utils.match_status_codes(["4XX", "5XX"], c),
            retry_config=retry_config,
        )

        response_data: Any = None
        if utils.match_response(http_res, "200", "application/json"):
            return unmarshal_json_response(
                operations.CreateEmbeddingsResponseBody, http_res
            )
        if utils.match_response(http_res, "200", "text/event-stream"):
            return http_res.text
        if utils.match_response(http_res, "400", "application/json"):
            response_data = unmarshal_json_response(
                errors.BadRequestResponseErrorData, http_res
            )
            raise errors.BadRequestResponseError(response_data, http_res)
        if utils.match_response(http_res, "401", "application/json"):
            response_data = unmarshal_json_response(
                errors.UnauthorizedResponseErrorData, http_res
            )
            raise errors.UnauthorizedResponseError(response_data, http_res)
        if utils.match_response(http_res, "402", "application/json"):
            response_data = unmarshal_json_response(
                errors.PaymentRequiredResponseErrorData, http_res
            )
            raise errors.PaymentRequiredResponseError(response_data, http_res)
        if utils.match_response(http_res, "403", "application/json"):
            response_data = unmarshal_json_response(
                errors.ForbiddenResponseErrorData, http_res
            )
            raise errors.ForbiddenResponseError(response_data, http_res)
        if utils.match_response(http_res, "404", "application/json"):
            response_data = unmarshal_json_response(
                errors.NotFoundResponseErrorData, http_res
            )
            raise errors.NotFoundResponseError(response_data, http_res)
        if utils.match_response(http_res, "408", "application/json"):
            response_data = unmarshal_json_response(
                errors.RequestTimeoutResponseErrorData, http_res
            )
            raise errors.RequestTimeoutResponseError(response_data, http_res)
        if utils.match_response(http_res, "413", "application/json"):
            response_data = unmarshal_json_response(
                errors.PayloadTooLargeResponseErrorData, http_res
            )
            raise errors.PayloadTooLargeResponseError(response_data, http_res)
        if utils.match_response(http_res, "429", "application/json"):
            response_data = unmarshal_json_response(
                errors.TooManyRequestsResponseErrorData, http_res
            )
            raise errors.TooManyRequestsResponseError(response_data, http_res)
        if utils.match_response(http_res, "500", "application/json"):
            response_data = unmarshal_json_response(
                errors.InternalServerResponseErrorData, http_res
            )
            raise errors.InternalServerResponseError(response_data, http_res)
        if utils.match_response(http_res, "502", "application/json"):
            response_data = unmarshal_json_response(
                errors.BadGatewayResponseErrorData, http_res
            )
            raise errors.BadGatewayResponseError(response_data, http_res)
        if utils.match_response(http_res, "503", "application/json"):
            response_data = unmarshal_json_response(
                errors.ServiceUnavailableResponseErrorData, http_res
            )
            raise errors.ServiceUnavailableResponseError(response_data, http_res)
        if utils.match_response(http_res, "504", "application/json"):
            response_data = unmarshal_json_response(
                errors.GatewayTimeoutResponseErrorData, http_res
            )
            raise errors.GatewayTimeoutResponseError(response_data, http_res)
        if utils.match_response(http_res, "524", "application/json"):
            response_data = unmarshal_json_response(
                errors.EdgeNetworkTimeoutResponseErrorData, http_res
            )
            raise errors.EdgeNetworkTimeoutResponseError(response_data, http_res)
        if utils.match_response(http_res, "529", "application/json"):
            response_data = unmarshal_json_response(
                errors.ProviderOverloadedResponseErrorData, http_res
            )
            raise errors.ProviderOverloadedResponseError(response_data, http_res)
        if utils.match_response(http_res, "4XX", "*"):
            http_res_text = await utils.stream_to_text_async(http_res)
            raise errors.MelaraDefaultError(
                messages.API_ERROR_OCCURRED, http_res, http_res_text
            )
        if utils.match_response(http_res, "5XX", "*"):
            http_res_text = await utils.stream_to_text_async(http_res)
            raise errors.MelaraDefaultError(
                messages.API_ERROR_OCCURRED, http_res, http_res_text
            )

        raise errors.MelaraDefaultError(messages.UNEXPECTED_RESPONSE_RECEIVED, http_res)



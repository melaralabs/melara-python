from melara.locales import en as messages
from .basesdk import BaseSDK
from melara import components, errors, operations, utils
from melara._hooks import HookContext
from melara.types import OptionalNullable, UNSET
from melara.utils import eventstreaming, get_security_from_env
from melara.utils.unmarshal_json_response import unmarshal_json_response
from typing import Any, Dict, Iterable, List, Literal, Mapping, Optional, Union, overload


class Images(BaseSDK):
    r"""Images endpoints"""

    @overload
    def generate(
        self,
        *,
        model: str,
        prompt: str,
        app_url: Optional[str] = None,
        app_name: Optional[str] = None,
        
        aspect_ratio: Optional[components.ImageGenerationRequestAspectRatio] = None,
        background: Optional[components.ImageGenerationRequestBackground] = None,
        input_references: Optional[
            Union[
                Iterable[components.ContentPartImage],
                Iterable[components.ContentPartImageTypedDict],
            ]
        ] = None,
        n: Optional[int] = None,
        output_compression: Optional[int] = None,
        output_format: Optional[components.ImageGenerationRequestOutputFormat] = None,
        quality: Optional[components.ImageGenerationRequestQuality] = None,
        resolution: Optional[components.ImageGenerationRequestResolution] = None,
        seed: Optional[int] = None,
        session_id: Optional[str] = None,
        size: Optional[str] = None,
        stream: Union[Literal[False], None] = None,
        trace: Optional[
            Union[components.TraceConfig, components.TraceConfigTypedDict]
        ] = None,
        user: Optional[str] = None,
        guardrails: Optional[List[str]] = None,
        retries: OptionalNullable[utils.RetryConfig] = UNSET,
        server_url: Optional[str] = None,
        timeout_ms: Optional[int] = None,
        http_headers: Optional[Mapping[str, str]] = None,
    ) -> components.ImageGenerationResponse:
        r"""Generate an image

        Generates an image from a text prompt via the image generation router

        :param model: The image generation model to use
        :param prompt: Text description of the desired image
        :param app_url: The app URL sent with request attribution.

        :param app_name: The app name sent with request attribution.
        :param aspect_ratio: Normalized aspect ratio of the generated image. Models clamp to their supported subset.
        :param background: Background treatment. `transparent` requires an output_format that supports alpha (png or webp).
        :param input_references: Reference images to guide image-to-image generation, as base64 data URLs or HTTP(S) URLs.
        :param n: Upper bound on the number of images to generate (1-10). Models may return fewer images, and models that only support single-image generation reject n > 1.
        :param output_compression: Compression level (0-100) for webp/jpeg output. Ignored for png and by models without a compression knob.
        :param output_format: Encoding of the returned image bytes. Most models produce raster formats (png, jpeg, webp). SVG is supported by vectorization models (e.g. Quiver) , the SVG markup is UTF-8 base64-encoded in `b64_json`.
        :param quality, resolution, seed: Optional quality, resolution tier, and best-effort seed.
        :param session_id, size, stream: Optional session ID, output size tier/px, and SSE stream.
        :param trace: Metadata for observability and tracing. Known keys (trace_id, trace_name, span_name, generation_name, parent_span_id) have special handling. Additional keys are passed through as custom metadata to configured broadcast destinations.
        :param user: A stable identifier for your end-users. Used to help detect and prevent abuse. Never sent upstream verbatim: for models whose data policy requires user IDs, it is folded into a hashed, per-account upstream user identifier.
        :param retries: Override the default retry configuration for this method
        :param server_url: Override the default server URL for this method
        :param timeout_ms: Override the default request timeout configuration for this method in milliseconds
        :param http_headers: Additional headers to set or replace on requests.
        """

    @overload
    def generate(
        self,
        *,
        model: str,
        prompt: str,
        app_url: Optional[str] = None,
        app_name: Optional[str] = None,
        
        aspect_ratio: Optional[components.ImageGenerationRequestAspectRatio] = None,
        background: Optional[components.ImageGenerationRequestBackground] = None,
        input_references: Optional[
            Union[
                Iterable[components.ContentPartImage],
                Iterable[components.ContentPartImageTypedDict],
            ]
        ] = None,
        n: Optional[int] = None,
        output_compression: Optional[int] = None,
        output_format: Optional[components.ImageGenerationRequestOutputFormat] = None,
        quality: Optional[components.ImageGenerationRequestQuality] = None,
        resolution: Optional[components.ImageGenerationRequestResolution] = None,
        seed: Optional[int] = None,
        session_id: Optional[str] = None,
        size: Optional[str] = None,
        stream: Literal[True],
        trace: Optional[
            Union[components.TraceConfig, components.TraceConfigTypedDict]
        ] = None,
        user: Optional[str] = None,
        guardrails: Optional[List[str]] = None,
        retries: OptionalNullable[utils.RetryConfig] = UNSET,
        server_url: Optional[str] = None,
        timeout_ms: Optional[int] = None,
        http_headers: Optional[Mapping[str, str]] = None,
    ) -> eventstreaming.EventStream[components.ImageStreamingResponseData]:
        r"""Generate an image

        Generates an image from a text prompt via the image generation router

        :param model: The image generation model to use
        :param prompt: Text description of the desired image
        :param app_url: The app URL sent with request attribution.

        :param app_name: The app name sent with request attribution.
        :param aspect_ratio: Normalized aspect ratio of the generated image. Models clamp to their supported subset.
        :param background: Background treatment. `transparent` requires an output_format that supports alpha (png or webp).
        :param input_references: Reference images to guide image-to-image generation, as base64 data URLs or HTTP(S) URLs.
        :param n: Upper bound on the number of images to generate (1-10). Models may return fewer images, and models that only support single-image generation reject n > 1.
        :param output_compression: Compression level (0-100) for webp/jpeg output. Ignored for png and by models without a compression knob.
        :param output_format: Encoding of the returned image bytes. Most models produce raster formats (png, jpeg, webp). SVG is supported by vectorization models (e.g. Quiver) , the SVG markup is UTF-8 base64-encoded in `b64_json`.
        :param quality, resolution, seed: Optional quality, resolution tier, and best-effort seed.
        :param session_id, size, stream: Optional session ID, output size tier/px, and SSE stream.
        :param trace: Metadata for observability and tracing. Known keys (trace_id, trace_name, span_name, generation_name, parent_span_id) have special handling. Additional keys are passed through as custom metadata to configured broadcast destinations.
        :param user: A stable identifier for your end-users. Used to help detect and prevent abuse. Never sent upstream verbatim: for models whose data policy requires user IDs, it is folded into a hashed, per-account upstream user identifier.
        :param retries: Override the default retry configuration for this method
        :param server_url: Override the default server URL for this method
        :param timeout_ms: Override the default request timeout configuration for this method in milliseconds
        :param http_headers: Additional headers to set or replace on requests.
        """

    @overload
    def generate(
        self,
        *,
        model: str,
        prompt: str,
        app_url: Optional[str] = None,
        app_name: Optional[str] = None,
        
        aspect_ratio: Optional[components.ImageGenerationRequestAspectRatio] = None,
        background: Optional[components.ImageGenerationRequestBackground] = None,
        input_references: Optional[
            Union[
                Iterable[components.ContentPartImage],
                Iterable[components.ContentPartImageTypedDict],
            ]
        ] = None,
        n: Optional[int] = None,
        output_compression: Optional[int] = None,
        output_format: Optional[components.ImageGenerationRequestOutputFormat] = None,
        quality: Optional[components.ImageGenerationRequestQuality] = None,
        resolution: Optional[components.ImageGenerationRequestResolution] = None,
        seed: Optional[int] = None,
        session_id: Optional[str] = None,
        size: Optional[str] = None,
        stream: bool,
        trace: Optional[
            Union[components.TraceConfig, components.TraceConfigTypedDict]
        ] = None,
        user: Optional[str] = None,
        guardrails: Optional[List[str]] = None,
        retries: OptionalNullable[utils.RetryConfig] = UNSET,
        server_url: Optional[str] = None,
        timeout_ms: Optional[int] = None,
        http_headers: Optional[Mapping[str, str]] = None,
    ) -> Union[
        components.ImageGenerationResponse,
        eventstreaming.EventStream[components.ImageStreamingResponseData],
    ]:
        r"""Generate an image

        Generates an image from a text prompt via the image generation router

        :param model: The image generation model to use
        :param prompt: Text description of the desired image
        :param app_url: The app URL sent with request attribution.

        :param app_name: The app name sent with request attribution.
        :param aspect_ratio: Normalized aspect ratio of the generated image. Models clamp to their supported subset.
        :param background: Background treatment. `transparent` requires an output_format that supports alpha (png or webp).
        :param input_references: Reference images to guide image-to-image generation, as base64 data URLs or HTTP(S) URLs.
        :param n: Upper bound on the number of images to generate (1-10). Models may return fewer images, and models that only support single-image generation reject n > 1.
        :param output_compression: Compression level (0-100) for webp/jpeg output. Ignored for png and by models without a compression knob.
        :param output_format: Encoding of the returned image bytes. Most models produce raster formats (png, jpeg, webp). SVG is supported by vectorization models (e.g. Quiver) , the SVG markup is UTF-8 base64-encoded in `b64_json`.
        :param quality, resolution, seed: Optional quality, resolution tier, and best-effort seed.
        :param session_id, size, stream: Optional session ID, output size tier/px, and SSE stream.
        :param trace: Metadata for observability and tracing. Known keys (trace_id, trace_name, span_name, generation_name, parent_span_id) have special handling. Additional keys are passed through as custom metadata to configured broadcast destinations.
        :param user: A stable identifier for your end-users. Used to help detect and prevent abuse. Never sent upstream verbatim: for models whose data policy requires user IDs, it is folded into a hashed, per-account upstream user identifier.
        :param retries: Override the default retry configuration for this method
        :param server_url: Override the default server URL for this method
        :param timeout_ms: Override the default request timeout configuration for this method in milliseconds
        :param http_headers: Additional headers to set or replace on requests.
        """

    def generate(
        self,
        *,
        model: str,
        prompt: str,
        app_url: Optional[str] = None,
        app_name: Optional[str] = None,
        
        aspect_ratio: Optional[components.ImageGenerationRequestAspectRatio] = None,
        background: Optional[components.ImageGenerationRequestBackground] = None,
        input_references: Optional[
            Union[
                Iterable[components.ContentPartImage],
                Iterable[components.ContentPartImageTypedDict],
            ]
        ] = None,
        n: Optional[int] = None,
        output_compression: Optional[int] = None,
        output_format: Optional[components.ImageGenerationRequestOutputFormat] = None,
        quality: Optional[components.ImageGenerationRequestQuality] = None,
        resolution: Optional[components.ImageGenerationRequestResolution] = None,
        seed: Optional[int] = None,
        session_id: Optional[str] = None,
        size: Optional[str] = None,
        stream: Optional[bool] = None,
        trace: Optional[
            Union[components.TraceConfig, components.TraceConfigTypedDict]
        ] = None,
        user: Optional[str] = None,
        guardrails: Optional[List[str]] = None,
        retries: OptionalNullable[utils.RetryConfig] = UNSET,
        server_url: Optional[str] = None,
        timeout_ms: Optional[int] = None,
        http_headers: Optional[Mapping[str, str]] = None,
    ) -> Union[
        components.ImageGenerationResponse,
        eventstreaming.EventStream[components.ImageStreamingResponseData],
    ]:
        r"""Generate an image

        Generates an image from a text prompt via the image generation router

        :param model: The image generation model to use
        :param prompt: Text description of the desired image
        :param app_url: The app URL sent with request attribution.

        :param app_name: The app name sent with request attribution.
        :param aspect_ratio: Normalized aspect ratio of the generated image. Models clamp to their supported subset.
        :param background: Background treatment. `transparent` requires an output_format that supports alpha (png or webp).
        :param input_references: Reference images to guide image-to-image generation, as base64 data URLs or HTTP(S) URLs.
        :param n: Upper bound on the number of images to generate (1-10). Models may return fewer images, and models that only support single-image generation reject n > 1.
        :param output_compression: Compression level (0-100) for webp/jpeg output. Ignored for png and by models without a compression knob.
        :param output_format: Encoding of the returned image bytes. Most models produce raster formats (png, jpeg, webp). SVG is supported by vectorization models (e.g. Quiver) , the SVG markup is UTF-8 base64-encoded in `b64_json`.
        :param quality, resolution, seed: Optional quality, resolution tier, and best-effort seed.
        :param session_id, size, stream: Optional session ID, output size tier/px, and SSE stream.
        :param trace: Metadata for observability and tracing. Known keys (trace_id, trace_name, span_name, generation_name, parent_span_id) have special handling. Additional keys are passed through as custom metadata to configured broadcast destinations.
        :param user: A stable identifier for your end-users. Used to help detect and prevent abuse. Never sent upstream verbatim: for models whose data policy requires user IDs, it is folded into a hashed, per-account upstream user identifier.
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

        request = operations.CreateImagesRequest(
            app_url=app_url,
            app_name=app_name,
            
            image_generation_request=components.ImageGenerationRequest(
                aspect_ratio=aspect_ratio,
                background=background,
                input_references=utils.get_pydantic_model(
                    input_references, Optional[List[components.ContentPartImage]]
                ),
                model=model,
                n=n,
                output_compression=output_compression,
                output_format=output_format,
                prompt=prompt,
                quality=quality,
                resolution=resolution,
                seed=seed,
                session_id=session_id,
                size=size,
                stream=stream,
                trace=utils.get_pydantic_model(trace, Optional[components.TraceConfig]),
                user=user,
                guardrails=guardrails,
            ),
        )

        req = self._build_request(
            method="POST",
            path="/images/generations",
            base_url=base_url,
            url_variables=url_variables,
            request=request,
            request_body_required=True,
            request_has_path_params=False,
            request_has_query_params=True,
            user_agent_header="user-agent",
            accept_header_value="text/event-stream"
            if stream is True
            else "application/json",
            http_headers=http_headers,
            _globals=operations.CreateImagesGlobals(
                app_url=self.sdk_configuration.globals.app_url,
                app_name=self.sdk_configuration.globals.app_name,
                
            ),
            security=self.sdk_configuration.security,
            get_serialized_body=lambda: utils.serialize_request_body(
                request.image_generation_request,
                False,
                False,
                "json",
                components.ImageGenerationRequest,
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
                operation_id="createImages",
                oauth2_scopes=None,
                security_source=get_security_from_env(
                    self.sdk_configuration.security, components.Security
                ),
                tags=["Images"],
                extensions=None,
            ),
            request=req,
            is_error_status_code=lambda c: utils.match_status_codes(["4XX", "5XX"], c),
            stream=stream is True,
            retry_config=retry_config,
        )

        response_data: Any = None
        if utils.match_response(http_res, "200", "application/json"):
            http_res_text = utils.stream_to_text(http_res)
            return unmarshal_json_response(
                components.ImageGenerationResponse, http_res, http_res_text
            )
        if utils.match_response(http_res, "200", "text/event-stream"):
            return eventstreaming.EventStream(
                http_res,
                lambda raw: unmarshal_json_response(
                    components.ImageStreamingResponse, http_res, raw
                ).data,
                sentinel="[DONE]",
                client_ref=self,
            )
        if utils.match_response(http_res, "400", "application/json"):
            http_res_text = utils.stream_to_text(http_res)
            response_data = unmarshal_json_response(
                errors.BadRequestResponseErrorData, http_res, http_res_text
            )
            raise errors.BadRequestResponseError(response_data, http_res, http_res_text)
        if utils.match_response(http_res, "401", "application/json"):
            http_res_text = utils.stream_to_text(http_res)
            response_data = unmarshal_json_response(
                errors.UnauthorizedResponseErrorData, http_res, http_res_text
            )
            raise errors.UnauthorizedResponseError(
                response_data, http_res, http_res_text
            )
        if utils.match_response(http_res, "402", "application/json"):
            http_res_text = utils.stream_to_text(http_res)
            response_data = unmarshal_json_response(
                errors.PaymentRequiredResponseErrorData, http_res, http_res_text
            )
            raise errors.PaymentRequiredResponseError(
                response_data, http_res, http_res_text
            )
        if utils.match_response(http_res, "403", "application/json"):
            http_res_text = utils.stream_to_text(http_res)
            response_data = unmarshal_json_response(
                errors.ForbiddenResponseErrorData, http_res, http_res_text
            )
            raise errors.ForbiddenResponseError(response_data, http_res, http_res_text)
        if utils.match_response(http_res, "404", "application/json"):
            http_res_text = utils.stream_to_text(http_res)
            response_data = unmarshal_json_response(
                errors.NotFoundResponseErrorData, http_res, http_res_text
            )
            raise errors.NotFoundResponseError(response_data, http_res, http_res_text)
        if utils.match_response(http_res, "413", "application/json"):
            http_res_text = utils.stream_to_text(http_res)
            response_data = unmarshal_json_response(
                errors.PayloadTooLargeResponseErrorData, http_res, http_res_text
            )
            raise errors.PayloadTooLargeResponseError(
                response_data, http_res, http_res_text
            )
        if utils.match_response(http_res, "429", "application/json"):
            http_res_text = utils.stream_to_text(http_res)
            response_data = unmarshal_json_response(
                errors.TooManyRequestsResponseErrorData, http_res, http_res_text
            )
            raise errors.TooManyRequestsResponseError(
                response_data, http_res, http_res_text
            )
        if utils.match_response(http_res, "500", "application/json"):
            http_res_text = utils.stream_to_text(http_res)
            response_data = unmarshal_json_response(
                errors.InternalServerResponseErrorData, http_res, http_res_text
            )
            raise errors.InternalServerResponseError(
                response_data, http_res, http_res_text
            )
        if utils.match_response(http_res, "502", "application/json"):
            http_res_text = utils.stream_to_text(http_res)
            response_data = unmarshal_json_response(
                errors.BadGatewayResponseErrorData, http_res, http_res_text
            )
            raise errors.BadGatewayResponseError(response_data, http_res, http_res_text)
        if utils.match_response(http_res, "524", "application/json"):
            http_res_text = utils.stream_to_text(http_res)
            response_data = unmarshal_json_response(
                errors.EdgeNetworkTimeoutResponseErrorData, http_res, http_res_text
            )
            raise errors.EdgeNetworkTimeoutResponseError(
                response_data, http_res, http_res_text
            )
        if utils.match_response(http_res, "529", "application/json"):
            http_res_text = utils.stream_to_text(http_res)
            response_data = unmarshal_json_response(
                errors.ProviderOverloadedResponseErrorData, http_res, http_res_text
            )
            raise errors.ProviderOverloadedResponseError(
                response_data, http_res, http_res_text
            )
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

        http_res_text = utils.stream_to_text(http_res)
        raise errors.MelaraDefaultError(
            messages.UNEXPECTED_RESPONSE_RECEIVED, http_res, http_res_text
        )

    @overload
    async def generate_async(
        self,
        *,
        model: str,
        prompt: str,
        app_url: Optional[str] = None,
        app_name: Optional[str] = None,
        
        aspect_ratio: Optional[components.ImageGenerationRequestAspectRatio] = None,
        background: Optional[components.ImageGenerationRequestBackground] = None,
        input_references: Optional[
            Union[
                Iterable[components.ContentPartImage],
                Iterable[components.ContentPartImageTypedDict],
            ]
        ] = None,
        n: Optional[int] = None,
        output_compression: Optional[int] = None,
        output_format: Optional[components.ImageGenerationRequestOutputFormat] = None,
        quality: Optional[components.ImageGenerationRequestQuality] = None,
        resolution: Optional[components.ImageGenerationRequestResolution] = None,
        seed: Optional[int] = None,
        session_id: Optional[str] = None,
        size: Optional[str] = None,
        stream: Union[Literal[False], None] = None,
        trace: Optional[
            Union[components.TraceConfig, components.TraceConfigTypedDict]
        ] = None,
        user: Optional[str] = None,
        guardrails: Optional[List[str]] = None,
        retries: OptionalNullable[utils.RetryConfig] = UNSET,
        server_url: Optional[str] = None,
        timeout_ms: Optional[int] = None,
        http_headers: Optional[Mapping[str, str]] = None,
    ) -> components.ImageGenerationResponse:
        r"""Generate an image

        Generates an image from a text prompt via the image generation router

        :param model: The image generation model to use
        :param prompt: Text description of the desired image
        :param app_url: The app URL sent with request attribution.

        :param app_name: The app name sent with request attribution.
        :param aspect_ratio: Normalized aspect ratio of the generated image. Models clamp to their supported subset.
        :param background: Background treatment. `transparent` requires an output_format that supports alpha (png or webp).
        :param input_references: Reference images to guide image-to-image generation, as base64 data URLs or HTTP(S) URLs.
        :param n: Upper bound on the number of images to generate (1-10). Models may return fewer images, and models that only support single-image generation reject n > 1.
        :param output_compression: Compression level (0-100) for webp/jpeg output. Ignored for png and by models without a compression knob.
        :param output_format: Encoding of the returned image bytes. Most models produce raster formats (png, jpeg, webp). SVG is supported by vectorization models (e.g. Quiver) , the SVG markup is UTF-8 base64-encoded in `b64_json`.
        :param quality, resolution, seed: Optional quality, resolution tier, and best-effort seed.
        :param session_id, size, stream: Optional session ID, output size tier/px, and SSE stream.
        :param trace: Metadata for observability and tracing. Known keys (trace_id, trace_name, span_name, generation_name, parent_span_id) have special handling. Additional keys are passed through as custom metadata to configured broadcast destinations.
        :param user: A stable identifier for your end-users. Used to help detect and prevent abuse. Never sent upstream verbatim: for models whose data policy requires user IDs, it is folded into a hashed, per-account upstream user identifier.
        :param retries: Override the default retry configuration for this method
        :param server_url: Override the default server URL for this method
        :param timeout_ms: Override the default request timeout configuration for this method in milliseconds
        :param http_headers: Additional headers to set or replace on requests.
        """

    @overload
    async def generate_async(
        self,
        *,
        model: str,
        prompt: str,
        app_url: Optional[str] = None,
        app_name: Optional[str] = None,
        
        aspect_ratio: Optional[components.ImageGenerationRequestAspectRatio] = None,
        background: Optional[components.ImageGenerationRequestBackground] = None,
        input_references: Optional[
            Union[
                Iterable[components.ContentPartImage],
                Iterable[components.ContentPartImageTypedDict],
            ]
        ] = None,
        n: Optional[int] = None,
        output_compression: Optional[int] = None,
        output_format: Optional[components.ImageGenerationRequestOutputFormat] = None,
        quality: Optional[components.ImageGenerationRequestQuality] = None,
        resolution: Optional[components.ImageGenerationRequestResolution] = None,
        seed: Optional[int] = None,
        session_id: Optional[str] = None,
        size: Optional[str] = None,
        stream: Literal[True],
        trace: Optional[
            Union[components.TraceConfig, components.TraceConfigTypedDict]
        ] = None,
        user: Optional[str] = None,
        guardrails: Optional[List[str]] = None,
        retries: OptionalNullable[utils.RetryConfig] = UNSET,
        server_url: Optional[str] = None,
        timeout_ms: Optional[int] = None,
        http_headers: Optional[Mapping[str, str]] = None,
    ) -> eventstreaming.EventStreamAsync[components.ImageStreamingResponseData]:
        r"""Generate an image

        Generates an image from a text prompt via the image generation router

        :param model: The image generation model to use
        :param prompt: Text description of the desired image
        :param app_url: The app URL sent with request attribution.

        :param app_name: The app name sent with request attribution.
        :param aspect_ratio: Normalized aspect ratio of the generated image. Models clamp to their supported subset.
        :param background: Background treatment. `transparent` requires an output_format that supports alpha (png or webp).
        :param input_references: Reference images to guide image-to-image generation, as base64 data URLs or HTTP(S) URLs.
        :param n: Upper bound on the number of images to generate (1-10). Models may return fewer images, and models that only support single-image generation reject n > 1.
        :param output_compression: Compression level (0-100) for webp/jpeg output. Ignored for png and by models without a compression knob.
        :param output_format: Encoding of the returned image bytes. Most models produce raster formats (png, jpeg, webp). SVG is supported by vectorization models (e.g. Quiver) , the SVG markup is UTF-8 base64-encoded in `b64_json`.
        :param quality, resolution, seed: Optional quality, resolution tier, and best-effort seed.
        :param session_id, size, stream: Optional session ID, output size tier/px, and SSE stream.
        :param trace: Metadata for observability and tracing. Known keys (trace_id, trace_name, span_name, generation_name, parent_span_id) have special handling. Additional keys are passed through as custom metadata to configured broadcast destinations.
        :param user: A stable identifier for your end-users. Used to help detect and prevent abuse. Never sent upstream verbatim: for models whose data policy requires user IDs, it is folded into a hashed, per-account upstream user identifier.
        :param retries: Override the default retry configuration for this method
        :param server_url: Override the default server URL for this method
        :param timeout_ms: Override the default request timeout configuration for this method in milliseconds
        :param http_headers: Additional headers to set or replace on requests.
        """

    @overload
    async def generate_async(
        self,
        *,
        model: str,
        prompt: str,
        app_url: Optional[str] = None,
        app_name: Optional[str] = None,
        
        aspect_ratio: Optional[components.ImageGenerationRequestAspectRatio] = None,
        background: Optional[components.ImageGenerationRequestBackground] = None,
        input_references: Optional[
            Union[
                Iterable[components.ContentPartImage],
                Iterable[components.ContentPartImageTypedDict],
            ]
        ] = None,
        n: Optional[int] = None,
        output_compression: Optional[int] = None,
        output_format: Optional[components.ImageGenerationRequestOutputFormat] = None,
        quality: Optional[components.ImageGenerationRequestQuality] = None,
        resolution: Optional[components.ImageGenerationRequestResolution] = None,
        seed: Optional[int] = None,
        session_id: Optional[str] = None,
        size: Optional[str] = None,
        stream: bool,
        trace: Optional[
            Union[components.TraceConfig, components.TraceConfigTypedDict]
        ] = None,
        user: Optional[str] = None,
        guardrails: Optional[List[str]] = None,
        retries: OptionalNullable[utils.RetryConfig] = UNSET,
        server_url: Optional[str] = None,
        timeout_ms: Optional[int] = None,
        http_headers: Optional[Mapping[str, str]] = None,
    ) -> Union[
        components.ImageGenerationResponse,
        eventstreaming.EventStreamAsync[components.ImageStreamingResponseData],
    ]:
        r"""Generate an image

        Generates an image from a text prompt via the image generation router

        :param model: The image generation model to use
        :param prompt: Text description of the desired image
        :param app_url: The app URL sent with request attribution.

        :param app_name: The app name sent with request attribution.
        :param aspect_ratio: Normalized aspect ratio of the generated image. Models clamp to their supported subset.
        :param background: Background treatment. `transparent` requires an output_format that supports alpha (png or webp).
        :param input_references: Reference images to guide image-to-image generation, as base64 data URLs or HTTP(S) URLs.
        :param n: Upper bound on the number of images to generate (1-10). Models may return fewer images, and models that only support single-image generation reject n > 1.
        :param output_compression: Compression level (0-100) for webp/jpeg output. Ignored for png and by models without a compression knob.
        :param output_format: Encoding of the returned image bytes. Most models produce raster formats (png, jpeg, webp). SVG is supported by vectorization models (e.g. Quiver) , the SVG markup is UTF-8 base64-encoded in `b64_json`.
        :param quality, resolution, seed: Optional quality, resolution tier, and best-effort seed.
        :param session_id, size, stream: Optional session ID, output size tier/px, and SSE stream.
        :param trace: Metadata for observability and tracing. Known keys (trace_id, trace_name, span_name, generation_name, parent_span_id) have special handling. Additional keys are passed through as custom metadata to configured broadcast destinations.
        :param user: A stable identifier for your end-users. Used to help detect and prevent abuse. Never sent upstream verbatim: for models whose data policy requires user IDs, it is folded into a hashed, per-account upstream user identifier.
        :param retries: Override the default retry configuration for this method
        :param server_url: Override the default server URL for this method
        :param timeout_ms: Override the default request timeout configuration for this method in milliseconds
        :param http_headers: Additional headers to set or replace on requests.
        """

    async def generate_async(
        self,
        *,
        model: str,
        prompt: str,
        app_url: Optional[str] = None,
        app_name: Optional[str] = None,
        
        aspect_ratio: Optional[components.ImageGenerationRequestAspectRatio] = None,
        background: Optional[components.ImageGenerationRequestBackground] = None,
        input_references: Optional[
            Union[
                Iterable[components.ContentPartImage],
                Iterable[components.ContentPartImageTypedDict],
            ]
        ] = None,
        n: Optional[int] = None,
        output_compression: Optional[int] = None,
        output_format: Optional[components.ImageGenerationRequestOutputFormat] = None,
        quality: Optional[components.ImageGenerationRequestQuality] = None,
        resolution: Optional[components.ImageGenerationRequestResolution] = None,
        seed: Optional[int] = None,
        session_id: Optional[str] = None,
        size: Optional[str] = None,
        stream: Optional[bool] = None,
        trace: Optional[
            Union[components.TraceConfig, components.TraceConfigTypedDict]
        ] = None,
        user: Optional[str] = None,
        guardrails: Optional[List[str]] = None,
        retries: OptionalNullable[utils.RetryConfig] = UNSET,
        server_url: Optional[str] = None,
        timeout_ms: Optional[int] = None,
        http_headers: Optional[Mapping[str, str]] = None,
    ) -> Union[
        components.ImageGenerationResponse,
        eventstreaming.EventStreamAsync[components.ImageStreamingResponseData],
    ]:
        r"""Generate an image

        Generates an image from a text prompt via the image generation router

        :param model: The image generation model to use
        :param prompt: Text description of the desired image
        :param app_url: The app URL sent with request attribution.

        :param app_name: The app name sent with request attribution.
        :param aspect_ratio: Normalized aspect ratio of the generated image. Models clamp to their supported subset.
        :param background: Background treatment. `transparent` requires an output_format that supports alpha (png or webp).
        :param input_references: Reference images to guide image-to-image generation, as base64 data URLs or HTTP(S) URLs.
        :param n: Upper bound on the number of images to generate (1-10). Models may return fewer images, and models that only support single-image generation reject n > 1.
        :param output_compression: Compression level (0-100) for webp/jpeg output. Ignored for png and by models without a compression knob.
        :param output_format: Encoding of the returned image bytes. Most models produce raster formats (png, jpeg, webp). SVG is supported by vectorization models (e.g. Quiver) , the SVG markup is UTF-8 base64-encoded in `b64_json`.
        :param quality, resolution, seed: Optional quality, resolution tier, and best-effort seed.
        :param session_id, size, stream: Optional session ID, output size tier/px, and SSE stream.
        :param trace: Metadata for observability and tracing. Known keys (trace_id, trace_name, span_name, generation_name, parent_span_id) have special handling. Additional keys are passed through as custom metadata to configured broadcast destinations.
        :param user: A stable identifier for your end-users. Used to help detect and prevent abuse. Never sent upstream verbatim: for models whose data policy requires user IDs, it is folded into a hashed, per-account upstream user identifier.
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

        request = operations.CreateImagesRequest(
            app_url=app_url,
            app_name=app_name,
            
            image_generation_request=components.ImageGenerationRequest(
                aspect_ratio=aspect_ratio,
                background=background,
                input_references=utils.get_pydantic_model(
                    input_references, Optional[List[components.ContentPartImage]]
                ),
                model=model,
                n=n,
                output_compression=output_compression,
                output_format=output_format,
                prompt=prompt,
                quality=quality,
                resolution=resolution,
                seed=seed,
                session_id=session_id,
                size=size,
                stream=stream,
                trace=utils.get_pydantic_model(trace, Optional[components.TraceConfig]),
                user=user,
                guardrails=guardrails,
            ),
        )

        req = self._build_request_async(
            method="POST",
            path="/images/generations",
            base_url=base_url,
            url_variables=url_variables,
            request=request,
            request_body_required=True,
            request_has_path_params=False,
            request_has_query_params=True,
            user_agent_header="user-agent",
            accept_header_value="text/event-stream"
            if stream is True
            else "application/json",
            http_headers=http_headers,
            _globals=operations.CreateImagesGlobals(
                app_url=self.sdk_configuration.globals.app_url,
                app_name=self.sdk_configuration.globals.app_name,
                
            ),
            security=self.sdk_configuration.security,
            get_serialized_body=lambda: utils.serialize_request_body(
                request.image_generation_request,
                False,
                False,
                "json",
                components.ImageGenerationRequest,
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
                operation_id="createImages",
                oauth2_scopes=None,
                security_source=get_security_from_env(
                    self.sdk_configuration.security, components.Security
                ),
                tags=["Images"],
                extensions=None,
            ),
            request=req,
            is_error_status_code=lambda c: utils.match_status_codes(["4XX", "5XX"], c),
            stream=stream is True,
            retry_config=retry_config,
        )

        response_data: Any = None
        if utils.match_response(http_res, "200", "application/json"):
            http_res_text = await utils.stream_to_text_async(http_res)
            return unmarshal_json_response(
                components.ImageGenerationResponse, http_res, http_res_text
            )
        if utils.match_response(http_res, "200", "text/event-stream"):
            return eventstreaming.EventStreamAsync(
                http_res,
                lambda raw: unmarshal_json_response(
                    components.ImageStreamingResponse, http_res, raw
                ).data,
                sentinel="[DONE]",
                client_ref=self,
            )
        if utils.match_response(http_res, "400", "application/json"):
            http_res_text = await utils.stream_to_text_async(http_res)
            response_data = unmarshal_json_response(
                errors.BadRequestResponseErrorData, http_res, http_res_text
            )
            raise errors.BadRequestResponseError(response_data, http_res, http_res_text)
        if utils.match_response(http_res, "401", "application/json"):
            http_res_text = await utils.stream_to_text_async(http_res)
            response_data = unmarshal_json_response(
                errors.UnauthorizedResponseErrorData, http_res, http_res_text
            )
            raise errors.UnauthorizedResponseError(
                response_data, http_res, http_res_text
            )
        if utils.match_response(http_res, "402", "application/json"):
            http_res_text = await utils.stream_to_text_async(http_res)
            response_data = unmarshal_json_response(
                errors.PaymentRequiredResponseErrorData, http_res, http_res_text
            )
            raise errors.PaymentRequiredResponseError(
                response_data, http_res, http_res_text
            )
        if utils.match_response(http_res, "403", "application/json"):
            http_res_text = await utils.stream_to_text_async(http_res)
            response_data = unmarshal_json_response(
                errors.ForbiddenResponseErrorData, http_res, http_res_text
            )
            raise errors.ForbiddenResponseError(response_data, http_res, http_res_text)
        if utils.match_response(http_res, "404", "application/json"):
            http_res_text = await utils.stream_to_text_async(http_res)
            response_data = unmarshal_json_response(
                errors.NotFoundResponseErrorData, http_res, http_res_text
            )
            raise errors.NotFoundResponseError(response_data, http_res, http_res_text)
        if utils.match_response(http_res, "413", "application/json"):
            http_res_text = await utils.stream_to_text_async(http_res)
            response_data = unmarshal_json_response(
                errors.PayloadTooLargeResponseErrorData, http_res, http_res_text
            )
            raise errors.PayloadTooLargeResponseError(
                response_data, http_res, http_res_text
            )
        if utils.match_response(http_res, "429", "application/json"):
            http_res_text = await utils.stream_to_text_async(http_res)
            response_data = unmarshal_json_response(
                errors.TooManyRequestsResponseErrorData, http_res, http_res_text
            )
            raise errors.TooManyRequestsResponseError(
                response_data, http_res, http_res_text
            )
        if utils.match_response(http_res, "500", "application/json"):
            http_res_text = await utils.stream_to_text_async(http_res)
            response_data = unmarshal_json_response(
                errors.InternalServerResponseErrorData, http_res, http_res_text
            )
            raise errors.InternalServerResponseError(
                response_data, http_res, http_res_text
            )
        if utils.match_response(http_res, "502", "application/json"):
            http_res_text = await utils.stream_to_text_async(http_res)
            response_data = unmarshal_json_response(
                errors.BadGatewayResponseErrorData, http_res, http_res_text
            )
            raise errors.BadGatewayResponseError(response_data, http_res, http_res_text)
        if utils.match_response(http_res, "524", "application/json"):
            http_res_text = await utils.stream_to_text_async(http_res)
            response_data = unmarshal_json_response(
                errors.EdgeNetworkTimeoutResponseErrorData, http_res, http_res_text
            )
            raise errors.EdgeNetworkTimeoutResponseError(
                response_data, http_res, http_res_text
            )
        if utils.match_response(http_res, "529", "application/json"):
            http_res_text = await utils.stream_to_text_async(http_res)
            response_data = unmarshal_json_response(
                errors.ProviderOverloadedResponseErrorData, http_res, http_res_text
            )
            raise errors.ProviderOverloadedResponseError(
                response_data, http_res, http_res_text
            )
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

        http_res_text = await utils.stream_to_text_async(http_res)
        raise errors.MelaraDefaultError(
            messages.UNEXPECTED_RESPONSE_RECEIVED, http_res, http_res_text
        )

    def _prepare_edit(
        self,
        *,
        model: str,
        prompt: Optional[str],
        image: Any,
        mask: Any,
        images: Any,
        response_format: Optional[str],
        stream: Optional[bool],
        kwargs: Mapping[str, Any],
    ):
        import json as _json
        from melara._rest import require_non_empty_str, split_options

        fields, options = split_options(kwargs)
        require_non_empty_str(model, "model")
        has_image_array = "image[]" in fields
        has_mask_array = "mask[]" in fields
        if (image is not None and has_image_array) or (
            (image is not None or has_image_array) and images is not None
        ):
            raise ValueError(messages.IMAGE_EDIT_INPUT_CONFLICT)
        if (mask is not None and has_mask_array) or (
            (mask is not None or has_mask_array) and images is not None
        ):
            raise ValueError(messages.IMAGE_EDIT_MASK_CONFLICT)

        payload: Dict[str, Any] = {
            k: v for k, v in fields.items() if k not in ("image[]", "mask[]") and v is not None
        }
        payload["model"] = model
        if prompt is not None:
            payload["prompt"] = prompt
        if response_format is not None:
            payload["response_format"] = response_format
        if stream is not None:
            payload["stream"] = stream
        if payload.get("response_format") == "b64_json" and payload.get("stream"):
            raise ValueError(messages.IMAGE_EDIT_STREAM_FORMAT_CONFLICT)

        def _as_list(value: Any) -> List[Any]:
            if isinstance(value, (list, tuple)) and not (
                len(value) in (2, 3) and isinstance(value[0], str)
            ):
                return list(value)
            return [value]

        if images is not None:
            if payload.get("stream"):
                raise ValueError(messages.IMAGE_EDIT_INLINE_STREAM_CONFLICT)
            if not isinstance(images, (list, tuple)) or not (1 <= len(images) <= 16):
                raise ValueError(messages.IMAGE_EDIT_LIMIT)
            payload["images"] = list(images)
            return payload, None, options, False

        raw_images = fields["image[]"] if has_image_array else image
        image_items = _as_list(raw_images) if raw_images is not None else []
        if not image_items or len(image_items) > 16:
            raise ValueError(messages.IMAGE_EDIT_LIMIT)
        field_name = "image[]" if has_image_array or len(image_items) > 1 else "image"
        total_bytes = 0
        files: List[Any] = []
        for item in image_items:
            raw = item[1] if isinstance(item, tuple) and len(item) >= 2 else item
            if isinstance(raw, (bytes, bytearray)):
                total_bytes += len(raw)
            files.append((field_name, item))

        raw_masks = fields["mask[]"] if has_mask_array else mask
        if raw_masks is not None:
            mask_items = _as_list(raw_masks)
            mask_name = "mask[]" if has_mask_array or len(mask_items) > 1 else "mask"
            for item in mask_items:
                raw = item[1] if isinstance(item, tuple) and len(item) >= 2 else item
                if isinstance(raw, (bytes, bytearray)):
                    total_bytes += len(raw)
                files.append((mask_name, item))
        if total_bytes > 32 * 1024 * 1024:
            raise ValueError(messages.IMAGE_EDIT_LIMIT)

        data = {
            k: (v if isinstance(v, str) else _json.dumps(v, allow_nan=False))
            for k, v in payload.items()
        }
        return None, (data, files), options, bool(payload.get("stream"))

    def edit(
        self,
        *,
        model: str,
        prompt: Optional[str] = None,
        image: Any = None,
        mask: Any = None,
        images: Any = None,
        response_format: Optional[str] = None,
        stream: Optional[bool] = None,
        **kwargs: Any,
    ) -> Any:
        from melara._rest import send_json, send_sse

        json_body, multipart, options, is_stream = self._prepare_edit(
            model=model,
            prompt=prompt,
            image=image,
            mask=mask,
            images=images,
            response_format=response_format,
            stream=stream,
            kwargs=kwargs,
        )
        sender = send_sse if is_stream else send_json
        return sender(
            self,
            method="POST",
            path="/images/edits",
            operation_id="editImages",
            tag="Images",
            json_body=json_body,
            multipart=multipart,
            options=options,
        )

    async def edit_async(
        self,
        *,
        model: str,
        prompt: Optional[str] = None,
        image: Any = None,
        mask: Any = None,
        images: Any = None,
        response_format: Optional[str] = None,
        stream: Optional[bool] = None,
        **kwargs: Any,
    ) -> Any:
        from melara._rest import send_json_async, send_sse_async

        json_body, multipart, options, is_stream = self._prepare_edit(
            model=model,
            prompt=prompt,
            image=image,
            mask=mask,
            images=images,
            response_format=response_format,
            stream=stream,
            kwargs=kwargs,
        )
        sender = send_sse_async if is_stream else send_json_async
        return await sender(
            self,
            method="POST",
            path="/images/edits",
            operation_id="editImages",
            tag="Images",
            json_body=json_body,
            multipart=multipart,
            options=options,
        )

    def list_models(self, **kwargs: Any) -> Any:
        from melara._rest import send_json, split_options

        extra, options = split_options(kwargs)
        if extra:
            raise ValueError(messages.MODEL_LIST_NO_QUERY)
        return send_json(
            self,
            method="GET",
            path="/images/models",
            operation_id="listImageModels",
            tag="Images",
            options=options,
        )

    async def list_models_async(self, **kwargs: Any) -> Any:
        from melara._rest import send_json_async, split_options

        extra, options = split_options(kwargs)
        if extra:
            raise ValueError(messages.MODEL_LIST_NO_QUERY)
        return await send_json_async(
            self,
            method="GET",
            path="/images/models",
            operation_id="listImageModels",
            tag="Images",
            options=options,
        )


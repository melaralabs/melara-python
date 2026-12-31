from .basesdk import BaseSDK
import httpx
from melara.locales import en as messages
from melara import components, errors, operations, utils
from melara._hooks import HookContext
from melara.types import OptionalNullable, UNSET
from melara.utils import get_security_from_env
from melara.utils.unmarshal_json_response import unmarshal_json_response
from typing import Any, Iterable, List, Mapping, Optional, Union
from melara._rest import send_json, send_json_async, split_options


class TTS(BaseSDK):
    r"""Text-to-speech endpoints"""

    def create_speech(
        self,
        *,
        input: Union[components.SpeechInput, components.SpeechInputTypedDict],
        model: str,
        app_url: Optional[str] = None,
        app_name: Optional[str] = None,
        
        input_references: Optional[
            Union[
                Iterable[components.SpeechInputReference],
                Iterable[components.SpeechInputReferenceTypedDict],
            ]
        ] = None,
        instructions: Optional[str] = None,
        output_delivery: Optional[components.SpeechRequestOutputDelivery] = None,
        response_format: Optional[components.SpeechRequestResponseFormat] = "pcm",
        session_id: Optional[str] = None,
        speed: Optional[float] = None,
        trace: Optional[
            Union[components.TraceConfig, components.TraceConfigTypedDict]
        ] = None,
        user: Optional[str] = None,
        guardrails: Optional[List[str]] = None,
        voice: Optional[str] = None,
        retries: OptionalNullable[utils.RetryConfig] = UNSET,
        server_url: Optional[str] = None,
        timeout_ms: Optional[int] = None,
        http_headers: Optional[Mapping[str, str]] = None,
    ) -> httpx.Response:
        r"""Create speech

        Synthesizes audio from the input text. Returns a raw audio bytestream in the requested format (e.g. mp3, pcm, wav).

        :param input: Text to synthesize, or a list of turns for multi-speaker input. Each turn has its own text, voice, and instructions. Multi-speaker input is supported by Gemini TTS models and by Fish Audio models other than S1.
        :param model: TTS model identifier
        :param app_url: The app URL sent with request attribution.

        :param app_name: The app name sent with request attribution.
        :param input_references: Reference content for stateless voice cloning or voice design. Audio mode: one to three `input_audio` parts, each optionally paired with a `text` part carrying its transcript (a single clip accepts its transcript before or after it; with multiple clips each transcript immediately follows its clip); only routed to endpoints that support voice cloning (and multiple references when more than one part is sent). Image mode: exactly one `image_url` part; only routed to endpoints that support image references. The two modes cannot be mixed. An empty array is treated as no reference.
        :param instructions: Delivery instructions for the whole request, such as tone, pacing, or emotion. Supported by gpt-4o-mini-tts, Gemini TTS, and Fish Audio models. Ignored by other models.
        :param response_format: Audio output format
        :param session_id: A unique identifier for grouping related requests (e.g., a conversation or agent workflow). Used for observability grouping in Broadcast and private logging; never sent upstream. If provided in both the request body and the x-session-id header, the body value takes precedence. Maximum of 256 characters.
        :param speed: Playback speed multiplier. Honored by models that support it (e.g. TTS models with speed control). Other models either ignore it or return a 400 for a non-default value when the model has no speed control.
        :param trace: Metadata for observability and tracing. Known keys (trace_id, trace_name, span_name, generation_name, parent_span_id) have special handling. Additional keys are passed through as custom metadata to configured broadcast destinations.
        :param user: A unique identifier representing your end-user. Forwarded to Broadcast and private logging as the end-user id; never sent upstream.
        :param voice: Voice identifier (model-specific).
        :param retries: Override the default retry configuration for this method
        :param server_url: Override the default server URL for this method
        :param timeout_ms: Override the default request timeout configuration for this method in milliseconds
        :param http_headers: Additional headers to set or replace on requests.
        """
        if output_delivery is not None and output_delivery not in ("stream", "url"):
            raise ValueError(messages.OUTPUT_DELIVERY_INVALID)
        base_url = None
        url_variables = None
        if timeout_ms is None:
            timeout_ms = self.sdk_configuration.timeout_ms

        if server_url is not None:
            base_url = server_url
        else:
            base_url = self._get_url(base_url, url_variables)

        request = operations.CreateAudioSpeechRequest(
            app_url=app_url,
            app_name=app_name,
            
            speech_request=components.SpeechRequest(
                input=utils.get_pydantic_model(input, components.SpeechInput),
                input_references=utils.get_pydantic_model(
                    input_references, Optional[List[components.SpeechInputReference]]
                ),
                instructions=instructions,
                model=model,
                output_delivery=output_delivery,
                response_format=response_format,
                session_id=session_id,
                speed=speed,
                trace=utils.get_pydantic_model(trace, Optional[components.TraceConfig]),
                user=user,
                guardrails=guardrails,
                voice=voice,
            ),
        )

        req = self._build_request(
            method="POST",
            path="/audio/speech",
            base_url=base_url,
            url_variables=url_variables,
            request=request,
            request_body_required=True,
            request_has_path_params=False,
            request_has_query_params=True,
            user_agent_header="user-agent",
            accept_header_value="audio/*, application/json;q=0.9" if output_delivery == "url" else "audio/*",
            http_headers=http_headers,
            _globals=operations.CreateAudioSpeechGlobals(
                app_url=self.sdk_configuration.globals.app_url,
                app_name=self.sdk_configuration.globals.app_name,
                
            ),
            security=self.sdk_configuration.security,
            get_serialized_body=lambda: utils.serialize_request_body(
                request.speech_request, False, False, "json", components.SpeechRequest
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
                operation_id="createAudioSpeech",
                oauth2_scopes=None,
                security_source=get_security_from_env(
                    self.sdk_configuration.security, components.Security
                ),
                tags=["TTS"],
                extensions=None,
            ),
            request=req,
            is_error_status_code=lambda c: utils.match_status_codes(["4XX", "5XX"], c),
            stream=True,
            retry_config=retry_config,
        )

        response_data: Any = None
        if utils.match_response(http_res, "200", "audio/*"):
            return http_res
        if output_delivery == "url" and utils.match_response(http_res, "200", "application/json"):
            http_res.read()
            return http_res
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
        if utils.match_response(http_res, "503", "application/json"):
            http_res_text = utils.stream_to_text(http_res)
            response_data = unmarshal_json_response(
                errors.ServiceUnavailableResponseErrorData, http_res, http_res_text
            )
            raise errors.ServiceUnavailableResponseError(
                response_data, http_res, http_res_text
            )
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

    async def create_speech_async(
        self,
        *,
        input: Union[components.SpeechInput, components.SpeechInputTypedDict],
        model: str,
        app_url: Optional[str] = None,
        app_name: Optional[str] = None,
        
        input_references: Optional[
            Union[
                Iterable[components.SpeechInputReference],
                Iterable[components.SpeechInputReferenceTypedDict],
            ]
        ] = None,
        instructions: Optional[str] = None,
        output_delivery: Optional[components.SpeechRequestOutputDelivery] = None,
        response_format: Optional[components.SpeechRequestResponseFormat] = "pcm",
        session_id: Optional[str] = None,
        speed: Optional[float] = None,
        trace: Optional[
            Union[components.TraceConfig, components.TraceConfigTypedDict]
        ] = None,
        user: Optional[str] = None,
        guardrails: Optional[List[str]] = None,
        voice: Optional[str] = None,
        retries: OptionalNullable[utils.RetryConfig] = UNSET,
        server_url: Optional[str] = None,
        timeout_ms: Optional[int] = None,
        http_headers: Optional[Mapping[str, str]] = None,
    ) -> httpx.Response:
        r"""Create speech

        Synthesizes audio from the input text. Returns a raw audio bytestream in the requested format (e.g. mp3, pcm, wav).

        :param input: Text to synthesize, or a list of turns for multi-speaker input. Each turn has its own text, voice, and instructions. Multi-speaker input is supported by Gemini TTS models and by Fish Audio models other than S1.
        :param model: TTS model identifier
        :param app_url: The app URL sent with request attribution.

        :param app_name: The app name sent with request attribution.
        :param input_references: Reference content for stateless voice cloning or voice design. Audio mode: one to three `input_audio` parts, each optionally paired with a `text` part carrying its transcript (a single clip accepts its transcript before or after it; with multiple clips each transcript immediately follows its clip); only routed to endpoints that support voice cloning (and multiple references when more than one part is sent). Image mode: exactly one `image_url` part; only routed to endpoints that support image references. The two modes cannot be mixed. An empty array is treated as no reference.
        :param instructions: Delivery instructions for the whole request, such as tone, pacing, or emotion. Supported by gpt-4o-mini-tts, Gemini TTS, and Fish Audio models. Ignored by other models.
        :param response_format: Audio output format
        :param session_id: A unique identifier for grouping related requests (e.g., a conversation or agent workflow). Used for observability grouping in Broadcast and private logging; never sent upstream. If provided in both the request body and the x-session-id header, the body value takes precedence. Maximum of 256 characters.
        :param speed: Playback speed multiplier. Honored by models that support it (e.g. TTS models with speed control). Other models either ignore it or return a 400 for a non-default value when the model has no speed control.
        :param trace: Metadata for observability and tracing. Known keys (trace_id, trace_name, span_name, generation_name, parent_span_id) have special handling. Additional keys are passed through as custom metadata to configured broadcast destinations.
        :param user: A unique identifier representing your end-user. Forwarded to Broadcast and private logging as the end-user id; never sent upstream.
        :param voice: Voice identifier (model-specific).
        :param retries: Override the default retry configuration for this method
        :param server_url: Override the default server URL for this method
        :param timeout_ms: Override the default request timeout configuration for this method in milliseconds
        :param http_headers: Additional headers to set or replace on requests.
        """
        if output_delivery is not None and output_delivery not in ("stream", "url"):
            raise ValueError(messages.OUTPUT_DELIVERY_INVALID)
        base_url = None
        url_variables = None
        if timeout_ms is None:
            timeout_ms = self.sdk_configuration.timeout_ms

        if server_url is not None:
            base_url = server_url
        else:
            base_url = self._get_url(base_url, url_variables)

        request = operations.CreateAudioSpeechRequest(
            app_url=app_url,
            app_name=app_name,
            
            speech_request=components.SpeechRequest(
                input=utils.get_pydantic_model(input, components.SpeechInput),
                input_references=utils.get_pydantic_model(
                    input_references, Optional[List[components.SpeechInputReference]]
                ),
                instructions=instructions,
                model=model,
                output_delivery=output_delivery,
                response_format=response_format,
                session_id=session_id,
                speed=speed,
                trace=utils.get_pydantic_model(trace, Optional[components.TraceConfig]),
                user=user,
                guardrails=guardrails,
                voice=voice,
            ),
        )

        req = self._build_request_async(
            method="POST",
            path="/audio/speech",
            base_url=base_url,
            url_variables=url_variables,
            request=request,
            request_body_required=True,
            request_has_path_params=False,
            request_has_query_params=True,
            user_agent_header="user-agent",
            accept_header_value="audio/*, application/json;q=0.9" if output_delivery == "url" else "audio/*",
            http_headers=http_headers,
            _globals=operations.CreateAudioSpeechGlobals(
                app_url=self.sdk_configuration.globals.app_url,
                app_name=self.sdk_configuration.globals.app_name,
                
            ),
            security=self.sdk_configuration.security,
            get_serialized_body=lambda: utils.serialize_request_body(
                request.speech_request, False, False, "json", components.SpeechRequest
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
                operation_id="createAudioSpeech",
                oauth2_scopes=None,
                security_source=get_security_from_env(
                    self.sdk_configuration.security, components.Security
                ),
                tags=["TTS"],
                extensions=None,
            ),
            request=req,
            is_error_status_code=lambda c: utils.match_status_codes(["4XX", "5XX"], c),
            stream=True,
            retry_config=retry_config,
        )

        response_data: Any = None
        if utils.match_response(http_res, "200", "audio/*"):
            return http_res
        if output_delivery == "url" and utils.match_response(http_res, "200", "application/json"):
            await http_res.aread()
            return http_res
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
        if utils.match_response(http_res, "503", "application/json"):
            http_res_text = await utils.stream_to_text_async(http_res)
            response_data = unmarshal_json_response(
                errors.ServiceUnavailableResponseErrorData, http_res, http_res_text
            )
            raise errors.ServiceUnavailableResponseError(
                response_data, http_res, http_res_text
            )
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

    def list_models(self, **kwargs: Any) -> Any:
        extra, options = split_options(kwargs)
        if extra:
            raise ValueError(messages.MODEL_LIST_NO_QUERY)
        return send_json(
            self,
            method="GET",
            path="/audio/speech/models",
            operation_id="listSpeechModels",
            tag="TTS",
            options=options,
        )

    async def list_models_async(self, **kwargs: Any) -> Any:
        extra, options = split_options(kwargs)
        if extra:
            raise ValueError(messages.MODEL_LIST_NO_QUERY)
        return await send_json_async(
            self,
            method="GET",
            path="/audio/speech/models",
            operation_id="listSpeechModels",
            tag="TTS",
            options=options,
        )

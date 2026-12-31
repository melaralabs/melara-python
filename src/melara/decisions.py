from typing import Any, Mapping, Sequence

from melara._rest import require_non_empty_str, send_json, send_json_async, split_options
from melara.basesdk import BaseSDK
from melara.locales import en as messages


class Decisions(BaseSDK):
    def create(
        self,
        *,
        model: str,
        input: Any,
        questions: Sequence[Mapping[str, Any]],
        **kwargs: Any,
    ) -> Any:
        require_non_empty_str(model, "model")
        if not isinstance(questions, Sequence) or isinstance(questions, (str, bytes)) or not questions:
            raise ValueError(messages.DECISIONS_QUESTIONS_REQUIRED)
        fields, options = split_options(kwargs)
        body = {**fields, "model": model, "input": input, "questions": list(questions)}
        return send_json(
            self,
            method="POST",
            path="/decisions",
            operation_id="createDecision",
            tag="Decisions",
            json_body=body,
            options=options,
        )

    async def create_async(
        self,
        *,
        model: str,
        input: Any,
        questions: Sequence[Mapping[str, Any]],
        **kwargs: Any,
    ) -> Any:
        require_non_empty_str(model, "model")
        if not isinstance(questions, Sequence) or isinstance(questions, (str, bytes)) or not questions:
            raise ValueError(messages.DECISIONS_QUESTIONS_REQUIRED)
        fields, options = split_options(kwargs)
        body = {**fields, "model": model, "input": input, "questions": list(questions)}
        return await send_json_async(
            self,
            method="POST",
            path="/decisions",
            operation_id="createDecision",
            tag="Decisions",
            json_body=body,
            options=options,
        )

    def systemone(
        self,
        *,
        model: str,
        state: Any,
        questions: Mapping[str, Any],
        **kwargs: Any,
    ) -> Any:
        require_non_empty_str(model, "model")
        if not isinstance(questions, Mapping) or not questions:
            raise ValueError(messages.DECISIONS_QUESTIONS_REQUIRED)
        fields, options = split_options(kwargs)
        if fields.get("stream"):
            raise ValueError(messages.INVALID_VALUE.format(name="stream"))
        body = {**fields, "model": model, "state": state, "questions": dict(questions)}
        return send_json(
            self,
            method="POST",
            path="/systemone",
            operation_id="createSystemOneDecision",
            tag="Decisions",
            json_body=body,
            options=options,
        )

    async def systemone_async(
        self,
        *,
        model: str,
        state: Any,
        questions: Mapping[str, Any],
        **kwargs: Any,
    ) -> Any:
        require_non_empty_str(model, "model")
        if not isinstance(questions, Mapping) or not questions:
            raise ValueError(messages.DECISIONS_QUESTIONS_REQUIRED)
        fields, options = split_options(kwargs)
        if fields.get("stream"):
            raise ValueError(messages.INVALID_VALUE.format(name="stream"))
        body = {**fields, "model": model, "state": state, "questions": dict(questions)}
        return await send_json_async(
            self,
            method="POST",
            path="/systemone",
            operation_id="createSystemOneDecision",
            tag="Decisions",
            json_body=body,
            options=options,
        )

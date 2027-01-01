from __future__ import annotations
from .preferredmaxlatency import PreferredMaxLatency, PreferredMaxLatencyTypedDict
from .preferredminthroughput import (
    PreferredMinThroughput,
    PreferredMinThroughputTypedDict,
)
from .provideroptions import ProviderOptions, ProviderOptionsTypedDict
from .quantization import Quantization
from melara.types import (
    BaseModel,
    Nullable,
    OptionalNullable,
    UNSET,
    UNSET_SENTINEL,
    UnrecognizedStr,
)
from melara.types.basemodel import Unset
from melara.locales import en as messages
from pydantic import StrictBool, model_serializer, model_validator
from typing import Any, List, Literal, Mapping, Optional, Union
from typing_extensions import NotRequired, TypedDict


DataCollection = Union[
    Literal[
        "deny",
        "allow",
    ],
    UnrecognizedStr,
]
r"""Data collection setting. If no available model provider meets the requirement, your request will return an error.
- allow: (default) allow providers which store user data non-transiently and may train on it

- deny: use only providers which do not collect user data.
"""


class MaxPriceTypedDict(TypedDict):
    r"""The object specifying the maximum price you want to pay for this request. USD price per million tokens, for prompt and completion."""

    audio: NotRequired[str]
    r"""Maximum price in USD per audio unit"""
    completion: NotRequired[str]
    r"""Maximum price in USD per million completion tokens"""
    image: NotRequired[str]
    r"""Maximum price in USD per image"""
    prompt: NotRequired[str]
    r"""Maximum price in USD per million prompt tokens"""
    request: NotRequired[str]
    r"""Maximum price in USD per request"""


class MaxPrice(BaseModel):
    r"""The object specifying the maximum price you want to pay for this request. USD price per million tokens, for prompt and completion."""

    audio: Optional[str] = None
    r"""Maximum price in USD per audio unit"""

    completion: Optional[str] = None
    r"""Maximum price in USD per million completion tokens"""

    image: Optional[str] = None
    r"""Maximum price in USD per image"""

    prompt: Optional[str] = None
    r"""Maximum price in USD per million prompt tokens"""

    request: Optional[str] = None
    r"""Maximum price in USD per request"""

    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(["audio", "completion", "image", "prompt", "request"])
        serialized = handler(self)
        m = {}

        for n, f in type(self).model_fields.items():
            k = f.alias or n
            val = serialized.get(k, serialized.get(n))

            if val != UNSET_SENTINEL:
                if val is not None or k not in optional_fields:
                    m[k] = val

        return m


class ProviderPreferencesTypedDict(TypedDict):
    r"""Request constraints and data policy."""

    data_collection: NotRequired[Nullable[DataCollection]]
    r"""Data collection setting. If no available model provider meets the requirement, your request will return an error.
    - allow: (default) allow providers which store user data non-transiently and may train on it

    - deny: use only providers which do not collect user data.
    """
    enforce_distillable_text: NotRequired[Nullable[bool]]
    r"""Whether to restrict routing to only models that allow text distillation. When true, only models where the author has allowed distillation will be used."""
    max_price: NotRequired[MaxPriceTypedDict]
    r"""The object specifying the maximum price you want to pay for this request. USD price per million tokens, for prompt and completion."""
    options: NotRequired[ProviderOptionsTypedDict]
    r"""Provider-specific options keyed by provider slug. Only options for the matched provider are forwarded; the rest are ignored. Unrecognized keys are silently dropped."""
    preferred_max_latency: NotRequired[Nullable[PreferredMaxLatencyTypedDict]]
    r"""Preferred maximum latency (in seconds). Can be a number (applies to p50) or an object with percentile-specific cutoffs. Endpoints above the threshold(s) may still be used, but are deprioritized in routing. When using fallback models, this may cause a fallback model to be used instead of the primary model if it meets the threshold."""
    preferred_min_throughput: NotRequired[Nullable[PreferredMinThroughputTypedDict]]
    r"""Preferred minimum throughput (in tokens per second). Can be a number (applies to p50) or an object with percentile-specific cutoffs. Endpoints below the threshold(s) may still be used, but are deprioritized in routing. When using fallback models, this may cause a fallback model to be used instead of the primary model if it meets the threshold."""
    quantizations: NotRequired[Nullable[List[Quantization]]]
    r"""A list of quantization levels to filter the provider by."""
    require_parameters: NotRequired[Nullable[bool]]
    r"""Whether to filter providers to only those that support the parameters you've provided. If this setting is omitted or set to false, then providers will receive only the parameters they support, and ignore the rest."""
    zdr: NotRequired[Nullable[Union[StrictBool, Literal["verified"]]]]
    r"""Whether to restrict routing to ZDR (Zero Data Retention) endpoints. Use true for ZDR endpoints, or "verified" to require Verified ZDR endpoints."""
    verified_zdr: NotRequired[Nullable[StrictBool]]
    r"""Whether to restrict routing to Verified ZDR endpoints only."""


class ProviderPreferences(BaseModel):
    r"""Request constraints and data policy."""

    data_collection: OptionalNullable[DataCollection] = UNSET
    r"""Data collection setting. If no available model provider meets the requirement, your request will return an error.
    - allow: (default) allow providers which store user data non-transiently and may train on it

    - deny: use only providers which do not collect user data.
    """

    enforce_distillable_text: OptionalNullable[bool] = UNSET
    r"""Whether to restrict routing to only models that allow text distillation. When true, only models where the author has allowed distillation will be used."""

    max_price: Optional[MaxPrice] = None
    r"""The object specifying the maximum price you want to pay for this request. USD price per million tokens, for prompt and completion."""

    options: Optional[ProviderOptions] = None
    r"""Provider-specific options keyed by provider slug. Only options for the matched provider are forwarded; the rest are ignored. Unrecognized keys are silently dropped."""

    preferred_max_latency: OptionalNullable[PreferredMaxLatency] = UNSET
    r"""Preferred maximum latency (in seconds). Can be a number (applies to p50) or an object with percentile-specific cutoffs. Endpoints above the threshold(s) may still be used, but are deprioritized in routing. When using fallback models, this may cause a fallback model to be used instead of the primary model if it meets the threshold."""

    preferred_min_throughput: OptionalNullable[PreferredMinThroughput] = UNSET
    r"""Preferred minimum throughput (in tokens per second). Can be a number (applies to p50) or an object with percentile-specific cutoffs. Endpoints below the threshold(s) may still be used, but are deprioritized in routing. When using fallback models, this may cause a fallback model to be used instead of the primary model if it meets the threshold."""

    quantizations: OptionalNullable[List[Quantization]] = UNSET
    r"""A list of quantization levels to filter the provider by."""

    require_parameters: OptionalNullable[bool] = UNSET
    r"""Whether to filter providers to only those that support the parameters you've provided. If this setting is omitted or set to false, then providers will receive only the parameters they support, and ignore the rest."""

    zdr: OptionalNullable[Union[StrictBool, Literal["verified"]]] = UNSET
    r"""Whether to restrict routing to ZDR (Zero Data Retention) endpoints. Use true for ZDR endpoints, or "verified" to require Verified ZDR endpoints."""

    verified_zdr: OptionalNullable[StrictBool] = UNSET
    r"""Whether to restrict routing to Verified ZDR endpoints only."""

    @model_validator(mode="before")
    @classmethod
    def _normalize_verified_zdr_alias(cls, data: Any) -> Any:
        if not isinstance(data, Mapping) or "verifiedZdr" not in data:
            return data
        copied = dict(data)
        camel = copied.pop("verifiedZdr")
        if isinstance(camel, Unset):
            return copied
        if "verified_zdr" in copied and not isinstance(copied["verified_zdr"], Unset):
            snake = copied["verified_zdr"]
            if type(camel) is not type(snake) or camel != snake:
                raise ValueError(messages.INVALID_VALUE.format(name="verified_zdr"))
        else:
            copied["verified_zdr"] = camel
        return copied

    @model_serializer(mode="wrap")
    def serialize_model(self, handler):
        optional_fields = set(
            [
                "data_collection",
                "enforce_distillable_text",
                "max_price",
                "options",
                "preferred_max_latency",
                "preferred_min_throughput",
                "quantizations",
                "require_parameters",
                "zdr",
                "verified_zdr",
            ]
        )
        nullable_fields = set(
            [
                "data_collection",
                "enforce_distillable_text",
                "preferred_max_latency",
                "preferred_min_throughput",
                "quantizations",
                "require_parameters",
            ]
        )
        serialized = handler(self)
        m = {}

        for n, f in type(self).model_fields.items():
            k = f.alias or n
            val = serialized.get(k, serialized.get(n))
            is_nullable_and_explicitly_set = (
                k in nullable_fields
                and (self.__pydantic_fields_set__.intersection({n}))  # pylint: disable=no-member
            )

            if val != UNSET_SENTINEL:
                if (
                    val is not None
                    or k not in optional_fields
                    or is_nullable_and_explicitly_set
                ):
                    m[k] = val

        return m

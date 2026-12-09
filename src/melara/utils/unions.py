from melara.locales import en as messages
from typing import Any

from pydantic import BaseModel, TypeAdapter, ValidationError


def parse_open_union(
    v: Any,
    *,
    disc_key: str,
    variants: dict[str, Any],
    unknown_cls: type,
    union_name: str,
) -> Any:
    """Parse an open discriminated union value with forward-compatibility.

    Known discriminator values are dispatched to their variant types.
    Unknown discriminator values , or known discriminator values whose
    payload fails variant validation (e.g. a partial variant emitted by a
    newer server) , produce an instance of the fallback class, preserving
    the raw payload for inspection.

    Non-dict values and dicts missing the discriminator deliberately raise
    instead of falling back, so pydantic can try sibling branches of an
    enclosing union (e.g. None in Optional[...]).
    """
    if isinstance(v, BaseModel):
        return v
    if not isinstance(v, dict) or disc_key not in v:
        raise ValueError(messages.EXPECTED_OBJECT_WITH_FIELD.format(value0=union_name, value1=disc_key))
    disc = v[disc_key]
    variant_cls = variants.get(disc)
    if variant_cls is not None:
        try:
            if isinstance(variant_cls, type) and issubclass(variant_cls, BaseModel):
                return variant_cls.model_validate(v)
            return TypeAdapter(variant_cls).validate_python(v)
        except ValidationError:
            return unknown_cls(raw=v)
    return unknown_cls(raw=v)

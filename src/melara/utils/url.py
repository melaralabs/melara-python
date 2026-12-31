from decimal import Decimal
import re
from typing import (
    Any,
    Dict,
    get_type_hints,
    List,
    Optional,
    Union,
    get_args,
    get_origin,
)
from urllib.parse import quote, unquote
from pydantic import BaseModel
from pydantic.fields import FieldInfo

from melara.locales import en as messages
from .metadata import (
    PathParamMetadata,
    find_field_metadata,
)
from .values import (
    _get_serialized_params,
    _is_set,
    _populate_from_globals,
    _val_to_string,
)

_TEMPLATE_PARAM_RE = re.compile(r"\{([^{}]+)\}")


def _encode_path_param(value: str) -> str:
    if value in (".", ".."):
        raise ValueError(messages.INVALID_PATH_PARAM)
    return quote(value, safe="")


def generate_url(
    server_url: str,
    path: str,
    path_params: Any,
    gbls: Optional[Any] = None,
) -> str:
    path_param_values: Dict[str, str] = {}

    globals_already_populated = _populate_path_params(
        path_params, gbls, path_param_values, []
    )
    if _is_set(gbls):
        _populate_path_params(gbls, None, path_param_values, globals_already_populated)

    for key, value in path_param_values.items():
        path = path.replace("{" + key + "}", value, 1)

    return remove_suffix(server_url, "/") + path


def _populate_path_params(
    path_params: Any,
    gbls: Any,
    path_param_values: Dict[str, str],
    skip_fields: List[str],
) -> List[str]:
    globals_already_populated: List[str] = []

    if not isinstance(path_params, BaseModel):
        return globals_already_populated

    path_param_fields: Dict[str, FieldInfo] = path_params.__class__.model_fields
    path_param_field_types = get_type_hints(path_params.__class__)
    for name in path_param_fields:
        if name in skip_fields:
            continue

        field = path_param_fields[name]

        param_metadata = find_field_metadata(field, PathParamMetadata)
        if param_metadata is None:
            continue

        param = getattr(path_params, name) if _is_set(path_params) else None
        param, global_found = _populate_from_globals(
            name, param, PathParamMetadata, gbls
        )
        if global_found:
            globals_already_populated.append(name)

        if not _is_set(param):
            continue

        f_name = field.alias if field.alias is not None else name
        serialization = param_metadata.serialization
        if serialization is not None:
            serialized_params = _get_serialized_params(
                param_metadata, f_name, param, path_param_field_types[name]
            )
            for key, value in serialized_params.items():
                path_param_values[key] = _encode_path_param(value)
        else:
            pp_vals: List[str] = []
            if param_metadata.style == "simple":
                if isinstance(param, List):
                    for pp_val in param:
                        if not _is_set(pp_val):
                            continue
                        pp_vals.append(_encode_path_param(_val_to_string(pp_val)))
                    path_param_values[f_name] = ",".join(pp_vals)
                elif isinstance(param, Dict):
                    for pp_key in param:
                        if not _is_set(param[pp_key]):
                            continue
                        encoded_key = _encode_path_param(str(pp_key))
                        encoded_val = _encode_path_param(_val_to_string(param[pp_key]))
                        if param_metadata.explode:
                            pp_vals.append(f"{encoded_key}={encoded_val}")
                        else:
                            pp_vals.append(f"{encoded_key},{encoded_val}")
                    path_param_values[f_name] = ",".join(pp_vals)
                elif not isinstance(param, (str, int, float, complex, bool, Decimal)):
                    param_fields: Dict[str, FieldInfo] = param.__class__.model_fields
                    for name in param_fields:
                        param_field = param_fields[name]

                        param_value_metadata = find_field_metadata(
                            param_field, PathParamMetadata
                        )
                        if param_value_metadata is None:
                            continue

                        param_name = (
                            param_field.alias if param_field.alias is not None else name
                        )

                        param_field_val = getattr(param, name)
                        if not _is_set(param_field_val):
                            continue
                        encoded_name = _encode_path_param(param_name)
                        encoded_val = _encode_path_param(_val_to_string(param_field_val))
                        if param_metadata.explode:
                            pp_vals.append(f"{encoded_name}={encoded_val}")
                        else:
                            pp_vals.append(f"{encoded_name},{encoded_val}")
                    path_param_values[f_name] = ",".join(pp_vals)
                elif _is_set(param):
                    path_param_values[f_name] = _encode_path_param(_val_to_string(param))

    return globals_already_populated


def is_optional(field):
    return get_origin(field) is Union and type(None) in get_args(field)


def _has_disallowed_control_or_space(value: str) -> bool:
    return any(ch.isspace() or ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in value)


def _has_dot_segment(value: str) -> bool:
    candidate = value
    for _ in range(3):
        if any(seg in (".", "..") for seg in candidate.split("/")):
            return True
        decoded = unquote(candidate)
        if decoded == candidate:
            return False
        candidate = decoded
    return any(seg in (".", "..") for seg in candidate.split("/"))


def template_url(url_with_params: str, params: Dict[str, str]) -> str:
    if not params:
        return url_with_params

    scheme_sep = url_with_params.find("://")
    if scheme_sep != -1:
        after_scheme = scheme_sep + 3
        path_candidates = [
            pos for pos in (
                url_with_params.find("/", after_scheme),
                url_with_params.find("?", after_scheme),
                url_with_params.find("#", after_scheme),
            )
            if pos != -1
        ]
        authority_end = min(path_candidates) if path_candidates else len(url_with_params)
        qf_candidates = [
            pos for pos in (
                url_with_params.find("?", after_scheme),
                url_with_params.find("#", after_scheme),
            )
            if pos != -1
        ]
        query_or_frag_start = min(qf_candidates) if qf_candidates else len(url_with_params)
    else:
        authority_end = -1
        query_or_frag_start = -1

    def _replace(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in params:
            return match.group(0)
        value = params[key]
        if authority_end == -1:
            if value in (".", "..") or _has_disallowed_control_or_space(value):
                raise ValueError(messages.INVALID_URL_VARIABLE)
            return value
        if match.start() < authority_end:
            if (
                value in (".", "..")
                or any(ch in value for ch in "/?#@\\%")
                or _has_disallowed_control_or_space(value)
            ):
                raise ValueError(messages.INVALID_URL_VARIABLE)
            return value
        if match.start() >= query_or_frag_start:
            return _encode_path_param(value)
        if (
            value in (".", "..")
            or any(ch in value for ch in "?#\\")
            or _has_disallowed_control_or_space(value)
            or _has_dot_segment(value)
        ):
            raise ValueError(messages.INVALID_PATH_PARAM)
        return value

    return _TEMPLATE_PARAM_RE.sub(_replace, url_with_params)


def remove_suffix(input_string, suffix):
    if suffix and input_string.endswith(suffix):
        return input_string[: -len(suffix)]
    return input_string

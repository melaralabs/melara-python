from collections import OrderedDict
import threading
from typing import Any, Callable, Literal, Optional, Tuple, get_args, get_origin

SERIALIZER_MODEL_CACHE_SIZE = 1024

_lock = threading.Lock()
_cache: "OrderedDict[Tuple[Any, ...], Any]" = OrderedDict()


def _cache_key_for_type(typ: Any) -> Optional[Tuple[Any, ...]]:
    origin = get_origin(typ)
    if origin is None:
        key: Tuple[Any, ...] = ("raw", type(typ), typ)
    elif origin is Literal:
        args = tuple(("lit", type(arg), arg) for arg in get_args(typ))
        key = ("literal", args)
    else:
        children = []
        for arg in get_args(typ):
            child = _cache_key_for_type(arg)
            if child is None:
                return None
            children.append(child)
        # Tuple order keeps Union[A, B] distinct from Union[B, A].
        key = ("generic", origin, tuple(children))
    try:
        hash(key)
    except TypeError:
        return None
    return key


def get_wrapper_model(name: str, typ: Any, factory: Callable[[], Any]) -> Any:
    subkey = _cache_key_for_type(typ)
    if subkey is None:
        return factory()
    cache_key = (name, subkey)
    with _lock:
        cached = _cache.get(cache_key)
        if cached is not None:
            _cache.move_to_end(cache_key)
            return cached
    model = factory()
    with _lock:
        existing = _cache.get(cache_key)
        if existing is not None:
            _cache.move_to_end(cache_key)
            return existing
        _cache[cache_key] = model
        while len(_cache) > SERIALIZER_MODEL_CACHE_SIZE:
            _cache.popitem(last=False)
    return model


def clear_serializer_cache() -> None:
    with _lock:
        _cache.clear()

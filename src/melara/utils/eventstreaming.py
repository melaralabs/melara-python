import re
import json
from dataclasses import dataclass, asdict
from typing import (
    Any,
    Callable,
    Generic,
    List,
    TypeVar,
    Optional,
    Generator,
    AsyncGenerator,
    Tuple,
)
import httpx
from melara import errors
from melara.locales import en as messages
from melara.utils.error_mapping import build_inline_stream_error, unwrap_error_holder

T = TypeVar("T")


class EventStream(Generic[T]):
    # Holds a reference to the SDK client to avoid it being garbage collected
    # and cause termination of the underlying httpx client.
    client_ref: Optional[object]
    response: httpx.Response
    generator: Generator[T, None, None]
    _closed: bool
    sentinel_received: bool

    def __init__(
        self,
        response: httpx.Response,
        decoder: Callable[[str], T],
        sentinel: Optional[str] = None,
        client_ref: Optional[object] = None,
        data_required: bool = True,
        require_sentinel: bool = False,
    ):
        self.response = response
        self.sentinel_received = False
        self.generator = stream_events(
            response,
            decoder,
            sentinel,
            data_required=data_required,
            require_sentinel=require_sentinel,
            on_sentinel=self._mark_sentinel,
        )
        self.client_ref = client_ref
        self._closed = False

    def _mark_sentinel(self) -> None:
        self.sentinel_received = True

    def __iter__(self):
        return self

    def __next__(self):
        if self._closed:
            raise StopIteration
        return next(self.generator)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def close(self):
        self._closed = True
        try:
            self.generator.close()
        except ValueError:
            pass
        finally:
            self.response.close()


class EventStreamAsync(Generic[T]):
    # Holds a reference to the SDK client to avoid it being garbage collected
    # and cause termination of the underlying httpx client.
    client_ref: Optional[object]
    response: httpx.Response
    generator: AsyncGenerator[T, None]
    _closed: bool
    sentinel_received: bool

    def __init__(
        self,
        response: httpx.Response,
        decoder: Callable[[str], T],
        sentinel: Optional[str] = None,
        client_ref: Optional[object] = None,
        data_required: bool = True,
        require_sentinel: bool = False,
    ):
        self.response = response
        self.sentinel_received = False
        self.generator = stream_events_async(
            response,
            decoder,
            sentinel,
            data_required=data_required,
            require_sentinel=require_sentinel,
            on_sentinel=self._mark_sentinel,
        )
        self.client_ref = client_ref
        self._closed = False

    def _mark_sentinel(self) -> None:
        self.sentinel_received = True

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self._closed:
            raise StopAsyncIteration
        return await self.generator.__anext__()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def close(self):
        self._closed = True
        try:
            await self.generator.aclose()
        except RuntimeError:
            pass
        finally:
            await self.response.aclose()


@dataclass
class ServerEvent:
    id: Optional[str] = None
    event: Optional[str] = None
    data: Any = None
    retry: Optional[int] = None


MESSAGE_BOUNDARIES = [
    b"\r\n\r\n",
    b"\r\n\r",
    b"\r\n\n",
    b"\r\r\n",
    b"\n\r\n",
    b"\r\r",
    b"\n\r",
    b"\n\n",
]
MAX_BOUNDARY_LEN = max(len(b) for b in MESSAGE_BOUNDARIES)

UTF8_BOM = b"\xef\xbb\xbf"


async def stream_events_async(
    response: httpx.Response,
    decoder: Callable[[str], T],
    sentinel: Optional[str] = None,
    data_required: bool = True,
    require_sentinel: bool = False,
    on_sentinel: Optional[Callable[[], None]] = None,
) -> AsyncGenerator[T, None]:
    chunks = None
    try:
        buffer = bytearray()
        position = 0
        bom_checked = False
        event_id: Optional[str] = None
        seen_sentinel = False
        chunks = response.aiter_bytes()
        async for chunk in chunks:
            old_len = len(buffer)
            buffer += chunk
            if not bom_checked:
                if buffer.startswith(UTF8_BOM):
                    del buffer[: len(UTF8_BOM)]
                    old_len = 0
                    bom_checked = True
                elif len(buffer) >= len(UTF8_BOM) or not UTF8_BOM.startswith(bytes(buffer)):
                    bom_checked = True
                else:
                    continue
            i = max(position, old_len - MAX_BOUNDARY_LEN + 1)
            while i < len(buffer):
                char = buffer[i : i + 1]
                seq: Optional[bytes] = None
                if char in (b"\r", b"\n"):
                    for boundary in MESSAGE_BOUNDARIES:
                        seq = _peek_sequence(i, buffer, boundary)
                        if seq is not None:
                            break
                if seq is None:
                    i += 1
                    continue
                if i + len(seq) == len(buffer) and seq.endswith(b"\r"):
                    break

                block = buffer[position:i]
                position = i + len(seq)
                i = position
                event, discard, event_id = _parse_event(
                    raw=block,
                    response=response,
                    decoder=decoder,
                    sentinel=sentinel,
                    event_id=event_id,
                    data_required=data_required,
                )
                if event is not None:
                    yield event
                if discard:
                    seen_sentinel = True
                    if on_sentinel is not None:
                        on_sentinel()
                    return

            if position > 0:
                buffer = buffer[position:]
                position = 0

        if not bom_checked and buffer.startswith(UTF8_BOM):
            del buffer[: len(UTF8_BOM)]
        event, discard, _ = _parse_event(
            raw=buffer,
            response=response,
            decoder=decoder,
            sentinel=sentinel,
            event_id=event_id,
            data_required=data_required,
        )
        if event is not None:
            yield event
        if discard:
            seen_sentinel = True
            if on_sentinel is not None:
                on_sentinel()
        elif require_sentinel and sentinel and not seen_sentinel:
            raise errors.MelaraError(
                messages.STREAM_ENDED_BEFORE_SENTINEL.format(value0=sentinel),
                response,
                body="",
            )
    finally:
        aclose: Any = getattr(chunks, "aclose", None) if chunks is not None else None
        if callable(aclose):
            close_coro: Any = aclose()
            await close_coro
        await response.aclose()


def stream_events(
    response: httpx.Response,
    decoder: Callable[[str], T],
    sentinel: Optional[str] = None,
    data_required: bool = True,
    require_sentinel: bool = False,
    on_sentinel: Optional[Callable[[], None]] = None,
) -> Generator[T, None, None]:
    chunks = None
    try:
        buffer = bytearray()
        position = 0
        bom_checked = False
        event_id: Optional[str] = None
        seen_sentinel = False
        chunks = response.iter_bytes()
        for chunk in chunks:
            old_len = len(buffer)
            buffer += chunk
            if not bom_checked:
                if buffer.startswith(UTF8_BOM):
                    del buffer[: len(UTF8_BOM)]
                    old_len = 0
                    bom_checked = True
                elif len(buffer) >= len(UTF8_BOM) or not UTF8_BOM.startswith(bytes(buffer)):
                    bom_checked = True
                else:
                    continue
            i = max(position, old_len - MAX_BOUNDARY_LEN + 1)
            while i < len(buffer):
                char = buffer[i : i + 1]
                seq: Optional[bytes] = None
                if char in (b"\r", b"\n"):
                    for boundary in MESSAGE_BOUNDARIES:
                        seq = _peek_sequence(i, buffer, boundary)
                        if seq is not None:
                            break
                if seq is None:
                    i += 1
                    continue
                if i + len(seq) == len(buffer) and seq.endswith(b"\r"):
                    break

                block = buffer[position:i]
                position = i + len(seq)
                i = position
                event, discard, event_id = _parse_event(
                    raw=block,
                    response=response,
                    decoder=decoder,
                    sentinel=sentinel,
                    event_id=event_id,
                    data_required=data_required,
                )
                if event is not None:
                    yield event
                if discard:
                    seen_sentinel = True
                    if on_sentinel is not None:
                        on_sentinel()
                    return

            if position > 0:
                buffer = buffer[position:]
                position = 0

        if not bom_checked and buffer.startswith(UTF8_BOM):
            del buffer[: len(UTF8_BOM)]
        event, discard, _ = _parse_event(
            raw=buffer,
            response=response,
            decoder=decoder,
            sentinel=sentinel,
            event_id=event_id,
            data_required=data_required,
        )
        if event is not None:
            yield event
        if discard:
            seen_sentinel = True
            if on_sentinel is not None:
                on_sentinel()
        elif require_sentinel and sentinel and not seen_sentinel:
            raise errors.MelaraError(
                messages.STREAM_ENDED_BEFORE_SENTINEL.format(value0=sentinel),
                response,
                body="",
            )
    finally:
        close: Any = getattr(chunks, "close", None) if chunks is not None else None
        if callable(close):
            close()
        response.close()


def _parse_event(
    *,
    raw: bytearray,
    decoder: Callable[[str], T],
    response: Optional[httpx.Response] = None,
    sentinel: Optional[str] = None,
    event_id: Optional[str] = None,
    data_required: bool = True,
) -> Tuple[Optional[T], bool, Optional[str]]:
    block = raw.decode()
    lines = re.split(r"\r?\n|\r", block)
    publish = False
    event = ServerEvent()
    data_parts: List[str] = []
    for line in lines:
        if not line:
            continue

        delim = line.find(":")
        if delim == 0:
            continue

        field = line
        value = ""
        if delim > 0:
            field = line[0:delim]
            value = line[delim + 1 :] if delim < len(line) - 1 else ""
            if len(value) and value[0] == " ":
                value = value[1:]

        if field == "event":
            event.event = value
            publish = True
        elif field == "data":
            data_parts.append(value)
            publish = True
        elif field == "id":
            publish = True
            if "\x00" not in value:
                event_id = value
        elif field == "retry":
            if value.isdigit():
                event.retry = int(value)
            publish = True

    event.id = event_id
    has_data = bool(data_parts)
    data = "\n".join(data_parts)

    if sentinel and has_data and data == sentinel:
        return None, True, event_id

    # Skip data-less events when data is required
    if not has_data and publish and data_required:
        return None, False, event_id

    if has_data:
        try:
            event.data = json.loads(data)
        except json.JSONDecodeError:
            event.data = data
        error_holder = unwrap_error_holder(event.data) if response is not None else None
        if response is not None and error_holder is not None:
            body = json.dumps(event.data)
            raise build_inline_stream_error(error_holder, response, body)

    out = None
    if publish:
        out_dict = {
            k: v
            for k, v in asdict(event).items()
            if v is not None or (k == "data" and has_data)
        }
        out = decoder(json.dumps(out_dict))

    return out, False, event_id


def _peek_sequence(position: int, buffer: bytearray, sequence: bytes):
    if len(sequence) > (len(buffer) - position):
        return None

    for i, seq in enumerate(sequence):
        if buffer[position + i] != seq:
            return None

    return sequence

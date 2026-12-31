from melara.locales import en as messages
import asyncio
import inspect
import random
import time
from datetime import datetime
from email.utils import parsedate_to_datetime
import math
from typing import Any, Callable, List, Optional, Tuple

import httpx
import httpx._content as httpx_content
import httpx._multipart as httpx_multipart


class BackoffStrategy:
    """Exponential backoff strategy configuration."""

    initial_interval: int
    max_interval: int
    exponent: float
    max_elapsed_time: int
    jitter_ms: Optional[int]

    def __init__(
        self,
        initial_interval: int,
        max_interval: int,
        exponent: float,
        max_elapsed_time: int,
        jitter_ms: Optional[int] = None,
    ):
        """Initialize a backoff strategy.

        Args:
            initial_interval: Initial retry interval in milliseconds.
            max_interval: Maximum retry interval in milliseconds.
            exponent: Base of the exponential backoff; the interval grows as
                ``initial_interval * exponent ** retries``.
            max_elapsed_time: Maximum total elapsed time in milliseconds.
            jitter_ms: Additive jitter bound in milliseconds. When set, adds a random
                value in ``[0, jitter_ms]`` to each computed backoff interval (default
                ``+[0, 1s]``).

        Note:
            When a response carries a ``Retry-After`` or ``retry-after-ms`` header,
            that delay is used as given (the response is returned when it does not fit
            in the time left) and the other parameters
            (``initial_interval``, ``exponent``, ``jitter_ms``) are
            ignored for that attempt.
        """
        if jitter_ms is not None and jitter_ms < 0:
            raise ValueError(messages.JITTER_MS_MUST_BE_0)
        self.initial_interval = initial_interval
        self.max_interval = max_interval
        self.exponent = exponent
        self.max_elapsed_time = max_elapsed_time
        self.jitter_ms = jitter_ms


class RetryConfig:
    """Runtime retry configuration."""

    strategy: str
    backoff: BackoffStrategy
    retry_connection_errors: bool
    status_codes_override: Optional[List[str]]

    def __init__(
        self,
        strategy: str,
        backoff: BackoffStrategy,
        retry_connection_errors: bool,
        status_codes_override: Optional[List[str]] = None,
    ):
        """Initialize a retry configuration.

        Args:
            strategy: Retry strategy: ``"none"`` or ``"backoff"``.
            backoff: Backoff parameters.
            retry_connection_errors: Whether to retry a connect that failed before anything was sent.
            status_codes_override: Retryable HTTP status codes that take precedence over the
                per-operation defaults when non-empty.
        """
        self.strategy = strategy
        self.backoff = backoff
        self.retry_connection_errors = retry_connection_errors
        self.status_codes_override = status_codes_override


# One default for every operation: a paid request is never re-sent for an hour.
DEFAULT_RETRY_CONFIG = RetryConfig("backoff", BackoffStrategy(500, 4000, 2, 10000), True)
RETRY_STATUS_CODES = ["429", "500", "502", "503"]
FINAL_ERROR_CODES = frozenset({"invalid_response"})
_NOT_SENT = (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout)


class Retries:
    config: RetryConfig
    status_codes: List[str]

    def __init__(self, config: RetryConfig, status_codes: List[str]):
        self.config = config
        self.status_codes = config.status_codes_override or status_codes


class TemporaryError(Exception):
    response: httpx.Response
    retry_after: Optional[int]

    def __init__(self, response: httpx.Response):
        self.response = response
        self.retry_after = _parse_retry_after_header(response)


class PermanentError(Exception):
    inner: Exception

    def __init__(self, inner: Exception):
        self.inner = inner


def _parse_retry_after_header(response: httpx.Response) -> Optional[int]:
    """Parse Retry-After header from response.

    Returns:
        Retry interval in milliseconds, or None if header is missing or invalid.
    """
    retry_after_header = response.headers.get("retry-after")
    if not retry_after_header:
        return None

    try:
        seconds = float(retry_after_header)
        if math.isfinite(seconds) and seconds >= 0:
            return round(seconds * 1000)
    except (OverflowError, ValueError):
        pass

    try:
        retry_date = parsedate_to_datetime(retry_after_header)
        delta = (retry_date - datetime.now(retry_date.tzinfo)).total_seconds()
        return round(max(0, delta) * 1000)
    except (ValueError, TypeError):
        pass

    return None


def _parse_retry_after_ms_header(response: httpx.Response) -> Optional[int]:
    retry_after_ms_header = response.headers.get("retry-after-ms")
    if not retry_after_ms_header:
        return None

    try:
        milliseconds = float(retry_after_ms_header)
        if math.isfinite(milliseconds) and milliseconds >= 0:
            return round(milliseconds)
    except (OverflowError, ValueError):
        pass

    return None


def _status_matches(status_code: int, status_codes: List[str]) -> bool:
    for code in status_codes:
        if "X" in code.upper():
            if int(code[0]) <= status_code / 100 < int(code[0]) + 1:
                return True
        elif status_code == int(code):
            return True
    return False


def _seek_offset(fileobj: Any) -> Optional[int]:
    seek = getattr(fileobj, "seek", None)
    if not callable(seek) or inspect.iscoroutinefunction(seek):
        return None
    seekable = getattr(fileobj, "seekable", None)
    if callable(seekable):
        if inspect.iscoroutinefunction(seekable):
            return None
        try:
            is_seekable = seekable()
        except Exception:
            return None
        if inspect.isawaitable(is_seekable) or not is_seekable:
            return None
    tell = getattr(fileobj, "tell", None)
    if callable(tell):
        if inspect.iscoroutinefunction(tell):
            return None
        try:
            pos = tell()
            if inspect.isawaitable(pos) or not isinstance(pos, int) or isinstance(pos, bool):
                return None
            return pos
        except Exception:
            return None
    return 0


def prepare_request_replay(request: httpx.Request) -> Tuple[bool, Callable[[], None]]:
    if "_content" in request.__dict__:
        return True, lambda: None
    stream = request.stream
    if isinstance(stream, httpx.ByteStream):
        return True, lambda: None
    if isinstance(stream, httpx_multipart.MultipartStream):
        saved: List[Tuple[Any, int]] = []
        for field in stream.fields:
            fileobj = getattr(field, "file", None)
            if fileobj is None or isinstance(fileobj, (str, bytes)):
                continue
            offset = _seek_offset(fileobj)
            if offset is None:
                return False, lambda: None
            saved.append((fileobj, offset))

        def _rewind_multipart() -> None:
            for fileobj, offset in saved:
                fileobj.seek(offset)

        return True, _rewind_multipart
    inner = getattr(stream, "_stream", None) if isinstance(
        stream, (httpx_content.IteratorByteStream, httpx_content.AsyncIteratorByteStream)
    ) else None
    if inner is not None:
        offset = _seek_offset(inner)
        if offset is not None:
            def _rewind_inner() -> None:
                inner.seek(offset)
                if hasattr(stream, "_is_stream_consumed"):
                    setattr(stream, "_is_stream_consumed", False)

            return True, _rewind_inner
        return False, lambda: None
    offset = _seek_offset(stream)
    seek_fn: Any = getattr(stream, "seek", None)
    if offset is not None and callable(seek_fn):
        def _rewind_stream() -> None:
            seek_fn(offset)

        return True, _rewind_stream
    return False, lambda: None


def is_request_replayable(request: httpx.Request) -> bool:
    replayable, _rewind = prepare_request_replay(request)
    return replayable


def _is_final(response: httpx.Response) -> bool:
    try:
        body = response.json()
    except ValueError:
        return False
    if not isinstance(body, dict):
        return False
    detail = body.get("detail")
    for holder in (body, detail if isinstance(detail, dict) else {}):
        error = holder.get("error")
        if isinstance(error, dict) and error.get("code") in FINAL_ERROR_CODES:
            return True
        # The image endpoint answers code "502" and names the final code only inside the message.
        message = error.get("message") if isinstance(error, dict) else None
        if isinstance(message, str) and any(f"'{code}'" in message for code in FINAL_ERROR_CODES):
            return True
    return False


def _get_sleep_interval(
    exception: Exception,
    initial_interval: int,
    max_interval: int,
    exponent: float,
    retries: int,
    jitter_ms: Optional[int] = None,
) -> float:
    """Get sleep interval for retry with exponential backoff.

    Args:
        exception: The exception that triggered the retry.
        initial_interval: Initial retry interval in milliseconds.
        max_interval: Maximum retry interval in milliseconds.
        exponent: Base for exponential backoff calculation.
        retries: Current retry attempt count.
        jitter_ms: Additive jitter bound in ms; see ``BackoffStrategy.jitter_ms``.

    Returns:
        Sleep interval in seconds.
    """
    if (
        isinstance(exception, TemporaryError)
        and exception.retry_after is not None
        and exception.retry_after > 0
    ):
        return exception.retry_after / 1000

    sleep = (initial_interval / 1000) * exponent**retries
    if jitter_ms is not None:
        sleep += random.uniform(0, jitter_ms / 1000)
    else:
        sleep += random.uniform(0, 1)
    return min(sleep, max_interval / 1000)


def retry(func, retries: Retries, should_retry: Optional[Callable[[], bool]] = None):
    if retries.config.strategy == "backoff":

        def do_request() -> httpx.Response:
            res: httpx.Response
            try:
                res = func()

                if _status_matches(res.status_code, retries.status_codes) and (
                    should_retry is None or should_retry()
                ):
                    res.read()
                    if not _is_final(res):
                        raise TemporaryError(res)
            except _NOT_SENT as exception:
                if retries.config.retry_connection_errors and (
                    should_retry is None or should_retry()
                ):
                    raise

                raise PermanentError(exception) from exception
            except TemporaryError:
                raise
            except Exception as exception:
                raise PermanentError(exception) from exception

            return res

        return retry_with_backoff(
            do_request,
            retries.config.backoff.initial_interval,
            retries.config.backoff.max_interval,
            retries.config.backoff.exponent,
            retries.config.backoff.max_elapsed_time,
            retries.config.backoff.jitter_ms,
        )

    return func()


async def retry_async(
    func, retries: Retries, should_retry: Optional[Callable[[], bool]] = None
):
    if retries.config.strategy == "backoff":

        async def do_request() -> httpx.Response:
            res: httpx.Response
            try:
                res = await func()

                if _status_matches(res.status_code, retries.status_codes) and (
                    should_retry is None or should_retry()
                ):
                    await res.aread()
                    if not _is_final(res):
                        raise TemporaryError(res)
            except _NOT_SENT as exception:
                if retries.config.retry_connection_errors and (
                    should_retry is None or should_retry()
                ):
                    raise

                raise PermanentError(exception) from exception
            except TemporaryError:
                raise
            except Exception as exception:
                raise PermanentError(exception) from exception

            return res

        return await retry_with_backoff_async(
            do_request,
            retries.config.backoff.initial_interval,
            retries.config.backoff.max_interval,
            retries.config.backoff.exponent,
            retries.config.backoff.max_elapsed_time,
            retries.config.backoff.jitter_ms,
        )

    return await func()


def retry_with_backoff(
    func,
    initial_interval=500,
    max_interval=60000,
    exponent=1.5,
    max_elapsed_time=3600000,
    jitter_ms=None,
):
    start = time.time()
    limit = max_elapsed_time / 1000
    retries = 0

    while True:
        try:
            return func()
        except PermanentError as exception:
            raise exception.inner
        except Exception as exception:  # pylint: disable=broad-exception-caught
            elapsed = time.time() - start
            if elapsed > limit:
                if isinstance(exception, TemporaryError):
                    return exception.response

                raise

            if isinstance(exception, TemporaryError):
                retry_after_ms = _parse_retry_after_ms_header(exception.response)
                if retry_after_ms is not None:
                    exception.retry_after = retry_after_ms
            sleep = _get_sleep_interval(
                exception,
                initial_interval,
                max_interval,
                exponent,
                retries,
                jitter_ms=jitter_ms,
            )
            if elapsed + sleep > limit:
                if isinstance(exception, TemporaryError):
                    return exception.response

                raise

            time.sleep(sleep)
            # A wait can end late: nothing is sent once the time limit has passed.
            if time.time() - start > limit:
                if isinstance(exception, TemporaryError):
                    return exception.response

                raise

            retries += 1


async def retry_with_backoff_async(
    func,
    initial_interval=500,
    max_interval=60000,
    exponent=1.5,
    max_elapsed_time=3600000,
    jitter_ms=None,
):
    start = time.time()
    limit = max_elapsed_time / 1000
    retries = 0

    while True:
        try:
            return await func()
        except PermanentError as exception:
            raise exception.inner
        except Exception as exception:  # pylint: disable=broad-exception-caught
            elapsed = time.time() - start
            if elapsed > limit:
                if isinstance(exception, TemporaryError):
                    return exception.response

                raise

            if isinstance(exception, TemporaryError):
                retry_after_ms = _parse_retry_after_ms_header(exception.response)
                if retry_after_ms is not None:
                    exception.retry_after = retry_after_ms
            sleep = _get_sleep_interval(
                exception,
                initial_interval,
                max_interval,
                exponent,
                retries,
                jitter_ms=jitter_ms,
            )
            if elapsed + sleep > limit:
                if isinstance(exception, TemporaryError):
                    return exception.response

                raise

            await asyncio.sleep(sleep)
            if time.time() - start > limit:
                if isinstance(exception, TemporaryError):
                    return exception.response

                raise

            retries += 1

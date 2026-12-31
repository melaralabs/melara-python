import asyncio
from dataclasses import dataclass
import inspect
import re
from typing import Any, Callable, List, Literal, Optional, Tuple

from melara.locales import en as messages

HookEvent = Literal["user_prompt_submit", "pre_tool_use", "post_tool_use"]

_MAX_MATCHER_CHARS = 128


@dataclass
class HookContextData:
    event: HookEvent
    turn: int
    tool_name: Optional[str] = None
    call_id: Optional[str] = None
    prompt: Any = None
    args: Any = None
    result: Any = None


@dataclass
class HookDecision:
    allow: bool = True
    reason: Optional[str] = None
    updated_args: Any = None
    has_updated_args: bool = False


def _compile_matcher(matcher: Optional[str]) -> Optional[re.Pattern[str]]:
    if matcher is None or matcher == "*":
        return None
    if not isinstance(matcher, str) or not matcher or len(matcher) > _MAX_MATCHER_CHARS:
        raise ValueError(messages.HOOK_MATCHER_INVALID)
    if matcher.startswith("re:"):
        try:
            return re.compile(matcher[3:])
        except re.error as exc:
            raise ValueError(messages.HOOK_MATCHER_INVALID) from exc
    return re.compile("^" + re.escape(matcher) + "$")


def _matches(pattern: Optional[re.Pattern[str]], tool_name: Optional[str]) -> bool:
    if pattern is None:
        return True
    if not isinstance(tool_name, str):
        return False
    return bool(pattern.search(tool_name))


class HooksManager:
    def __init__(self) -> None:
        self._handlers: List[Tuple[HookEvent, Optional[re.Pattern[str]], Callable[[HookContextData], Any]]] = []

    def register(
        self,
        event: HookEvent,
        handler: Callable[[HookContextData], Any],
        *,
        matcher: Optional[str] = None,
    ) -> None:
        self._handlers.append((event, _compile_matcher(matcher), handler))

    def _normalize_decision(self, raw: Any, event: HookEvent) -> HookDecision:
        if raw is None or raw is True:
            return HookDecision(allow=True)
        if raw is False:
            return HookDecision(allow=False, reason=messages.HOOK_BLOCKED.format(event=event, reason="denied"))
        if isinstance(raw, HookDecision):
            return raw
        raise ValueError(messages.INVALID_VALUE.format(name="hook decision"))

    def run_sync(self, ctx: HookContextData) -> HookDecision:
        updated_args = ctx.args
        has_updated = False
        for event, pattern, handler in self._handlers:
            if event != ctx.event or not _matches(pattern, ctx.tool_name):
                continue
            try:
                raw = handler(
                    HookContextData(
                        event=ctx.event,
                        turn=ctx.turn,
                        tool_name=ctx.tool_name,
                        call_id=ctx.call_id,
                        prompt=ctx.prompt,
                        args=updated_args,
                        result=ctx.result,
                    )
                )
                decision = self._normalize_decision(raw, ctx.event)
            except Exception as exc:
                # Fail closed on blocking hook errors or cancellations.
                if ctx.event in ("user_prompt_submit", "pre_tool_use"):
                    return HookDecision(
                        allow=False,
                        reason=messages.HOOK_BLOCKED.format(event=ctx.event, reason=str(exc) or type(exc).__name__),
                    )
                continue
            if not decision.allow:
                return HookDecision(
                    allow=False,
                    reason=decision.reason or messages.HOOK_BLOCKED.format(event=ctx.event, reason="denied"),
                )
            if decision.has_updated_args:
                updated_args = decision.updated_args
                has_updated = True
        return HookDecision(allow=True, updated_args=updated_args, has_updated_args=has_updated)

    async def run_async(self, ctx: HookContextData) -> HookDecision:
        updated_args = ctx.args
        has_updated = False
        for event, pattern, handler in self._handlers:
            if event != ctx.event or not _matches(pattern, ctx.tool_name):
                continue
            try:
                raw = handler(
                    HookContextData(
                        event=ctx.event,
                        turn=ctx.turn,
                        tool_name=ctx.tool_name,
                        call_id=ctx.call_id,
                        prompt=ctx.prompt,
                        args=updated_args,
                        result=ctx.result,
                    )
                )
                if inspect.isawaitable(raw):
                    raw = await raw
                decision = self._normalize_decision(raw, ctx.event)
            except Exception as exc:
                # Fail closed on blocking hook errors while letting CancelledError propagate.
                if ctx.event in ("user_prompt_submit", "pre_tool_use"):
                    return HookDecision(
                        allow=False,
                        reason=messages.HOOK_BLOCKED.format(event=ctx.event, reason=str(exc) or type(exc).__name__),
                    )
                continue
            if not decision.allow:
                return HookDecision(
                    allow=False,
                    reason=decision.reason or messages.HOOK_BLOCKED.format(event=ctx.event, reason="denied"),
                )
            if decision.has_updated_args:
                updated_args = decision.updated_args
                has_updated = True
        return HookDecision(allow=True, updated_args=updated_args, has_updated_args=has_updated)

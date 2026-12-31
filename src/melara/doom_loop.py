from collections import deque
import hashlib
import json
from typing import Any, Deque, Optional

from melara.locales import en as messages


class DoomLoopDetector:
    def __init__(
        self,
        threshold: int = 3,
        window_size: int = 12,
    ) -> None:
        if threshold < 2 or window_size < threshold:
            raise ValueError(messages.INVALID_VALUE.format(name="doom_loop"))
        self.threshold = threshold
        self.window_size = window_size
        self._window: Deque[str] = deque(maxlen=window_size)

    def _fingerprint(self, tool_name: str, args: Any, error: Optional[str]) -> str:
        def _default(value: Any) -> Any:
            if hasattr(value, "model_dump"):
                return value.model_dump(mode="json")
            return str(value)

        try:
            encoded = json.dumps(args, sort_keys=True, separators=(",", ":"), default=_default)
        except Exception:
            encoded = repr(args)
        raw = f"{tool_name}|{int(bool(error))}|{encoded}".encode("utf-8", errors="replace")
        return hashlib.sha256(raw).hexdigest()

    def record(self, tool_name: str, args: Any, error: Optional[str] = None) -> bool:
        fp = self._fingerprint(tool_name, args, error)
        self._window.append(fp)
        return sum(1 for item in self._window if item == fp) >= self.threshold

    def reset(self) -> None:
        self._window.clear()

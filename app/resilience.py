"""Resiliencia: backoff exponencial con jitter y circuit breakers por fuente."""

from __future__ import annotations

import asyncio
import random
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Awaitable, Callable, TypeVar

from .metrics import metrics

T = TypeVar("T")


class BreakerState(str, Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitOpenError(RuntimeError):
    """La fuente está temporalmente bloqueada por el circuit breaker."""


@dataclass
class CircuitBreaker:
    name: str
    failure_threshold: int = 5
    recovery_time: float = 60.0
    half_open_max: int = 1
    failures: int = 0
    successes: int = 0
    state: BreakerState = BreakerState.CLOSED
    opened_at: float = 0.0
    half_open_calls: int = 0
    last_error: str = ""
    history: list[dict] = field(default_factory=list)

    def allow(self) -> bool:
        now = time.monotonic()
        if self.state is BreakerState.CLOSED:
            return True
        if self.state is BreakerState.OPEN:
            if now - self.opened_at >= self.recovery_time:
                self.state = BreakerState.HALF_OPEN
                self.half_open_calls = 0
                return True
            return False
        # HALF_OPEN
        if self.half_open_calls < self.half_open_max:
            self.half_open_calls += 1
            return True
        return False

    def record_success(self) -> None:
        self.successes += 1
        if self.state in (BreakerState.HALF_OPEN, BreakerState.OPEN):
            self._close()
        else:
            self.failures = 0

    def record_failure(self, error: str = "") -> None:
        self.failures += 1
        self.last_error = str(error)[:300]
        if self.state is BreakerState.HALF_OPEN or self.failures >= self.failure_threshold:
            self._open()
        metrics.inc("circuit_breaker_failures", labels={"breaker": self.name})

    def _open(self) -> None:
        self.state = BreakerState.OPEN
        self.opened_at = time.monotonic()
        self.history.append({"at": time.time(), "event": "open", "error": self.last_error})
        self.history = self.history[-20:]
        metrics.inc("circuit_breaker_open", labels={"breaker": self.name})

    def _close(self) -> None:
        self.state = BreakerState.CLOSED
        self.failures = 0
        self.half_open_calls = 0
        self.history.append({"at": time.time(), "event": "close"})
        self.history = self.history[-20:]

    def snapshot(self) -> dict:
        now = time.monotonic()
        retry_in = 0.0
        if self.state is BreakerState.OPEN:
            retry_in = max(0.0, self.recovery_time - (now - self.opened_at))
        return {
            "name": self.name,
            "state": self.state.value,
            "failures": self.failures,
            "successes": self.successes,
            "failure_threshold": self.failure_threshold,
            "retry_in": round(retry_in, 1),
            "last_error": self.last_error,
            "history": list(self.history[-5:]),
        }


class BreakerRegistry:
    def __init__(self) -> None:
        self._items: dict[str, CircuitBreaker] = {}

    def get(self, name: str, *, failure_threshold: int = 5, recovery_time: float = 60.0) -> CircuitBreaker:
        breaker = self._items.get(name)
        if breaker is None:
            breaker = CircuitBreaker(name, failure_threshold=failure_threshold, recovery_time=recovery_time)
            self._items[name] = breaker
        return breaker

    def snapshot(self) -> list[dict]:
        return [b.snapshot() for b in sorted(self._items.values(), key=lambda x: x.name)]

    def reset(self, name: str | None = None) -> None:
        if name is None:
            self._items.clear()
        else:
            self._items.pop(name, None)


breakers = BreakerRegistry()


async def retry_async(
    fn: Callable[[], Awaitable[T]],
    *,
    attempts: int = 3,
    base_delay: float = 0.4,
    max_delay: float = 5.0,
    jitter: float = 0.35,
    retry_on: tuple[type[BaseException], ...] = (asyncio.TimeoutError,),
) -> T:
    """Ejecuta ``fn`` con backoff exponencial + jitter.

    El jitter es aleatorio multiplicativo para evitar thundering herds.
    """
    last: BaseException | None = None
    for attempt in range(max(1, attempts)):
        try:
            return await fn()
        except retry_on as exc:  # type: ignore[misc]
            last = exc
            if attempt >= attempts - 1:
                break
            delay = min(max_delay, base_delay * (2 ** attempt))
            delay *= 1 + random.uniform(-jitter, jitter)
            metrics.inc("retries", labels={"op": getattr(fn, "__name__", "anonymous")})
            await asyncio.sleep(max(0.0, delay))
    assert last is not None
    raise last

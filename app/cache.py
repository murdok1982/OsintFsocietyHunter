"""Caché TTL con single-flight para evitar tormentas de peticiones duplicadas."""

from __future__ import annotations

import asyncio
import time
from collections import OrderedDict
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Hashable


@dataclass
class _Entry:
    value: Any
    expires: float


class TTLCache:
    def __init__(self, ttl: float = 300.0, maxsize: int = 1024):
        self.ttl = float(ttl)
        self.maxsize = int(maxsize)
        self._data: OrderedDict[Hashable, _Entry] = OrderedDict()
        self._key_locks: dict[Hashable, asyncio.Lock] = {}
        self.hits = 0
        self.misses = 0
        self.evictions = 0

    def _purge(self) -> None:
        now = time.monotonic()
        for key in [k for k, e in self._data.items() if e.expires <= now]:
            self._data.pop(key, None)
            self.evictions += 1

    def get(self, key: Hashable, default=None):
        self._purge()
        entry = self._data.get(key)
        if entry is None:
            self.misses += 1
            return default
        self._data.move_to_end(key)
        self.hits += 1
        return entry.value

    def set(self, key: Hashable, value: Any, ttl: float | None = None) -> None:
        self._purge()
        self._data[key] = _Entry(value, time.monotonic() + (self.ttl if ttl is None else ttl))
        self._data.move_to_end(key)
        while len(self._data) > self.maxsize:
            self._data.popitem(last=False)
            self.evictions += 1

    def invalidate(self, prefix: str | None = None) -> int:
        if prefix is None:
            n = len(self._data)
            self._data.clear()
            return n
        keys = [k for k in self._data if isinstance(k, str) and k.startswith(prefix)]
        for key in keys:
            self._data.pop(key, None)
        return len(keys)

    async def get_or_set(self, key: Hashable, factory: Callable[[], Awaitable[Any]], ttl: float | None = None) -> Any:
        self._purge()
        entry = self._data.get(key)
        if entry is not None and entry.expires > time.monotonic():
            self.hits += 1
            self._data.move_to_end(key)
            return entry.value

        # Un lock por clave: llamadas concurrentes a la misma clave comparten un único cálculo.
        lock = self._key_locks.setdefault(key, asyncio.Lock())
        async with lock:
            entry = self._data.get(key)
            if entry is not None and entry.expires > time.monotonic():
                self.hits += 1
                return entry.value
            self.misses += 1
            value = await factory()
            self.set(key, value, ttl)
            if len(self._key_locks) > self.maxsize * 2:
                self._key_locks = {k: v for k, v in self._key_locks.items() if v.locked()}
            return value

    def stats(self) -> dict:
        self._purge()
        total = self.hits + self.misses
        return {
            "size": len(self._data),
            "maxsize": self.maxsize,
            "ttl": self.ttl,
            "hits": self.hits,
            "misses": self.misses,
            "evictions": self.evictions,
            "hit_rate": round(self.hits / total, 3) if total else 0.0,
        }


http_cache = TTLCache(ttl=180.0, maxsize=2048)
dns_cache = TTLCache(ttl=300.0, maxsize=2048)


@asynccontextmanager
async def cache_scope():
    """Contexto no-op para instrumentación futura."""
    yield

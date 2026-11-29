"""TTL cache with single-flight. Concurrent misses for one key share one load."""

import asyncio
from collections.abc import Awaitable, Callable, Hashable
from typing import Generic, TypeVar

from cachetools import TTLCache

K = TypeVar("K", bound=Hashable)
V = TypeVar("V")


class SingleFlightTTLCache(Generic[K, V]):
    """Why: popular locations must not stampede Open-Meteo or the language model."""

    def __init__(self, ttl_s: float, maxsize: int = 1024) -> None:
        self._cache: TTLCache[K, V] = TTLCache(maxsize=maxsize, ttl=ttl_s)
        self._inflight: dict[K, asyncio.Future[V]] = {}
        self._lock = asyncio.Lock()
        self.loads = 0

    async def get_or_load(self, key: K, loader: Callable[[], Awaitable[V]]) -> V:
        """Why: a hit returns cached data; a miss starts one load that waiters share."""
        waiter, leader = await self._claim(key)
        if not leader:
            return await waiter
        return await self._lead(key, waiter, loader)

    async def _claim(self, key: K) -> tuple[asyncio.Future[V], bool]:
        async with self._lock:
            if key in self._cache:
                future: asyncio.Future[V] = asyncio.get_running_loop().create_future()
                future.set_result(self._cache[key])
                return future, False
            pending = self._inflight.get(key)
            if pending is not None:
                return pending, False
            created = asyncio.get_running_loop().create_future()
            self._inflight[key] = created
            return created, True

    async def _lead(self, key: K, waiter: asyncio.Future[V], loader: Callable[[], Awaitable[V]]) -> V:
        try:
            value = await loader()
        except Exception as exc:
            # Any loader failure must wake the waiters. A narrower catch would leave them hanging.
            self._fail(waiter, exc)
            raise
        else:
            async with self._lock:
                self._cache[key] = value
                self.loads += 1
            if not waiter.done():
                waiter.set_result(value)
            return value
        finally:
            async with self._lock:
                self._inflight.pop(key, None)

    def _fail(self, waiter: asyncio.Future[V], exc: Exception) -> None:
        if not waiter.done():
            waiter.set_exception(exc)
            waiter.exception()

    def contains(self, key: K) -> bool:
        """Why: callers label a response as a cache hit without running the loader."""
        return key in self._cache

    def drop_fresh(self, key: K) -> None:
        """Why: failure tests need the fresh entry gone while a longer-lived copy remains."""
        self._cache.pop(key, None)


class StaleBackup(Generic[K, V]):
    """Why: a short outage should serve a labelled snapshot instead of a hard error."""

    def __init__(self, ttl_s: float, maxsize: int = 1024) -> None:
        self._items: TTLCache[K, tuple[float, V]] = TTLCache(maxsize=maxsize, ttl=ttl_s)

    def remember(self, key: K, stored_at: float, value: V) -> None:
        """Why: the backup is written only after a successful upstream read."""
        self._items[key] = (stored_at, value)

    def recall(self, key: K) -> tuple[float, V] | None:
        """Why: callers show the age so stale data is never presented as live."""
        return self._items.get(key)

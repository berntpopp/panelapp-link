"""Tests for the request cache + single-flight coalescing (services.cache).

Single-flight is the core speed fix: concurrent identical upstream fetches share
one in-flight call instead of stampeding the rate-limited PanelApp API. The cache
absorbs warm repeats; telemetry/metrics record hit/miss/coalesced so the effect
is observable.
"""

from __future__ import annotations

import asyncio

import pytest

from panelapp_link.observability import telemetry as tel
from panelapp_link.observability.metrics import get_metrics, reset_metrics
from panelapp_link.services.cache import RequestCache, TTLCache


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_metrics()


def test_ttlcache_disabled_when_maxsize_zero() -> None:
    cache = TTLCache(0, 60)
    cache.put("k", "v")
    assert cache.get("k") is None
    assert cache.stats()["maxsize"] == 0


def test_ttlcache_evicts_oldest_when_full() -> None:
    cache = TTLCache(2, 60)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.put("c", 3)  # evicts "a"
    assert cache.get("a") is None
    assert cache.get("b") == 2
    assert cache.get("c") == 3


async def test_first_call_fetches_and_caches() -> None:
    cache = RequestCache(maxsize=16, ttl=60)
    calls = 0

    async def fetch() -> str:
        nonlocal calls
        calls += 1
        return "VALUE"

    with tel.request_scope("r") as scope:
        first = await cache.get_or_fetch("k", "uk", "panels", fetch)
        second = await cache.get_or_fetch("k", "uk", "panels", fetch)

    assert first == second == "VALUE"
    assert calls == 1  # second served from cache
    assert scope.cache_misses == 1
    assert scope.cache_hits == 1
    assert get_metrics().snapshot()["cache"]["hit"] == 1


async def test_concurrent_identical_calls_coalesce() -> None:
    cache = RequestCache(maxsize=16, ttl=60)
    calls = 0
    started = asyncio.Event()
    release = asyncio.Event()

    async def fetch() -> str:
        nonlocal calls
        calls += 1
        started.set()
        await release.wait()
        return "VALUE"

    with tel.request_scope("r") as scope:

        async def caller() -> str:
            return await cache.get_or_fetch("k", "uk", "panels", fetch)

        tasks = [asyncio.create_task(caller()) for _ in range(5)]
        await started.wait()
        await asyncio.sleep(0)  # let the other 4 reach the coalesce point
        release.set()
        results = await asyncio.gather(*tasks)

    assert results == ["VALUE"] * 5
    assert calls == 1  # single-flight: one upstream call for five concurrent lookups
    assert scope.cache_misses == 1
    assert scope.coalesced == 4
    assert get_metrics().snapshot()["cache"]["coalesced"] == 4


async def test_failed_fetch_is_not_cached_and_clears_inflight() -> None:
    cache = RequestCache(maxsize=16, ttl=60)
    attempts = 0

    async def fetch() -> str:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise RuntimeError("boom")
        return "OK"

    with tel.request_scope("r"):
        with pytest.raises(RuntimeError):
            await cache.get_or_fetch("k", "uk", "panels", fetch)
        # in-flight entry cleared, nothing cached -> a retry actually re-fetches
        result = await cache.get_or_fetch("k", "uk", "panels", fetch)

    assert result == "OK"
    assert attempts == 2


async def test_upstream_timing_recorded() -> None:
    cache = RequestCache(maxsize=16, ttl=60)

    async def fetch() -> str:
        await asyncio.sleep(0.01)
        return "VALUE"

    with tel.request_scope("r") as scope:
        await cache.get_or_fetch("k", "australia", "genes", fetch)

    assert len(scope.upstream) == 1
    assert scope.upstream[0]["region"] == "australia"
    assert scope.upstream[0]["endpoint"] == "genes"
    assert scope.upstream[0]["ms"] >= 0
    assert "australia" in get_metrics().snapshot()["upstream_duration_ms"]


async def test_cache_hit_keeps_the_original_fetch_time() -> None:
    """Response-Envelope v1.2: retrieved_at is the fetch that filled the entry."""
    from panelapp_link.observability import telemetry

    cache = RequestCache(maxsize=16, ttl=60)

    async def fetch() -> dict[str, int]:
        return {"x": 1}

    with telemetry.request_scope("r1") as first:
        await cache.get_or_fetch("k", "uk", "/panels/", fetch)
    with telemetry.request_scope("r2") as second:
        await cache.get_or_fetch("k", "uk", "/panels/", fetch)
    assert first.fetched == second.fetched and len(first.fetched) == 1
    assert telemetry.retrieved_at(second) == telemetry.retrieved_at(first)
    assert telemetry.retrieved_at(first).endswith("Z")


async def test_cancelling_leader_lets_coalesced_follower_succeed() -> None:
    cache = RequestCache(maxsize=16, ttl=60)
    started = asyncio.Event()
    release = asyncio.Event()
    calls = 0

    async def fetch() -> str:
        nonlocal calls
        calls += 1
        started.set()
        await release.wait()
        return "SHARED"

    with tel.request_scope("r"):
        caller_a = asyncio.create_task(cache.get_or_fetch("k", "uk", "panels", fetch))
        await started.wait()
        caller_b = asyncio.create_task(cache.get_or_fetch("k", "uk", "panels", fetch))
        await asyncio.sleep(0)  # let caller_b coalesce on inflight task

        caller_a.cancel()
        with pytest.raises(asyncio.CancelledError):
            await caller_a

        release.set()
        assert await caller_b == "SHARED"

    assert calls == 1
    assert cache.get("k") == "SHARED"
    assert "k" not in cache._inflight


async def test_cancelling_all_waiters_on_failed_fetch_consumes_exception() -> None:
    cache = RequestCache(maxsize=16, ttl=60)
    started = asyncio.Event()
    release = asyncio.Event()
    loop = asyncio.get_running_loop()
    unhandled: list[dict[str, object]] = []
    prev_handler = loop.get_exception_handler()
    loop.set_exception_handler(lambda _loop, ctx: unhandled.append(ctx))

    async def failing_fetch() -> str:
        started.set()
        await release.wait()
        raise RuntimeError("upstream failed")

    try:
        with tel.request_scope("r"):
            caller = asyncio.create_task(cache.get_or_fetch("k", "uk", "panels", failing_fetch))
            await started.wait()
            caller.cancel()
            with pytest.raises(asyncio.CancelledError):
                await caller

            inflight = cache._inflight["k"]
            release.set()
            # Let the background shielded task finish and run its done callback.
            await asyncio.wait([inflight])
            await asyncio.sleep(0)

        assert "k" not in cache._inflight
        assert cache.get("k") is None
        assert not any("never retrieved" in str(ctx.get("message", "")) for ctx in unhandled)

        # Failed fetch did not poison the cache: a subsequent call re-fetches and succeeds.
        async def succeeding_fetch() -> str:
            return "RECOVERED"

        with tel.request_scope("r2"):
            assert await cache.get_or_fetch("k", "uk", "panels", succeeding_fetch) == "RECOVERED"
    finally:
        loop.set_exception_handler(prev_handler)

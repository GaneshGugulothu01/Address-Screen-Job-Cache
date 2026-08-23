import json
from typing import Any

import redis

from app.config import settings

CACHE_PREFIX = "risk:"
STATS_HITS = "stats:cache_hits"
STATS_MISSES = "stats:cache_misses"
LOCK_PREFIX = "lock:screen:"

redis_client = redis.Redis.from_url(settings.redis_url, decode_responses=True)


def cache_key(address: str) -> str:
    return f"{CACHE_PREFIX}{address.lower()}"


def get_cached(address: str) -> dict[str, Any] | None:
    raw = redis_client.get(cache_key(address))
    if raw is None:
        redis_client.incr(STATS_MISSES)
        return None
    redis_client.incr(STATS_HITS)
    return json.loads(raw)


def set_cached(address: str, payload: dict[str, Any], ttl: int | None = None) -> None:
    redis_client.setex(
        cache_key(address),
        ttl or settings.cache_ttl_seconds,
        json.dumps(payload),
    )


def cache_stats() -> dict[str, int]:
    hits = int(redis_client.get(STATS_HITS) or 0)
    misses = int(redis_client.get(STATS_MISSES) or 0)
    total = hits + misses
    return {
        "hits": hits,
        "misses": misses,
        "hit_ratio": round(hits / total, 4) if total else 0.0,
    }


def acquire_lock(address: str, ttl: int = 30) -> bool:
    return bool(redis_client.set(f"{LOCK_PREFIX}{address.lower()}", "1", nx=True, ex=ttl))


def release_lock(address: str) -> None:
    redis_client.delete(f"{LOCK_PREFIX}{address.lower()}")

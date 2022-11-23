"""Redis cache service."""
import json
import os
from typing import Any

_redis = None

async def get_redis():
    global _redis
    if _redis is None:
        import redis.asyncio as aioredis
        from redis.asyncio.connection import ConnectionPool
        pool = ConnectionPool.from_url(
            os.getenv("REDIS_URL", "redis://localhost:6379"),
            decode_responses=True,
            max_connections=10,
        )
        _redis = aioredis.Redis(connection_pool=pool)
    return _redis

async def cache_get(key: str) -> Any | None:
    r = await get_redis()
    val = await r.get(key)
    return json.loads(val) if val else None

async def cache_set(key: str, value: Any, ttl: int = 300):
    r = await get_redis()
    await r.setex(key, ttl, json.dumps(value, default=str))

async def cache_delete(key: str):
    r = await get_redis()
    await r.delete(key)

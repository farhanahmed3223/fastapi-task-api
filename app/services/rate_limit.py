"""Sliding window rate limiter using Redis."""
import os
import time
from app.services.cache import get_redis

RATE_LIMIT = int(os.getenv("RATE_LIMIT_REQUESTS", "100"))
RATE_WINDOW = int(os.getenv("RATE_LIMIT_WINDOW", "60"))

async def check_rate_limit(user_id: int) -> bool:
    """Return True if request is allowed, False if rate limit exceeded."""
    r = await get_redis()
    key = f"ratelimit:{user_id}"
    now = time.time()
    window_start = now - RATE_WINDOW

    pipe = r.pipeline()
    pipe.zremrangebyscore(key, 0, window_start)
    pipe.zadd(key, {str(now): now})
    pipe.zcard(key)
    pipe.expire(key, RATE_WINDOW * 2)
    results = await pipe.execute()

    count = results[2]
    return count <= RATE_LIMIT

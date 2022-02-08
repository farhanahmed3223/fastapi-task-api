import time

from app.core.config import settings
from app.services.cache import get_redis


async def check_login_rate_limit(ip: str) -> tuple[bool, int]:
    """
    Sliding window rate limiter for login endpoint.
    Returns (allowed: bool, retry_after: int seconds).
    """
    r = await get_redis()
    key = f"rate_limit:login:{ip}"
    now = time.time()
    window_start = now - settings.RATE_LIMIT_LOGIN_WINDOW

    pipe = r.pipeline()
    pipe.zremrangebyscore(key, 0, window_start)
    pipe.zadd(key, {str(now): now})
    pipe.zcard(key)
    pipe.expire(key, settings.RATE_LIMIT_LOGIN_WINDOW)
    results = await pipe.execute()

    count = results[2]
    if count > settings.RATE_LIMIT_LOGIN_MAX:
        retry_after = int(settings.RATE_LIMIT_LOGIN_WINDOW - (now - window_start))
        return False, max(retry_after, 1)
    return True, 0

from fastapi import HTTPException, Request
from redis.asyncio import from_url

from app.core.config import settings

redis = from_url(settings.redis_url)


def rate_limit(scope: str, limit: int, seconds: int):
    async def check(request: Request) -> None:
        key = f"rl:{scope}:{request.client.host if request.client else 'unknown'}"
        async with redis.pipeline() as pipe:
            count, _ = await pipe.incr(key).expire(key, seconds, nx=True).execute()
        if count > limit:
            raise HTTPException(429, "Too many requests", {"Retry-After": str(seconds)})

    return check

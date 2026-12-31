import json
import time
from collections.abc import Iterable
from uuid import UUID

from app.core.redis import redis


async def publish(user_ids: Iterable[UUID], kind: str, data: dict) -> None:
    payload = json.dumps({"type": kind, "data": data}, default=str)
    async with redis.pipeline(transaction=False) as pipe:
        for user_id in user_ids:
            pipe.publish(f"user:{user_id}", payload)
        await pipe.execute()


async def is_online(user_id: UUID) -> bool:
    return await redis.zcount(f"presence:{user_id}", time.time() - 60, "+inf") > 0

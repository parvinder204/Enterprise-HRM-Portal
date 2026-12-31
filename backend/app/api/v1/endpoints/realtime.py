import asyncio
import time
from contextlib import suppress
from uuid import UUID, uuid4

import jwt
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import exists, select

from app.core import security as sec
from app.core.config import settings
from app.core.database import SessionLocal
from app.core.redis import redis
from app.models.auth import RefreshSession, User
from app.models.comms import Conversation
from app.services.realtime import publish

router = APIRouter()


async def active(user_id: UUID, session_id: UUID) -> bool:
    async with SessionLocal() as db:
        return bool(await db.scalar(select(exists().where(
            RefreshSession.family_id == session_id, RefreshSession.revoked_at.is_(None),
            RefreshSession.expires_at > sec.now(), User.id == user_id, User.is_active))))


async def handle(user_id: UUID, event: dict) -> None:
    kind = event.get("type")
    if kind not in ("typing", "delivered"):
        return
    async with SessionLocal() as db:
        conversation = await db.get(Conversation, UUID(str(event.get("conversation_id"))))
        member = conversation and next((m for m in conversation.members if m.user_id == user_id), None)
        if not member:
            return
        if kind == "delivered":
            member.last_delivered_at = sec.now()
            await db.commit()
        others = [i for i in conversation.user_ids if i != user_id]
    await publish(others, kind, {"conversation_id": conversation.id, "user_id": user_id})


@router.websocket("/ws")
async def socket(ws: WebSocket):
    try:
        if ws.headers.get("origin") != settings.frontend_url:
            raise ValueError
        user_id, session_id = sec.decode_access(ws.cookies.get("access_token", ""))
        if not await active(user_id, session_id):
            raise ValueError
    except (jwt.InvalidTokenError, ValueError):
        await ws.close(code=1008)
        return
    await ws.accept()
    presence, connection = f"presence:{user_id}", str(uuid4())
    pubsub = redis.pubsub()
    await pubsub.subscribe(f"user:{user_id}")

    async def forward():
        async for message in pubsub.listen():
            if message["type"] == "message":
                await ws.send_text(message["data"].decode())

    forwarder, checked = asyncio.create_task(forward()), 0.0
    try:
        while True:
            if time.time() - checked > 25:
                if not await active(user_id, session_id):
                    break
                checked = time.time()
                await redis.zadd(presence, {connection: checked})
                await redis.expire(presence, 90)
            event = await asyncio.wait_for(ws.receive_json(), 60)
            if isinstance(event, dict):
                await handle(user_id, event)
    except (WebSocketDisconnect, TimeoutError, ValueError):
        pass
    finally:
        forwarder.cancel()
        await pubsub.aclose()
        await redis.zrem(presence, connection)
        with suppress(RuntimeError, WebSocketDisconnect):
            await ws.close()

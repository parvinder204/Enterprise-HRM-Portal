import asyncio
import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error

from app.core.config import settings

hasher = PasswordHasher()
DUMMY_HASH = hasher.hash(secrets.token_urlsafe())


def now() -> datetime:
    return datetime.now(UTC)


async def hash_password(password: str) -> str:
    return await asyncio.to_thread(hasher.hash, password)


async def verify_password(hashed: str, password: str) -> bool:
    try:
        return await asyncio.to_thread(hasher.verify, hashed, password)
    except Argon2Error:
        return False


def new_token() -> str:
    return secrets.token_urlsafe(48)


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def csrf_for(session_id: UUID) -> str:
    return hmac.new(settings.secret_key.encode(), f"csrf:{session_id}".encode(), "sha256").hexdigest()


def access_token(user_id: UUID, session_id: UUID) -> str:
    payload = {"sub": str(user_id), "sid": str(session_id),
               "exp": now() + timedelta(minutes=settings.access_minutes)}
    return jwt.encode(payload, settings.secret_key, "HS256")


def decode_access(token: str) -> tuple[UUID, UUID]:
    data = jwt.decode(token, settings.secret_key, ["HS256"], options={"require": ["exp", "sub", "sid"]})
    return UUID(data["sub"]), UUID(data["sid"])

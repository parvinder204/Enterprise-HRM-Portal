import hmac
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, Request
from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security as sec
from app.core.database import get_db
from app.models.auth import RefreshSession, User


async def get_current_user(request: Request, db: AsyncSession = Depends(get_db)) -> User:
    try:
        user_id, sid = sec.decode_access(request.cookies.get("access_token", ""))
    except (jwt.InvalidTokenError, ValueError):
        raise HTTPException(401, "Not authenticated")
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        sent = request.headers.get("x-csrf-token", "").encode()
        if not hmac.compare_digest(sent, sec.csrf_for(sid).encode()):
            raise HTTPException(403, "Invalid CSRF token")
    active = await db.scalar(select(exists().where(
        RefreshSession.family_id == sid, RefreshSession.revoked_at.is_(None),
        RefreshSession.expires_at > sec.now())))
    user = await db.get(User, user_id) if active else None
    if not user or not user.is_active:
        raise HTTPException(401, "Not authenticated")
    request.state.session_id = sid
    return user


def require_roles(*roles: str):
    def check(user: User = Depends(get_current_user)) -> User:
        if not set(roles) & set(user.role_names):
            raise HTTPException(403, "Forbidden")
        return user

    return check


def require_permissions(*permissions: str):
    def check(user: User = Depends(get_current_user)) -> User:
        if not set(permissions) <= set(user.permission_names):
            raise HTTPException(403, "Forbidden")
        return user

    return check


def verify_resource_access(user: User, owner_id: UUID, override: str) -> None:
    if user.id != owner_id and override not in user.permission_names:
        raise HTTPException(404, "Not found")

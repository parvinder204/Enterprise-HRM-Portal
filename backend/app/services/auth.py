import asyncio
from datetime import timedelta
from uuid import UUID, uuid4

from fastapi import HTTPException, Response
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security as sec
from app.core.config import settings
from app.models.auth import PasswordResetToken, RefreshSession, User
from app.services.audit import audit
from app.tasks.email import send_email

AUTH_PATH = "/api/v1/auth"
MAX_ATTEMPTS = 5


def start_session(db: AsyncSession, response: Response, user_id: UUID, family: UUID | None = None) -> None:
    family, refresh = family or uuid4(), sec.new_token()
    age = settings.refresh_days * 86400
    db.add(RefreshSession(user_id=user_id, family_id=family, token_hash=sec.digest(refresh),
                          expires_at=sec.now() + timedelta(seconds=age)))
    common = {"secure": settings.secure_cookies, "samesite": "lax"}
    response.set_cookie("access_token", sec.access_token(user_id, family), httponly=True,
                        max_age=settings.access_minutes * 60, **common)
    response.set_cookie("refresh_token", refresh, httponly=True, max_age=age, path=AUTH_PATH, **common)
    response.set_cookie("csrf_token", sec.csrf_for(family), max_age=age, **common)


def clear_cookies(response: Response) -> None:
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token", path=AUTH_PATH)
    response.delete_cookie("csrf_token")


async def revoke(db: AsyncSession, *where) -> None:
    await db.execute(update(RefreshSession).where(RefreshSession.revoked_at.is_(None), *where)
                     .values(revoked_at=sec.now()))


async def login(db: AsyncSession, response: Response, email: str, password: str, ip: str | None) -> User:
    user = await db.scalar(select(User).where(User.email == email).with_for_update())
    valid = await sec.verify_password(user.password_hash if user else sec.DUMMY_HASH, password)
    locked = bool(user and user.locked_until and user.locked_until > sec.now())
    if not user or not valid or locked or not user.is_active:
        if user and not valid and not locked:
            user.failed_attempts += 1
            if user.failed_attempts >= MAX_ATTEMPTS:
                user.locked_until = sec.now() + timedelta(minutes=15)
                user.failed_attempts = 0
        audit(db, user.id if user else None, "auth.login_failed", ip=ip)
        await db.commit()
        raise HTTPException(401, "Invalid credentials")
    user.failed_attempts, user.locked_until = 0, None
    start_session(db, response, user.id)
    audit(db, user.id, "auth.login", user.id, ip=ip)
    await db.commit()
    return user


async def rotate(db: AsyncSession, response: Response, token: str, csrf: str) -> None:
    row = await db.scalar(select(RefreshSession).where(RefreshSession.token_hash == sec.digest(token)))
    if not row or row.expires_at <= sec.now():
        raise HTTPException(401, "Session expired")
    if csrf != sec.csrf_for(row.family_id):
        raise HTTPException(403, "Invalid CSRF token")
    claimed = await db.scalar(
        update(RefreshSession)
        .where(RefreshSession.id == row.id, RefreshSession.revoked_at.is_(None))
        .values(revoked_at=sec.now()).returning(RefreshSession.id))
    user = await db.get(User, row.user_id)
    if not claimed or not user or not user.is_active:
        await revoke(db, RefreshSession.family_id == row.family_id)
        await db.commit()
        raise HTTPException(401, "Session revoked")
    start_session(db, response, user.id, row.family_id)
    await db.commit()


async def send_password_link(db: AsyncSession, user: User, subject: str) -> None:
    token = sec.new_token()
    db.add(PasswordResetToken(user_id=user.id, token_hash=sec.digest(token),
                              expires_at=sec.now() + timedelta(minutes=30)))
    await db.commit()
    body = f"Set your password: {settings.frontend_url}/reset-password#{token}\nThe link expires in 30 minutes."
    await asyncio.to_thread(send_email.delay, user.email, subject, body)


async def set_password(db: AsyncSession, user: User, password: str) -> None:
    user.password_hash = await sec.hash_password(password)
    user.failed_attempts, user.locked_until = 0, None
    await revoke(db, RefreshSession.user_id == user.id)
    await db.execute(update(PasswordResetToken)
                     .where(PasswordResetToken.user_id == user.id, PasswordResetToken.used_at.is_(None))
                     .values(used_at=sec.now()))
    audit(db, user.id, "auth.password_changed", user.id)
    await db.commit()


async def reset_password(db: AsyncSession, token: str, password: str) -> None:
    user_id = await db.scalar(
        update(PasswordResetToken)
        .where(PasswordResetToken.token_hash == sec.digest(token), PasswordResetToken.used_at.is_(None),
               PasswordResetToken.expires_at > sec.now())
        .values(used_at=sec.now()).returning(PasswordResetToken.user_id))
    user = await db.get(User, user_id) if user_id else None
    if not user or not user.is_active:
        raise HTTPException(400, "Invalid or expired link")
    user.email_verified_at = user.email_verified_at or sec.now()
    await set_password(db, user, password)

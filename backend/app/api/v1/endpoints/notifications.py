from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.core.security import now
from app.models.auth import User
from app.models.comms import Notification, Preference
from app.schemas.comms import Category, NotificationFeed, PreferenceIn
from app.services.feed import keyset

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=NotificationFeed)
async def feed(before: UUID | None = None, category: Category | None = None,
               limit: int = Query(20, ge=1, le=100), user: User = Depends(get_current_user),
               db: AsyncSession = Depends(get_db)):
    stmt = select(Notification).where(Notification.user_id == user.id)
    if category:
        stmt = stmt.where(Notification.category == category)
    unread = await db.scalar(select(func.count(Notification.id)).where(
        Notification.user_id == user.id, Notification.read_at.is_(None)))
    return {**await keyset(db, stmt, Notification, before, limit), "unread": unread}


@router.patch("/{notification_id}/read", status_code=204)
async def read(notification_id: UUID, user: User = Depends(get_current_user),
               db: AsyncSession = Depends(get_db)):
    item = await db.get(Notification, notification_id)
    if not item or item.user_id != user.id:
        raise HTTPException(404, "Notification not found")
    item.read_at = item.read_at or now()
    await db.commit()


@router.post("/read-all", status_code=204)
async def read_all(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await db.execute(update(Notification).where(
        Notification.user_id == user.id, Notification.read_at.is_(None)).values(read_at=now()))
    await db.commit()


@router.get("/preferences", response_model=list[PreferenceIn])
async def preferences(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return (await db.scalars(select(Preference).where(Preference.user_id == user.id))).all()


@router.put("/preferences", status_code=204)
async def set_preference(data: PreferenceIn, user: User = Depends(get_current_user),
                         db: AsyncSession = Depends(get_db)):
    await db.merge(Preference(user_id=user.id, **data.model_dump()))
    await db.commit()

import asyncio
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth import User
from app.models.comms import Notification, Preference
from app.services.realtime import publish
from app.tasks.email import send_email


async def dispatch(db: AsyncSession, user_ids: list[UUID], category: str, title: str, body: str,
                   key: str | None = None) -> None:
    users = list(await db.scalars(select(User).where(User.id.in_(user_ids), User.is_active)))
    prefs = {p.user_id: p for p in await db.scalars(select(Preference).where(
        Preference.user_id.in_(user_ids), Preference.category == category))}
    events, emails = [], []
    for user in users:
        pref = prefs.get(user.id)
        in_app = pref.in_app if pref else True
        email = pref.email if pref else category != "message"
        created = await db.scalar(insert(Notification).values(
            id=uuid4(), user_id=user.id, category=category, title=title, body=body[:500],
            read_at=None if in_app else func.now(),
            dedupe_key=f"{key}:{user.id}" if key else None,
        ).on_conflict_do_nothing(index_elements=["dedupe_key"]).returning(Notification.id))
        if created and in_app:
            events.append((user.id, created))
        if created and email:
            emails.append(user.email)
    await db.commit()
    for user_id, notification_id in events:
        await publish([user_id], "notification",
                      {"id": notification_id, "category": category, "title": title, "body": body})
    for address in emails:
        await asyncio.to_thread(send_email.delay, address, title, body)

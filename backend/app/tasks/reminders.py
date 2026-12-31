import asyncio
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import delete, select

from app.core.celery import celery_app
from app.core.config import settings
from app.core.database import SessionLocal, engine
from app.core.redis import redis
from app.core.security import now
from app.models.auth import PasswordResetToken, RefreshSession
from app.models.work import Task
from app.services.announcements import publish_due
from app.services.notifications import dispatch


async def remind() -> None:
    tomorrow = datetime.now(ZoneInfo(settings.timezone)).date() + timedelta(days=1)
    async with SessionLocal() as db:
        tasks = list(await db.scalars(select(Task).where(Task.due_date == tomorrow, Task.status != "completed")))
        for task in tasks:
            await dispatch(db, [a.user_id for a in task.assignees], "task", "Task due tomorrow",
                           task.title, key=f"due:{task.id}:{tomorrow}")


async def cleanup() -> None:
    async with SessionLocal() as db:
        for model in (RefreshSession, PasswordResetToken):
            await db.execute(delete(model).where(model.expires_at < now()))
        await db.commit()


async def announcements() -> None:
    async with SessionLocal() as db:
        await publish_due(db)


async def run(job) -> None:
    try:
        await job()
    finally:
        await redis.aclose()
        await engine.dispose()


@celery_app.task
def task_reminders() -> None:
    asyncio.run(run(remind))


@celery_app.task
def purge_expired() -> None:
    asyncio.run(run(cleanup))


@celery_app.task
def publish_announcements() -> None:
    asyncio.run(run(announcements))

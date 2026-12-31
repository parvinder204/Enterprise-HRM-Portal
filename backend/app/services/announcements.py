from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import now
from app.models.announcement import Announcement
from app.models.auth import User
from app.models.hr import Employee
from app.models.work import Team
from app.services.notifications import dispatch


async def recipients(db: AsyncSession, item: Announcement) -> list:
    if item.scope == "organization":
        return list(await db.scalars(select(User.id).where(User.is_active)))
    stmt = select(Employee.user_id).where(Employee.deleted_at.is_(None))
    if item.scope == "department":
        return list(await db.scalars(stmt.where(Employee.department_id == item.scope_id)))
    team = await db.get(Team, item.scope_id)
    return list(await db.scalars(stmt.where(or_(Employee.id.in_(team.member_ids), Employee.id == team.owner_id))))


async def publish_due(db: AsyncSession) -> None:
    due = list(await db.scalars(select(Announcement).where(
        Announcement.notified_at.is_(None), Announcement.deleted_at.is_(None), Announcement.publish_at <= now(),
        or_(Announcement.expires_at.is_(None), Announcement.expires_at > now()))))
    for item in due:
        await dispatch(db, await recipients(db, item), "announcement", item.title, item.body,
                       key=f"announcement:{item.id}")
        item.notified_at = now()
        await db.commit()

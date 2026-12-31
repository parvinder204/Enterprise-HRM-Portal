from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import AwareDatetime, BaseModel, Field, model_validator
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.core.pagination import Page, PaginationParams, paginate
from app.core.security import now
from app.models.announcement import Announcement
from app.models.auth import User
from app.models.hr import Department, Employee
from app.models.work import Team, team_members
from app.schemas.hr import Out
from app.services.audit import audit
from app.services.work import employee_id

router = APIRouter(prefix="/announcements", tags=["announcements"])


class AnnouncementIn(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    body: str = Field(min_length=3, max_length=4000)
    scope: Literal["organization", "department", "team"]
    scope_id: UUID | None = None
    important: bool = False
    publish_at: AwareDatetime | None = None
    expires_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def consistent(self):
        if (self.scope == "organization") == bool(self.scope_id):
            raise ValueError("Choose a target only for department or team announcements")
        if self.expires_at and self.expires_at <= (self.publish_at or now()):
            raise ValueError("Expiry must follow publication")
        return self


class AnnouncementOut(Out):
    title: str
    body: str
    scope: str
    important: bool
    publish_at: AwareDatetime
    expires_at: AwareDatetime | None
    author_id: UUID


@router.get("", response_model=Page[AnnouncementOut])
async def listing(params: PaginationParams = Depends(), user: User = Depends(get_current_user),
                  db: AsyncSession = Depends(get_db)):
    stmt = select(Announcement).where(Announcement.deleted_at.is_(None))
    if "employees:write" not in user.permission_names:
        me = await employee_id(db, user)
        department = select(Employee.department_id).where(Employee.id == me)
        teams = select(Team.id).where(or_(Team.owner_id == me, Team.id.in_(
            select(team_members.c.team_id).where(team_members.c.employee_id == me))))
        live = and_(
            Announcement.publish_at <= now(),
            or_(Announcement.expires_at.is_(None), Announcement.expires_at > now()),
            or_(Announcement.scope == "organization",
                and_(Announcement.scope == "department", Announcement.scope_id.in_(department)),
                and_(Announcement.scope == "team", Announcement.scope_id.in_(teams))))
        stmt = stmt.where(or_(live, Announcement.author_id == user.id))
    params.sort_by = "publish_at"
    return await paginate(db, stmt, params, {"publish_at": Announcement.publish_at})


@router.post("", response_model=AnnouncementOut, status_code=201)
async def create(data: AnnouncementIn, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    target = None
    if data.scope_id:
        target = await db.get(Team if data.scope == "team" else Department, data.scope_id)
        if not target:
            raise HTTPException(422, "Unknown target")
    if "employees:write" not in user.permission_names:
        owns = data.scope == "team" and target.owner_id == await employee_id(db, user)
        if "teams:write" not in user.permission_names or not owns:
            raise HTTPException(403, "You can only announce to your own teams")
    item = Announcement(**data.model_dump(exclude={"publish_at"}), publish_at=data.publish_at or now(),
                        author_id=user.id)
    db.add(item)
    await db.flush()
    audit(db, user.id, "announcement.created", item.id, "announcement")
    await db.commit()
    return item


@router.delete("/{announcement_id}", status_code=204)
async def remove(announcement_id: UUID, user: User = Depends(get_current_user),
                 db: AsyncSession = Depends(get_db)):
    item = await db.get(Announcement, announcement_id)
    if not item or item.deleted_at:
        raise HTTPException(404, "Not found")
    if item.author_id != user.id and "employees:write" not in user.permission_names:
        raise HTTPException(403, "Forbidden")
    item.deleted_at = now()
    audit(db, user.id, "announcement.deleted", item.id, "announcement")
    await db.commit()

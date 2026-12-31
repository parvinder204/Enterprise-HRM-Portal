import asyncio
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import Select, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth import User
from app.models.hr import Employee
from app.models.work import Project, project_members
from app.tasks.email import send_email


def is_admin(user: User) -> bool:
    return "SuperAdmin" in user.role_names


async def employee_id(db: AsyncSession, user: User) -> UUID | None:
    return await db.scalar(select(Employee.id).where(Employee.user_id == user.id, Employee.deleted_at.is_(None)))


async def visible_projects(db: AsyncSession, user: User) -> Select:
    stmt = select(Project.id).where(Project.archived_at.is_(None))
    if is_admin(user):
        return stmt
    me = await employee_id(db, user)
    joined = select(project_members.c.project_id).where(project_members.c.employee_id == me)
    return stmt.where(or_(Project.manager_id == me, Project.id.in_(joined)))


async def get_project(db: AsyncSession, user: User, project_id: UUID, manage: bool = False,
                      lock: bool = False) -> Project:
    visible = (await visible_projects(db, user)).where(Project.id == project_id)
    stmt = select(Project).where(Project.id.in_(visible))
    project = await db.scalar(stmt.with_for_update() if lock else stmt)
    if not project:
        raise HTTPException(404, "Project not found")
    if manage and not await can_manage(db, user, project):
        raise HTTPException(403, "Forbidden")
    return project


async def can_manage(db: AsyncSession, user: User, project: Project) -> bool:
    return is_admin(user) or ("projects:write" in user.permission_names
                              and project.manager_id == await employee_id(db, user))


async def assignable(db: AsyncSession, user: User, ids: list[UUID]) -> list[Employee]:
    stmt = select(Employee).where(Employee.id.in_(ids), Employee.deleted_at.is_(None))
    if not is_admin(user):
        me = await employee_id(db, user)
        stmt = stmt.where(or_(Employee.id == me, Employee.manager_id == me))
    found = list(await db.scalars(stmt))
    if len(found) != len(set(ids)):
        raise HTTPException(403, "You can only add yourself or your direct reports")
    return found


async def notify(employees: list[Employee], subject: str, body: str) -> None:
    for employee in employees:
        await asyncio.to_thread(send_email.delay, employee.email, subject, body)

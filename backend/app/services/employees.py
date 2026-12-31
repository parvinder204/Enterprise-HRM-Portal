from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import Select, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth import User
from app.models.hr import Employee


async def own_profile(db: AsyncSession, user: User, lock: bool = False) -> Employee:
    stmt = select(Employee).where(Employee.user_id == user.id, Employee.deleted_at.is_(None))
    employee = await db.scalar(stmt.with_for_update() if lock else stmt)
    if not employee:
        raise HTTPException(404, "No employee profile")
    return employee


def visible_ids(user: User) -> Select:
    stmt = select(Employee.id)
    if "employees:read" in user.permission_names:
        return stmt
    mine = select(Employee.id).where(Employee.user_id == user.id, Employee.deleted_at.is_(None))
    if "Manager" in user.role_names:
        return stmt.where(or_(Employee.user_id == user.id, Employee.manager_id.in_(mine)))
    return mine


def guard_privileged(actor: User, target: User) -> None:
    if {"SuperAdmin", "HR"} & set(target.role_names) and "users:manage" not in actor.permission_names:
        raise HTTPException(403, "Only a SuperAdmin can change this record")


async def check_manager(db: AsyncSession, employee_id: UUID | None, manager_id: UUID | None) -> None:
    seen = {employee_id}
    while manager_id:
        manager = await db.get(Employee, manager_id)
        if manager_id in seen or not manager or manager.deleted_at:
            raise HTTPException(422, "Invalid reporting manager")
        seen.add(manager_id)
        manager_id = manager.manager_id

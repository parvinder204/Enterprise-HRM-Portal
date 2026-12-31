from datetime import date, timedelta
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import extract, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.hr import Employee, Holiday, LeaveRequest, LeaveType
from app.schemas.hr import LeaveIn

ACTIVE = ("pending", "manager_approved", "approved")


async def used_days(db: AsyncSession, employee_id: UUID, year: int) -> dict[UUID, int]:
    rows = await db.execute(
        select(LeaveRequest.leave_type_id, func.sum(LeaveRequest.days))
        .where(LeaveRequest.employee_id == employee_id, LeaveRequest.status.in_(ACTIVE),
               extract("year", LeaveRequest.start_date) == year)
        .group_by(LeaveRequest.leave_type_id))
    return dict(rows.all())


async def working_days(db: AsyncSession, start: date, end: date) -> int:
    holidays = set(await db.scalars(select(Holiday.day).where(Holiday.day.between(start, end))))
    days = (start + timedelta(n) for n in range((end - start).days + 1))
    return sum(d.weekday() < 5 and d not in holidays for d in days)


async def build_request(db: AsyncSession, employee: Employee, data: LeaveIn) -> LeaveRequest:
    employee_id = employee.id
    kind = await db.get(LeaveType, data.leave_type_id)
    if not kind:
        raise HTTPException(422, "Unknown leave type")
    overlap = await db.scalar(select(LeaveRequest.id).where(
        LeaveRequest.employee_id == employee_id, LeaveRequest.status.in_(ACTIVE),
        LeaveRequest.start_date <= data.end_date, LeaveRequest.end_date >= data.start_date).limit(1))
    if overlap:
        raise HTTPException(409, "Overlaps an existing request")
    days = await working_days(db, data.start_date, data.end_date)
    if not days:
        raise HTTPException(422, "No working days selected")
    if kind.annual_days is not None:
        used = (await used_days(db, employee_id, data.start_date.year)).get(kind.id, 0)
        if used + days > kind.annual_days:
            raise HTTPException(409, "Insufficient leave balance")
    return LeaveRequest(employee=employee, leave_type=kind, days=days, **data.model_dump())

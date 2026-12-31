from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, require_permissions
from app.core.database import get_db
from app.core.pagination import Page, PaginationParams, paginate
from app.models.auth import User
from app.models.hr import Employee, Holiday, LeaveRequest, LeaveType
from app.schemas.hr import BalanceOut, HolidayIn, HolidayOut, LeaveIn, LeaveOut
from app.services.audit import audit
from app.services.employees import own_profile, visible_ids
from app.services.leaves import ACTIVE, build_request, used_days
from app.services.notifications import dispatch

router = APIRouter(tags=["leave"])


@router.get("/leaves/balances", response_model=list[BalanceOut])
async def balances(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    used = await used_days(db, (await own_profile(db, user)).id, date.today().year)
    return [BalanceOut(leave_type_id=t.id, name=t.name, allocated=t.annual_days,
                       remaining=None if t.annual_days is None else t.annual_days - used.get(t.id, 0))
            for t in await db.scalars(select(LeaveType).order_by(LeaveType.name))]


@router.post("/leaves", response_model=LeaveOut, status_code=201)
async def apply(data: LeaveIn, user: User = Depends(require_permissions("leaves:apply")),
                db: AsyncSession = Depends(get_db)):
    employee = await own_profile(db, user, lock=True)
    request = await build_request(db, employee.id, data)
    db.add(request)
    await db.commit()
    if employee.manager_id:
        manager = await db.get(Employee, employee.manager_id)
        await dispatch(db, [manager.user_id], "leave", "Leave request awaiting review",
                       f"{user.full_name} requested leave from {request.start_date}.")
    return request


@router.get("/leaves", response_model=Page[LeaveOut])
async def listing(params: PaginationParams = Depends(), status: str | None = Query(None, max_length=20),
                  user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    stmt = select(LeaveRequest).where(LeaveRequest.employee_id.in_(visible_ids(user)))
    if status:
        stmt = stmt.where(LeaveRequest.status == status)
    return await paginate(db, stmt, params, {
        "created_at": LeaveRequest.created_at, "start_date": LeaveRequest.start_date})


@router.post("/leaves/{leave_id}/cancel", response_model=LeaveOut)
async def cancel(leave_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    employee = await own_profile(db, user)
    request = await db.get(LeaveRequest, leave_id, with_for_update=True)
    if not request or request.employee_id != employee.id:
        raise HTTPException(404, "Request not found")
    if request.status not in ACTIVE or (request.status == "approved" and request.start_date <= date.today()):
        raise HTTPException(409, "This request cannot be cancelled")
    request.status = "cancelled"
    audit(db, user.id, "leave.cancelled", request.id, "leave")
    await db.commit()
    return request


@router.post("/leaves/{leave_id}/{decision}", response_model=LeaveOut)
async def decide(leave_id: UUID, decision: Literal["approve", "reject"],
                 user: User = Depends(require_permissions("leaves:approve")),
                 db: AsyncSession = Depends(get_db)):
    request = await db.get(LeaveRequest, leave_id, with_for_update=True)
    if not request:
        raise HTTPException(404, "Request not found")
    employee = await db.get(Employee, request.employee_id)
    mine = await db.scalar(select(Employee.id).where(Employee.user_id == user.id, Employee.deleted_at.is_(None)))
    is_hr = "employees:write" in user.permission_names
    is_manager = mine is not None and employee.manager_id == mine
    if employee.user_id == user.id or not (is_hr or is_manager):
        raise HTTPException(403, "Not allowed to decide this request")
    if request.status != "pending" and not (request.status == "manager_approved" and is_hr):
        raise HTTPException(409, "Request is not awaiting your decision")
    kind = await db.get(LeaveType, request.leave_type_id)
    if decision == "reject":
        request.status = "rejected"
    else:
        request.status = "manager_approved" if kind.requires_hr and not is_hr else "approved"
    request.decided_by = user.id
    audit(db, user.id, f"leave.{request.status}", request.id, "leave")
    await db.commit()
    await dispatch(db, [employee.user_id], "leave", "Leave request update",
                   f"Your leave from {request.start_date} is now {request.status}.")
    return request


@router.get("/holidays", response_model=list[HolidayOut], dependencies=[Depends(get_current_user)])
async def holidays(year: int = Query(ge=2000, le=2100), db: AsyncSession = Depends(get_db)):
    stmt = select(Holiday).where(Holiday.day.between(date(year, 1, 1), date(year, 12, 31)))
    return (await db.scalars(stmt.order_by(Holiday.day))).all()


@router.post("/holidays", response_model=HolidayOut, status_code=201,
             dependencies=[Depends(require_permissions("attendance:manage"))])
async def add_holiday(data: HolidayIn, db: AsyncSession = Depends(get_db)):
    holiday = Holiday(**data.model_dump())
    db.add(holiday)
    await db.commit()
    return holiday

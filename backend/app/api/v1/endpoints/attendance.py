from datetime import date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, require_permissions
from app.core.config import settings
from app.core.database import get_db
from app.core.pagination import Page, PaginationParams, paginate
from app.core.security import now
from app.models.auth import User
from app.models.hr import Attendance, Employee
from app.schemas.hr import AttendanceOut, Correction
from app.services.audit import audit
from app.services.employees import own_profile, visible_ids

router = APIRouter(prefix="/attendance", tags=["attendance"])


def local(moment: datetime) -> datetime:
    return moment.astimezone(ZoneInfo(settings.timezone))


def close(record: Attendance, check_out: datetime) -> None:
    record.check_out = check_out
    record.left_early = local(check_out).time() < settings.shift_end
    record.worked_minutes = int((check_out - record.check_in).total_seconds() // 60)


@router.post("/check-in", response_model=AttendanceOut, status_code=201)
async def check_in(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    employee, moment = await own_profile(db, user), now()
    record = Attendance(employee_id=employee.id, work_date=local(moment).date(), check_in=moment,
                        is_late=local(moment).time() > settings.shift_start)
    db.add(record)
    await db.commit()
    return record


@router.post("/check-out", response_model=AttendanceOut)
async def check_out(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    employee, moment = await own_profile(db, user), now()
    record = await db.scalar(select(Attendance).where(
        Attendance.employee_id == employee.id, Attendance.work_date == local(moment).date(),
        Attendance.check_out.is_(None)).with_for_update())
    if not record:
        raise HTTPException(409, "No open check-in today")
    close(record, moment)
    await db.commit()
    return record


@router.get("", response_model=Page[AttendanceOut])
async def listing(params: PaginationParams = Depends(), employee_id: UUID | None = None,
                  date_from: date | None = None, date_to: date | None = None,
                  user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    stmt = select(Attendance).where(Attendance.employee_id.in_(visible_ids(user)))
    if employee_id:
        stmt = stmt.where(Attendance.employee_id == employee_id)
    if date_from:
        stmt = stmt.where(Attendance.work_date >= date_from)
    if date_to:
        stmt = stmt.where(Attendance.work_date <= date_to)
    return await paginate(db, stmt, params, {
        "created_at": Attendance.created_at, "work_date": Attendance.work_date})


@router.patch("/{record_id}", response_model=AttendanceOut)
async def correct(record_id: UUID, data: Correction,
                  actor: User = Depends(require_permissions("attendance:manage")),
                  db: AsyncSession = Depends(get_db)):
    record = await db.get(Attendance, record_id, with_for_update=True)
    if not record:
        raise HTTPException(404, "Record not found")
    if (await db.get(Employee, record.employee_id)).user_id == actor.id:
        raise HTTPException(403, "You cannot correct your own attendance")
    if local(data.check_in).date() != record.work_date:
        raise HTTPException(422, "check_in must fall on the record's date")
    old = {"check_in": record.check_in.isoformat(), "check_out": str(record.check_out)}
    record.check_in = data.check_in
    record.is_late = local(data.check_in).time() > settings.shift_start
    close(record, data.check_out)
    audit(db, actor.id, "attendance.corrected", record.id, "attendance", reason=data.reason, previous=old)
    await db.commit()
    return record

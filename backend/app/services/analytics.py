from datetime import date
from uuid import UUID

from sqlalchemy import func, literal_column, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.hr import Attendance, Department, Employee, LeaveRequest

MONTH = literal_column("'YYYY-MM'")


def employed_on(day: date):
    return (Employee.joining_date <= day,
            or_(Employee.deleted_at.is_(None), func.date(Employee.deleted_at) > day))


async def hr_overview(db: AsyncSession, start: date, end: date, department: UUID | None) -> dict:
    scope = [Employee.department_id == department] if department else []
    ids = select(Employee.id).where(*scope)

    async def count(*where) -> int:
        return await db.scalar(select(func.count(Employee.id)).where(*scope, *where))

    async def monthly(column, value, *where):
        month = func.to_char(column, MONTH)
        rows = await db.execute(select(month, value).where(*where).group_by(month).order_by(month))
        return [{"month": m, "value": int(v)} for m, v in rows.all()]

    joined = Employee.joining_date.between(start, end)
    exited = func.date(Employee.deleted_at).between(start, end)
    at_start, at_end = await count(*employed_on(start)), await count(*employed_on(end))
    exits = await count(exited)
    retained = await count(*employed_on(start), *employed_on(end))
    average = (at_start + at_end) / 2
    departments = await db.execute(
        select(func.coalesce(Department.name, "Unassigned"), func.count(Employee.id))
        .select_from(Employee).outerjoin(Department, Department.id == Employee.department_id)
        .where(*scope, *employed_on(end)).group_by(Department.name))
    in_range = (Attendance.work_date.between(start, end), Attendance.employee_id.in_(ids))
    return {
        "headcount": at_end,
        "new_joiners": await count(joined),
        "exits": exits,
        "attrition_rate": round(exits / average * 100, 1) if average else None,
        "retention_rate": round(retained / at_start * 100, 1) if at_start else None,
        "departments": [{"name": n, "value": v} for n, v in departments.all()],
        "joiners_trend": await monthly(Employee.joining_date, func.count(), joined, *scope),
        "exits_trend": await monthly(Employee.deleted_at, func.count(), exited, *scope),
        "attendance_trend": await monthly(Attendance.work_date, func.count(), *in_range),
        "late_trend": await monthly(Attendance.work_date, func.count(), Attendance.is_late, *in_range),
        "leave_trend": await monthly(
            LeaveRequest.start_date, func.sum(LeaveRequest.days), LeaveRequest.status == "approved",
            LeaveRequest.start_date.between(start, end), LeaveRequest.employee_id.in_(ids)),
    }

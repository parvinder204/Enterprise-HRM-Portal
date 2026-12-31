from calendar import monthrange
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import extract, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.auth import User
from app.models.hr import Employee, Holiday, LeaveRequest
from app.models.work import Project
from app.services.employees import visible_ids
from app.services.work import employee_id, visible_projects

router = APIRouter(prefix="/calendar", tags=["calendar"])


@router.get("")
async def month_events(month: str = Query(pattern=r"^20\d{2}-(0[1-9]|1[0-2])$"),
                       user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    year, number = map(int, month.split("-"))
    start, end = date(year, number, 1), date(year, number, monthrange(year, number)[1])
    events = []

    def add(day: date, kind: str, title: str):
        events.append({"date": max(day, start), "kind": kind, "title": title})

    for h in await db.scalars(select(Holiday).where(Holiday.day.between(start, end))):
        add(h.day, "holiday", h.name)

    people = select(Employee).where(
        Employee.deleted_at.is_(None),
        or_(extract("month", Employee.date_of_birth) == number, extract("month", Employee.joining_date) == number))
    if "employees:read" not in user.permission_names:
        department = select(Employee.department_id).where(Employee.id == await employee_id(db, user))
        people = people.where(or_(Employee.department_id.in_(department), Employee.id.in_(visible_ids(user))))
    for person in await db.scalars(people):
        for kind, origin in (("birthday", person.date_of_birth), ("anniversary", person.joining_date)):
            if not origin or origin.month != number or (kind == "anniversary" and origin.year >= year):
                continue
            title = person.full_name if kind == "birthday" else f"{person.full_name}, {year - origin.year} years"
            add(date(year, number, min(origin.day, end.day)), kind, title)

    projects = await visible_projects(db, user)
    for project in await db.scalars(select(Project).where(
            Project.id.in_(projects), Project.end_date.between(start, end))):
        add(project.end_date, "deadline", project.name)

    for leave in await db.scalars(select(LeaveRequest).where(
            LeaveRequest.employee_id.in_(visible_ids(user)), LeaveRequest.status == "approved",
            LeaveRequest.start_date <= end, LeaveRequest.end_date >= start)):
        add(leave.start_date, "leave", f"{leave.employee_name}, until {leave.end_date}")

    return sorted(events, key=lambda e: (e["date"], e["kind"]))

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.auth import AuditLog, Role, User
from app.models.hr import Attendance, Department, Employee, Holiday, LeaveRequest, LeaveType
from app.models.performance import Goal
from app.models.work import Project, Task, task_assignees
from app.services.analytics import hr_overview
from app.services.leaves import used_days
from app.services.work import employee_id, visible_projects

ACTIVE_PROJECT = Project.status.in_(["planning", "not_started", "in_progress", "on_hold"])
WAITING = ["pending", "manager_approved"]


def today() -> date:
    return datetime.now(ZoneInfo(settings.timezone)).date()


def stat(label: str, value: int, link: str | None = None) -> dict:
    return {"label": label, "value": value, "link": link}


def listing(title: str, rows: list[tuple[str, str]], empty: str) -> dict:
    return {"title": title, "items": [{"title": t, "detail": d} for t, d in rows], "empty": empty}


async def count(db: AsyncSession, column, *where) -> int:
    return await db.scalar(select(func.count(column)).where(*where)) or 0


def occurrence(origin: date, start: date) -> date:
    for year in (start.year, start.year + 1):
        try:
            day = origin.replace(year=year)
        except ValueError:
            day = date(year, 2, 28)
        if day >= start:
            break
    return day


async def activity(db: AsyncSession, title: str, *where) -> dict:
    rows = await db.execute(
        select(AuditLog.action, User.full_name, AuditLog.created_at)
        .outerjoin(User, User.id == AuditLog.actor_id).where(*where)
        .order_by(AuditLog.created_at.desc()).limit(6))
    zone = ZoneInfo(settings.timezone)
    return listing(title, [(action.replace(".", " ").replace("_", " "),
                            f"{name or 'Unknown'}, {at.astimezone(zone):%d %b %H:%M}")
                           for action, name, at in rows.all()], "No recent activity.")


async def organization(db: AsyncSession, user: User, out: dict) -> None:
    now = today()
    overview = await hr_overview(db, now - timedelta(days=365), now, None)
    active = Employee.deleted_at.is_(None)
    out["stats"] += [
        stat("Active employees", await count(db, Employee.id, active), "/employees"),
        stat("Inactive employees", await count(db, Employee.id, Employee.deleted_at.is_not(None))),
        stat("Joiners, 12 months", overview["new_joiners"], "/analytics"),
        stat("Exits, 12 months", overview["exits"], "/analytics"),
        stat("Present today", await count(db, Attendance.id, Attendance.work_date == now), "/attendance"),
        stat("Pending leave", await count(db, LeaveRequest.id, LeaveRequest.status.in_(WAITING)), "/leave"),
        stat("Awaiting activation", await count(db, Employee.id, active, Employee.user_id.in_(
            select(User.id).where(User.email_verified_at.is_(None))))),
    ]
    out["charts"] += [
        {"title": "Joiners by month", "data": [{"name": t["month"], "value": t["value"]}
                                               for t in overview["joiners_trend"]]},
        {"title": "Employees by department", "data": overview["departments"]},
    ]
    people = (await db.execute(select(User.full_name, Employee.date_of_birth, Employee.joining_date)
                               .join(User, User.id == Employee.user_id).where(active))).all()
    horizon = now + timedelta(days=30)
    for title, rows in (
        ("Upcoming birthdays", [(n, occurrence(born, now)) for n, born, _ in people if born]),
        ("Work anniversaries", [(n, occurrence(joined, now)) for n, _, joined in people if joined < now]),
    ):
        soon = sorted((day, name) for name, day in rows if day <= horizon)[:6]
        out["lists"].append(listing(title, [(n, f"{d:%d %b}") for d, n in soon], "None in the next 30 days."))

    if "audit:read" in user.permission_names:
        projects = dict((await db.execute(select(Project.status, func.count()).where(
            Project.archived_at.is_(None)).group_by(Project.status))).all())
        out["stats"] += [
            stat("Departments", await count(db, Department.id, Department.is_active), "/admin"),
            stat("Managers", await count(db, User.id, User.is_active, User.roles.any(Role.name == "Manager"))),
            stat("Projects", sum(projects.values()), "/projects"),
            stat("Active projects", await count(db, Project.id, ACTIVE_PROJECT, Project.archived_at.is_(None))),
            stat("Completed projects", projects.get("completed", 0)),
        ]
        out["charts"].append({"title": "Projects by status", "data": [
            {"name": k.replace("_", " "), "value": v} for k, v in projects.items()]})
        out["lists"].append(await activity(db, "Recent activity"))
    else:
        out["lists"].append(await activity(db, "Recent HR activity", AuditLog.resource_type.in_(
            ["employee", "leave", "attendance", "departments", "designations"])))


async def team(db: AsyncSession, user: User, me, out: dict) -> None:
    now = today()
    reports = select(Employee.id).where(Employee.manager_id == me, Employee.deleted_at.is_(None))
    managed = select(Project.id).where(Project.manager_id == me, Project.archived_at.is_(None))
    tasks = Task.project_id.in_(managed)
    out["stats"] += [
        stat("Team members", await count(db, Employee.id, Employee.id.in_(reports)), "/employees"),
        stat("Team present today", await count(
            db, Attendance.id, Attendance.work_date == now, Attendance.employee_id.in_(reports)), "/attendance"),
        stat("Leave approvals", await count(
            db, LeaveRequest.id, LeaveRequest.status == "pending", LeaveRequest.employee_id.in_(reports)), "/leave"),
        stat("Projects you manage", await count(db, Project.id, Project.id.in_(managed), ACTIVE_PROJECT), "/projects"),
        stat("Team pending tasks", await count(db, Task.id, tasks, Task.status != "completed"), "/tasks?view=all"),
        stat("Team completed tasks", await count(db, Task.id, tasks, Task.status == "completed")),
        stat("Team overdue tasks", await count(
            db, Task.id, tasks, Task.status != "completed", Task.due_date < now), "/tasks?view=overdue"),
    ]
    progress = await db.execute(
        select(Project.name, func.coalesce(func.avg(Task.progress), 0))
        .outerjoin(Task, Task.project_id == Project.id).where(Project.id.in_(managed), ACTIVE_PROJECT)
        .group_by(Project.id, Project.name).order_by(Project.name).limit(10))
    out["charts"].append({"title": "Project progress (%)", "data": [
        {"name": n, "value": round(v)} for n, v in progress.all()]})
    actors = select(Employee.user_id).where(Employee.id.in_(reports))
    out["lists"].append(await activity(db, "Recent team activity", AuditLog.actor_id.in_(actors),
                                       AuditLog.action.not_like("auth.%")))


async def personal(db: AsyncSession, user: User, me, out: dict) -> None:
    now = today()
    month = (Attendance.employee_id == me, Attendance.work_date >= now.replace(day=1))
    mine = Task.id.in_(select(task_assignees.c.task_id).where(task_assignees.c.employee_id == me))
    visible = await visible_projects(db, user)
    out["stats"] += [
        stat("Days present this month", await count(db, Attendance.id, *month), "/attendance"),
        stat("Late arrivals this month", await count(db, Attendance.id, *month, Attendance.is_late)),
        stat("My open tasks", await count(db, Task.id, mine, Task.status != "completed",
                                          Task.project_id.in_(visible)), "/tasks"),
        stat("My active projects", await count(db, Project.id, Project.id.in_(visible), ACTIVE_PROJECT), "/projects"),
    ]
    deadlines = await db.execute(select(Task.title, Task.due_date).where(
        mine, Task.project_id.in_(visible), Task.status != "completed", Task.due_date >= now)
        .order_by(Task.due_date).limit(5))
    used = await used_days(db, me, now.year)
    balances = [(t.name, "No limit" if t.annual_days is None else f"{t.annual_days - used.get(t.id, 0)} days left")
                for t in await db.scalars(select(LeaveType).order_by(LeaveType.name))]
    history = await db.scalars(select(LeaveRequest).where(LeaveRequest.employee_id == me)
                               .order_by(LeaveRequest.start_date.desc()).limit(5))
    holidays = await db.scalars(select(Holiday).where(Holiday.day >= now).order_by(Holiday.day).limit(5))
    goals = await db.scalars(select(Goal).where(Goal.employee_id == me).order_by(Goal.created_at.desc()).limit(5))
    out["lists"] += [
        listing("Upcoming deadlines", [(t, f"{d:%d %b}") for t, d in deadlines.all()], "No upcoming deadlines."),
        listing("Leave balance", balances, "No leave types."),
        listing("Recent leave", [(f"{r.start_date:%d %b} to {r.end_date:%d %b}", r.status.replace("_", " "))
                                 for r in history], "No leave requests yet."),
        listing("Upcoming holidays", [(h.name, f"{h.day:%d %b}") for h in holidays], "No upcoming holidays."),
        listing("My goals", [(g.title, f"{g.progress}%") for g in goals], "No goals yet."),
    ]


async def build(db: AsyncSession, user: User) -> dict:
    out: dict = {"stats": [], "charts": [], "lists": []}
    if "employees:read" in user.permission_names:
        await organization(db, user, out)
    me = await employee_id(db, user)
    if me:
        if "Manager" in user.role_names:
            await team(db, user, me, out)
        await personal(db, user, me, out)
    return out

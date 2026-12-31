from datetime import date, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_permissions, require_roles
from app.core.database import get_db
from app.models.auth import User
from app.models.hr import Employee
from app.models.performance import Review
from app.models.work import Project, Task, task_assignees
from app.services.analytics import hr_overview
from app.services.employees import visible_ids
from app.services.work import visible_projects

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/projects")
async def project_analytics(user: User = Depends(require_permissions("projects:write")),
                            db: AsyncSession = Depends(get_db)):
    visible = await visible_projects(db, user)
    in_scope = Task.project_id.in_(visible)
    open_late = (Task.due_date < date.today(), Task.status != "completed")

    async def grouped(column, where):
        rows = await db.execute(select(column, func.count()).where(where).group_by(column))
        return dict(rows.all())

    workload = await db.execute(
        select(User.full_name, func.count())
        .select_from(task_assignees)
        .join(Task, Task.id == task_assignees.c.task_id)
        .join(Employee, Employee.id == task_assignees.c.employee_id)
        .join(User, User.id == Employee.user_id)
        .where(in_scope, Task.status != "completed")
        .group_by(Employee.id, User.full_name).order_by(func.count().desc()).limit(20))
    return {
        "projects_by_status": await grouped(Project.status, Project.id.in_(visible)),
        "tasks_by_status": await grouped(Task.status, in_scope),
        "overdue_tasks": await db.scalar(select(func.count(Task.id)).where(in_scope, *open_late)),
        "delayed_projects": await db.scalar(select(func.count(Project.id)).where(
            Project.id.in_(visible), Project.end_date < date.today(),
            Project.status.not_in(["completed", "cancelled"]))),
        "workload": [{"name": name, "value": n} for name, n in workload.all()],
    }


@router.get("/hr", dependencies=[Depends(require_permissions("employees:read"))])
async def hr_analytics(date_from: date | None = None, date_to: date | None = None,
                       department: UUID | None = None, db: AsyncSession = Depends(get_db)):
    end = date_to or date.today()
    start = date_from or end - timedelta(days=365)
    if start > end or (end - start).days > 1830:
        raise HTTPException(422, "Choose a valid range of up to five years")
    return await hr_overview(db, start, end, department)


@router.get("/performance")
async def performance_analytics(cycle_id: UUID, department: UUID | None = None,
                                user: User = Depends(require_roles("Manager", "HR", "SuperAdmin")),
                                db: AsyncSession = Depends(get_db)):
    where = [Review.cycle_id == cycle_id, Review.employee_id.in_(visible_ids(user))]
    if department:
        where.append(Review.employee_id.in_(select(Employee.id).where(Employee.department_id == department)))
    statuses = await db.execute(select(Review.status, func.count()).where(*where).group_by(Review.status))
    ratings = await db.execute(
        select(Review.manager_rating, func.count())
        .where(*where, Review.status == "completed", Review.employee_id.not_in(
            select(Employee.id).where(Employee.user_id == user.id)))
        .group_by(Review.manager_rating).order_by(Review.manager_rating))
    return {"status": dict(statuses.all()),
            "ratings": [{"rating": r, "count": n} for r, n in ratings.all()]}

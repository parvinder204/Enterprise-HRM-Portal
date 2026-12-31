from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_permissions
from app.core.database import get_db
from app.models.auth import User
from app.models.work import Project, Task, task_assignees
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
        select(task_assignees.c.employee_id, func.count())
        .join(Task, Task.id == task_assignees.c.task_id)
        .where(in_scope, Task.status != "completed")
        .group_by(task_assignees.c.employee_id).order_by(func.count().desc()).limit(20))
    return {
        "projects_by_status": await grouped(Project.status, Project.id.in_(visible)),
        "tasks_by_status": await grouped(Task.status, in_scope),
        "overdue_tasks": await db.scalar(select(func.count(Task.id)).where(in_scope, *open_late)),
        "delayed_projects": await db.scalar(select(func.count(Project.id)).where(
            Project.id.in_(visible), Project.end_date < date.today(),
            Project.status.not_in(["completed", "cancelled"]))),
        "workload": [{"employee_id": e, "open_tasks": n} for e, n in workload.all()],
    }

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, require_permissions
from app.core.database import get_db
from app.core.pagination import Page, PaginationParams, paginate
from app.models.auth import AuditLog, User
from app.models.work import Project, Task, TaskComment, task_assignees, task_dependencies
from app.schemas.auth import AuditOut
from app.schemas.work import CommentIn, CommentOut, Members, TaskIn, TaskOut, TaskPatch
from app.services.audit import audit
from app.services.work import can_manage, employee_id, get_project, notify, visible_projects

router = APIRouter(prefix="/tasks", tags=["tasks"])
write = require_permissions("tasks:write")


async def get_task(db: AsyncSession, user: User, task_id: UUID, lock: bool = False) -> tuple[Task, Project]:
    project_id = await db.scalar(select(Task.project_id).where(Task.id == task_id))
    if not project_id:
        raise HTTPException(404, "Task not found")
    project = await get_project(db, user, project_id, lock=lock)
    return await db.get(Task, task_id), project


async def dependencies(db: AsyncSession, project_id: UUID, ids: list[UUID], task_id: UUID | None) -> list[Task]:
    found = list(await db.scalars(select(Task).where(Task.id.in_(ids), Task.project_id == project_id)))
    if len(found) != len(set(ids)):
        raise HTTPException(422, "Dependencies must belong to the same project")
    frontier, seen = set(ids), set()
    while task_id and frontier:
        if task_id in frontier:
            raise HTTPException(422, "Circular dependency")
        seen |= frontier
        frontier = set(await db.scalars(select(task_dependencies.c.depends_on_id).where(
            task_dependencies.c.task_id.in_(frontier)))) - seen
    return found


@router.get("", response_model=Page[TaskOut])
async def listing(params: PaginationParams = Depends(), project_id: UUID | None = None,
                  team_id: UUID | None = None, status: str | None = Query(None, max_length=20),
                  mine: bool = False, overdue: bool = False,
                  user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    stmt = select(Task).where(Task.project_id.in_(await visible_projects(db, user)))
    if project_id:
        stmt = stmt.where(Task.project_id == project_id)
    if team_id:
        stmt = stmt.where(Task.project_id.in_(select(Project.id).where(Project.team_id == team_id)))
    if status:
        stmt = stmt.where(Task.status == status)
    if mine:
        me = await employee_id(db, user)
        stmt = stmt.where(Task.id.in_(
            select(task_assignees.c.task_id).where(task_assignees.c.employee_id == me)))
    if overdue:
        stmt = stmt.where(Task.due_date < date.today(), Task.status != "completed")
    if params.search:
        stmt = stmt.where(Task.title.icontains(params.search, autoescape=True))
    return await paginate(db, stmt, params, {
        "created_at": Task.created_at, "due_date": Task.due_date, "title": Task.title})


@router.post("", response_model=TaskOut, status_code=201)
async def create(data: TaskIn, actor: User = Depends(write), db: AsyncSession = Depends(get_db)):
    await get_project(db, actor, data.project_id, manage=True, lock=True)
    task = Task(**data.model_dump(exclude={"dependency_ids"}), assignees=[],
                dependencies=await dependencies(db, data.project_id, data.dependency_ids, None))
    db.add(task)
    await db.flush()
    audit(db, actor.id, "task.created", task.id, "task")
    await db.commit()
    return task


@router.patch("/{task_id}", response_model=TaskOut)
async def update(task_id: UUID, data: TaskPatch, user: User = Depends(get_current_user),
                 db: AsyncSession = Depends(get_db)):
    task, project = await get_task(db, user, task_id, lock=True)
    changes = data.model_dump(exclude_unset=True)
    if not await can_manage(db, user, project):
        if await employee_id(db, user) not in task.assignee_ids or changes.keys() - {"status", "progress"}:
            raise HTTPException(403, "Assignees can only update status and progress")
    if "dependency_ids" in changes:
        task.dependencies = await dependencies(db, project.id, changes.pop("dependency_ids"), task.id)
    for key, value in changes.items():
        setattr(task, key, value)
    if data.status in ("in_progress", "in_review", "completed"):
        if any(d.status != "completed" for d in task.dependencies):
            raise HTTPException(409, "Complete the dependencies first")
    if data.status == "completed":
        task.progress = 100
    audit(db, user.id, "task.updated", task.id, "task", fields=sorted(data.model_fields_set))
    await db.commit()
    return task


@router.post("/{task_id}/assign", response_model=TaskOut)
async def assign(task_id: UUID, data: Members, actor: User = Depends(write), db: AsyncSession = Depends(get_db)):
    task, project = await get_task(db, actor, task_id, lock=True)
    if not await can_manage(db, actor, project):
        raise HTTPException(403, "Forbidden")
    members = {m.id: m for m in project.members}
    if set(data.employee_ids) - members.keys():
        raise HTTPException(422, "Assignees must be project members")
    added = [members[i] for i in set(data.employee_ids) - set(task.assignee_ids)]
    task.assignees = [members[i] for i in set(data.employee_ids)]
    audit(db, actor.id, "task.assigned", task.id, "task", ids=[str(i) for i in data.employee_ids])
    await db.commit()
    await notify(db, added, "task", "Task assignment", f"You were assigned: {task.title}")
    return task


@router.get("/{task_id}/comments", response_model=Page[CommentOut])
async def comments(task_id: UUID, params: PaginationParams = Depends(),
                   user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await get_task(db, user, task_id)
    stmt = select(TaskComment).where(TaskComment.task_id == task_id)
    return await paginate(db, stmt, params, {"created_at": TaskComment.created_at})


@router.post("/{task_id}/comments", response_model=CommentOut, status_code=201)
async def comment(task_id: UUID, data: CommentIn, user: User = Depends(get_current_user),
                  db: AsyncSession = Depends(get_db)):
    await get_task(db, user, task_id)
    item = TaskComment(task_id=task_id, author_id=user.id, body=data.body)
    db.add(item)
    await db.commit()
    return item


@router.get("/{task_id}/activity", response_model=Page[AuditOut])
async def activity(task_id: UUID, params: PaginationParams = Depends(),
                   user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await get_task(db, user, task_id)
    stmt = select(AuditLog).where(AuditLog.resource_type == "task", AuditLog.resource_id == task_id)
    return await paginate(db, stmt, params, {"created_at": AuditLog.created_at})

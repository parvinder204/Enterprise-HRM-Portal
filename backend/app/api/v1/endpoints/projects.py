from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, require_permissions
from app.core.database import get_db
from app.core.pagination import Page, PaginationParams, paginate
from app.core.security import now
from app.models.auth import User
from app.models.work import Milestone, Project, Task, Team, task_assignees
from app.schemas.work import (Members, MilestoneIn, MilestoneOut, ProjectDetail, ProjectIn, ProjectOut,
                              ProjectPatch)
from app.services.audit import audit
from app.services.work import (assignable, can_manage, employee_id, get_project, is_admin, notify,
                               visible_projects)

router = APIRouter(prefix="/projects", tags=["projects"])
write = require_permissions("projects:write")


@router.get("", response_model=Page[ProjectOut])
async def listing(params: PaginationParams = Depends(), status: str | None = Query(None, max_length=20),
                  user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    stmt = select(Project).where(Project.id.in_(await visible_projects(db, user)))
    if params.search:
        stmt = stmt.where(Project.name.icontains(params.search, autoescape=True))
    if status:
        stmt = stmt.where(Project.status == status)
    return await paginate(db, stmt, params, {
        "created_at": Project.created_at, "name": Project.name, "end_date": Project.end_date})


@router.post("", response_model=ProjectOut, status_code=201)
async def create(data: ProjectIn, actor: User = Depends(write), db: AsyncSession = Depends(get_db)):
    me = await employee_id(db, actor)
    manager = data.manager_id if is_admin(actor) and data.manager_id else me
    if not manager:
        raise HTTPException(422, "manager_id is required")
    members = []
    if data.team_id:
        team = await db.get(Team, data.team_id)
        if not team or not (is_admin(actor) or team.owner_id == me):
            raise HTTPException(422, "Unknown team")
        members = list(team.members)
    project = Project(**data.model_dump(exclude={"manager_id"}), manager_id=manager, members=members)
    db.add(project)
    await db.flush()
    audit(db, actor.id, "project.created", project.id, "project")
    await db.commit()
    await notify(db, members, "project", "New project", f"You were added to {project.name}.")
    return project


@router.get("/{project_id}", response_model=ProjectDetail)
async def detail(project_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    project = await get_project(db, user, project_id)
    result = ProjectDetail.model_validate(project)
    result.progress = round(await db.scalar(
        select(func.avg(Task.progress)).where(Task.project_id == project.id)) or 0)
    if not await can_manage(db, user, project):
        result.budget = None
    return result


@router.patch("/{project_id}", response_model=ProjectOut)
async def update(project_id: UUID, data: ProjectPatch, actor: User = Depends(write),
                 db: AsyncSession = Depends(get_db)):
    project = await get_project(db, actor, project_id, manage=True, lock=True)
    changes = data.model_dump(exclude_unset=True)
    for key, value in changes.items():
        setattr(project, key, value)
    if project.end_date < project.start_date:
        raise HTTPException(422, "end_date must not precede start_date")
    audit(db, actor.id, "project.updated", project.id, "project", fields=sorted(changes))
    await db.commit()
    return project


@router.delete("/{project_id}", status_code=204)
async def archive(project_id: UUID, actor: User = Depends(write), db: AsyncSession = Depends(get_db)):
    project = await get_project(db, actor, project_id, manage=True)
    project.archived_at = now()
    audit(db, actor.id, "project.archived", project.id, "project")
    await db.commit()


@router.post("/{project_id}/members", response_model=ProjectOut)
async def add_members(project_id: UUID, data: Members, actor: User = Depends(write),
                      db: AsyncSession = Depends(get_db)):
    project = await get_project(db, actor, project_id, manage=True, lock=True)
    added = [e for e in await assignable(db, actor, data.employee_ids) if e.id not in project.member_ids]
    project.members.extend(added)
    audit(db, actor.id, "project.members_added", project.id, "project", ids=[str(e.id) for e in added])
    await db.commit()
    await notify(db, added, "project", "Project assignment", f"You were added to {project.name}.")
    return project


@router.delete("/{project_id}/members/{member_id}", status_code=204)
async def remove_member(project_id: UUID, member_id: UUID, actor: User = Depends(write),
                        db: AsyncSession = Depends(get_db)):
    project = await get_project(db, actor, project_id, manage=True, lock=True)
    project.members = [m for m in project.members if m.id != member_id]
    await db.execute(delete(task_assignees).where(
        task_assignees.c.employee_id == member_id,
        task_assignees.c.task_id.in_(select(Task.id).where(Task.project_id == project.id))))
    audit(db, actor.id, "project.member_removed", project.id, "project", employee=str(member_id))
    await db.commit()


@router.get("/{project_id}/milestones", response_model=list[MilestoneOut])
async def milestones(project_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await get_project(db, user, project_id)
    stmt = select(Milestone).where(Milestone.project_id == project_id).order_by(Milestone.due_date)
    return (await db.scalars(stmt)).all()


@router.post("/{project_id}/milestones", response_model=MilestoneOut, status_code=201)
async def add_milestone(project_id: UUID, data: MilestoneIn, actor: User = Depends(write),
                        db: AsyncSession = Depends(get_db)):
    await get_project(db, actor, project_id, manage=True)
    milestone = Milestone(project_id=project_id, **data.model_dump())
    db.add(milestone)
    await db.commit()
    return milestone

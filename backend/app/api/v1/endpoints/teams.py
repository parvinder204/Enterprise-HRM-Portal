from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, require_permissions
from app.core.database import get_db
from app.core.pagination import Page, PaginationParams, paginate
from app.models.auth import User
from app.models.comms import Conversation, ConversationMember
from app.models.hr import Employee
from app.models.work import Team, team_members
from app.schemas.work import TeamIn, TeamOut
from app.services.audit import audit
from app.services.work import assignable, employee_id, is_admin

router = APIRouter(prefix="/teams", tags=["teams"])
write = require_permissions("teams:write")


async def sync_conversation(db: AsyncSession, team: Team) -> None:
    conversation = await db.scalar(select(Conversation).where(Conversation.team_id == team.id))
    if not conversation:
        return
    ids = set(await db.scalars(select(Employee.user_id).where(
        or_(Employee.id.in_(team.member_ids), Employee.id == team.owner_id))))
    kept = [m for m in conversation.members if m.user_id in ids]
    added = ids - {m.user_id for m in kept}
    conversation.members = kept + [ConversationMember(user_id=i) for i in added]
    conversation.title = team.name


async def save(db: AsyncSession, actor: User, team: Team, data: TeamIn) -> Team:
    if data.lead_id and data.lead_id not in data.employee_ids:
        raise HTTPException(422, "The lead must be a member")
    team.name, team.kind, team.lead_id = data.name, data.kind, data.lead_id
    team.members = await assignable(db, actor, data.employee_ids)
    db.add(team)
    await db.flush()
    await sync_conversation(db, team)
    audit(db, actor.id, "team.saved", team.id, "team")
    await db.commit()
    return team


@router.get("", response_model=Page[TeamOut])
async def listing(params: PaginationParams = Depends(), user: User = Depends(get_current_user),
                  db: AsyncSession = Depends(get_db)):
    stmt = select(Team)
    if not is_admin(user):
        me = await employee_id(db, user)
        joined = select(team_members.c.team_id).where(team_members.c.employee_id == me)
        stmt = stmt.where(or_(Team.owner_id == me, Team.id.in_(joined)))
    if params.search:
        stmt = stmt.where(Team.name.icontains(params.search, autoescape=True))
    return await paginate(db, stmt, params, {"created_at": Team.created_at, "name": Team.name})


@router.post("", response_model=TeamOut, status_code=201)
async def create(data: TeamIn, actor: User = Depends(write), db: AsyncSession = Depends(get_db)):
    return await save(db, actor, Team(owner_id=await employee_id(db, actor)), data)


@router.put("/{team_id}", response_model=TeamOut)
async def replace(team_id: UUID, data: TeamIn, actor: User = Depends(write), db: AsyncSession = Depends(get_db)):
    team = await db.get(Team, team_id, with_for_update=True)
    if not team or not (is_admin(actor) or team.owner_id == await employee_id(db, actor)):
        raise HTTPException(404, "Team not found")
    return await save(db, actor, team, data)

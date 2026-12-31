from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.core.pagination import Page, PaginationParams, paginate
from app.core.redis import rate_limit
from app.core.security import now
from app.models.auth import User
from app.models.comms import Conversation, ConversationMember, Message
from app.models.hr import Employee
from app.models.work import Team
from app.schemas.comms import (Contact, ConversationIn, ConversationOut, MessageFeed, MessageIn,
                               MessageOut)
from app.services.feed import keyset
from app.services.notifications import dispatch
from app.services.realtime import is_online, publish
from app.services.work import employee_id

router = APIRouter(prefix="/conversations", tags=["messaging"])


async def require_member(db: AsyncSession, user: User, conversation_id: UUID) -> Conversation:
    conversation = await db.get(Conversation, conversation_id)
    if not conversation or user.id not in conversation.user_ids:
        raise HTTPException(404, "Conversation not found")
    return conversation


@router.get("/contacts", response_model=Page[Contact])
async def contacts(params: PaginationParams = Depends(), user: User = Depends(get_current_user),
                   db: AsyncSession = Depends(get_db)):
    stmt = select(User).where(User.is_active, User.id != user.id)
    if params.search:
        stmt = stmt.where(User.full_name.icontains(params.search, autoescape=True))
    return await paginate(db, stmt, params, {"created_at": User.created_at, "name": User.full_name})


@router.get("/presence")
async def presence(user_ids: list[UUID] = Query(max_length=50), user: User = Depends(get_current_user)):
    return {str(i): await is_online(i) for i in user_ids}


@router.get("", response_model=Page[ConversationOut])
async def listing(params: PaginationParams = Depends(), user: User = Depends(get_current_user),
                  db: AsyncSession = Depends(get_db)):
    mine = select(ConversationMember.conversation_id).where(ConversationMember.user_id == user.id)
    stmt = select(Conversation).where(Conversation.id.in_(mine))
    params.sort_by = "updated_at"
    page = await paginate(db, stmt, params, {"updated_at": Conversation.updated_at})
    unread = dict((await db.execute(
        select(Message.conversation_id, func.count())
        .join(ConversationMember, ConversationMember.conversation_id == Message.conversation_id)
        .where(ConversationMember.user_id == user.id, Message.sender_id != user.id,
               Message.conversation_id.in_([c.id for c in page["items"]]),
               or_(ConversationMember.last_read_at.is_(None),
                   Message.created_at > ConversationMember.last_read_at))
        .group_by(Message.conversation_id))).all())
    items = [ConversationOut.model_validate(c) for c in page["items"]]
    for item in items:
        item.unread = unread.get(item.id, 0)
    return {**page, "items": items}


@router.post("", response_model=ConversationOut)
async def create(data: ConversationIn, user: User = Depends(get_current_user),
                 db: AsyncSession = Depends(get_db)):
    ids, key, title = {user.id, *data.user_ids}, None, data.title
    if data.team_id:
        team = await db.get(Team, data.team_id)
        me = await employee_id(db, user)
        if not team or (me not in team.member_ids and team.owner_id != me):
            raise HTTPException(404, "Team not found")
        existing = await db.scalar(select(Conversation).where(Conversation.team_id == team.id))
        if existing:
            return await require_member(db, user, existing.id)
        rows = await db.scalars(select(Employee.user_id).where(
            or_(Employee.id.in_(team.member_ids), Employee.id == team.owner_id)))
        ids, kind, title = set(rows), "team", team.name
    elif len(ids) == 2 and not title:
        kind, key = "direct", ":".join(sorted(map(str, ids)))
        existing = await db.scalar(select(Conversation).where(Conversation.direct_key == key))
        if existing:
            return existing
    elif len(ids) > 1 and title:
        kind = "group"
    else:
        raise HTTPException(422, "Choose members, and give groups a title")
    active = await db.scalar(select(func.count(User.id)).where(User.id.in_(ids), User.is_active))
    if active != len(ids):
        raise HTTPException(422, "Unknown or inactive member")
    conversation = Conversation(kind=kind, title=title, direct_key=key, team_id=data.team_id,
                                members=[ConversationMember(user_id=i) for i in ids])
    db.add(conversation)
    await db.commit()
    return conversation


@router.get("/{conversation_id}/messages", response_model=MessageFeed)
async def history(conversation_id: UUID, before: UUID | None = None, limit: int = Query(30, ge=1, le=100),
                  user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await require_member(db, user, conversation_id)
    stmt = select(Message).where(Message.conversation_id == conversation_id)
    return await keyset(db, stmt, Message, before, limit)


@router.post("/{conversation_id}/messages", response_model=MessageOut,
             dependencies=[Depends(rate_limit("message", 120, 60))])
async def send(conversation_id: UUID, data: MessageIn, user: User = Depends(get_current_user),
               db: AsyncSession = Depends(get_db)):
    conversation = await require_member(db, user, conversation_id)
    sent = await db.scalar(select(Message).where(
        Message.sender_id == user.id, Message.client_id == data.client_id))
    if sent:
        if sent.conversation_id != conversation_id:
            raise HTTPException(409, "client_id already used")
        return sent
    message = Message(conversation_id=conversation_id, sender_id=user.id, **data.model_dump())
    conversation.updated_at = now()
    db.add(message)
    await db.commit()
    await publish(conversation.user_ids, "message", MessageOut.model_validate(message).model_dump(mode="json"))
    offline = [i for i in conversation.user_ids if i != user.id and not await is_online(i)]
    if offline:
        await dispatch(db, offline, "message", f"New message from {user.full_name}", data.body)
    return message


@router.post("/{conversation_id}/read", status_code=204)
async def read(conversation_id: UUID, user: User = Depends(get_current_user),
               db: AsyncSession = Depends(get_db)):
    conversation = await require_member(db, user, conversation_id)
    member = next(m for m in conversation.members if m.user_id == user.id)
    member.last_read_at = member.last_delivered_at = now()
    await db.commit()
    await publish(conversation.user_ids, "read",
                  {"conversation_id": conversation_id, "user_id": user.id, "at": member.last_read_at})

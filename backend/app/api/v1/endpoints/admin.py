from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_permissions
from app.core import security as sec
from app.core.database import get_db
from app.core.pagination import Page, PaginationParams, paginate
from app.models.auth import AuditLog, RefreshSession, Role, User
from app.schemas.auth import AuditOut, UserCreate, UserOut, UserStatus
from app.services import auth as service
from app.services.audit import audit

router = APIRouter(tags=["administration"])
manage = require_permissions("users:manage")


@router.get("/users", response_model=Page[UserOut], dependencies=[Depends(manage)])
async def users(params: PaginationParams = Depends(), is_active: bool | None = None,
                db: AsyncSession = Depends(get_db)):
    stmt = select(User)
    if params.search:
        stmt = stmt.where(or_(User.email.icontains(params.search, autoescape=True),
                              User.full_name.icontains(params.search, autoescape=True)))
    if is_active is not None:
        stmt = stmt.where(User.is_active == is_active)
    sortable = {"created_at": User.created_at, "email": User.email, "full_name": User.full_name}
    return await paginate(db, stmt, params, sortable)


@router.post("/users", response_model=UserOut, status_code=201)
async def create_user(data: UserCreate, actor: User = Depends(manage), db: AsyncSession = Depends(get_db)):
    if await db.scalar(select(User.id).where(User.email == data.email)):
        raise HTTPException(409, "Email already registered")
    role = await db.scalar(select(Role).where(Role.name == data.role))
    user = User(email=data.email, full_name=data.full_name, roles=[role],
                password_hash=await sec.hash_password(sec.new_token()))
    db.add(user)
    await db.flush()
    audit(db, actor.id, "user.created", user.id, role=data.role)
    await service.send_password_link(db, user, "Welcome: activate your account")
    await db.refresh(user)
    return user


@router.patch("/users/{user_id}/status", response_model=UserOut)
async def set_status(user_id: UUID, data: UserStatus, actor: User = Depends(manage),
                     db: AsyncSession = Depends(get_db)):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(404, "User not found")
    if user.id == actor.id:
        raise HTTPException(409, "You cannot change your own status")
    user.is_active = data.is_active
    if not data.is_active:
        await service.revoke(db, RefreshSession.user_id == user.id)
    audit(db, actor.id, "user.status_changed", user.id, is_active=data.is_active)
    await db.commit()
    await db.refresh(user)
    return user


@router.get("/audit-logs", response_model=Page[AuditOut],
            dependencies=[Depends(require_permissions("audit:read"))])
async def audit_logs(params: PaginationParams = Depends(), db: AsyncSession = Depends(get_db)):
    stmt = select(AuditLog)
    if params.search:
        stmt = stmt.where(AuditLog.action.icontains(params.search, autoescape=True))
    return await paginate(db, stmt, params, {"created_at": AuditLog.created_at, "action": AuditLog.action})

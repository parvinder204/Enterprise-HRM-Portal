from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core import security as sec
from app.core.database import SessionLocal, get_db
from app.core.redis import rate_limit
from app.models.auth import RefreshSession, User
from app.schemas.auth import ChangePassword, Forgot, Login, Me, Reset
from app.services import auth as service
from app.services.audit import audit

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=Me, dependencies=[Depends(rate_limit("login", 10, 60))])
async def login(data: Login, request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    ip = request.client.host if request.client else None
    return await service.login(db, response, data.email, data.password, ip)


@router.get("/me", response_model=Me)
async def me(user: User = Depends(get_current_user)):
    return user


@router.post("/refresh", status_code=204, dependencies=[Depends(rate_limit("refresh", 30, 60))])
async def refresh(request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    await service.rotate(db, response, request.cookies.get("refresh_token", ""),
                         request.headers.get("x-csrf-token", ""))


@router.post("/logout", status_code=204)
async def logout(request: Request, response: Response, user: User = Depends(get_current_user),
                 db: AsyncSession = Depends(get_db)):
    await service.revoke(db, RefreshSession.family_id == request.state.session_id)
    audit(db, user.id, "auth.logout", user.id)
    await db.commit()
    service.clear_cookies(response)


async def deliver_reset(email: str) -> None:
    async with SessionLocal() as db:
        user = await db.scalar(select(User).where(User.email == email, User.is_active))
        if user:
            await service.send_password_link(db, user, "Reset your password")


@router.post("/forgot-password", status_code=202, dependencies=[Depends(rate_limit("forgot", 5, 900))])
async def forgot(data: Forgot, background: BackgroundTasks):
    background.add_task(deliver_reset, data.email)
    return {"message": "If the account exists, an email has been sent"}


@router.post("/reset-password", status_code=204, dependencies=[Depends(rate_limit("reset", 5, 900))])
async def reset(data: Reset, db: AsyncSession = Depends(get_db)):
    await service.reset_password(db, data.token, data.password)


@router.post("/change-password", status_code=204, dependencies=[Depends(rate_limit("change", 5, 900))])
async def change(data: ChangePassword, response: Response, user: User = Depends(get_current_user),
                 db: AsyncSession = Depends(get_db)):
    if not await sec.verify_password(user.password_hash, data.current_password):
        raise HTTPException(400, "Current password is incorrect")
    await service.set_password(db, user, data.new_password)
    service.clear_cookies(response)

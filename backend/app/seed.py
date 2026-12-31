import asyncio
import os

from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import hash_password, now
from app.models.auth import Permission, Role, User

SHARED = {"profile:read", "tasks:read", "leaves:apply"}
MANAGER = SHARED | {"projects:write", "tasks:write", "teams:write", "leaves:approve"}
HR = SHARED | {"employees:read", "employees:write", "departments:write", "leaves:approve", "attendance:manage"}
ROLES = {
    "Employee": SHARED,
    "Manager": MANAGER,
    "HR": HR,
    "SuperAdmin": MANAGER | HR | {"users:manage", "audit:read", "settings:manage"},
}


async def main():
    async with SessionLocal() as db:
        permissions = {p.name: p for p in await db.scalars(select(Permission))}
        roles = {r.name: r for r in await db.scalars(select(Role))}
        for name, grants in ROLES.items():
            if name not in roles:
                for grant in grants:
                    permissions.setdefault(grant, Permission(name=grant))
                roles[name] = Role(name=name, permissions=[permissions[g] for g in grants])
                db.add(roles[name])
        email = os.environ["SEED_ADMIN_EMAIL"].lower()
        if not await db.scalar(select(User.id).where(User.email == email)):
            password = os.environ["SEED_ADMIN_PASSWORD"]
            if len(password) < 12:
                raise SystemExit("SEED_ADMIN_PASSWORD needs at least 12 characters")
            db.add(User(email=email, full_name="Super Admin", roles=[roles["SuperAdmin"]],
                        password_hash=await hash_password(password), email_verified_at=now()))
        await db.commit()


asyncio.run(main())

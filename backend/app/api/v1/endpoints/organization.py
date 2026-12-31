from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import exists, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, require_permissions
from app.core.database import get_db
from app.core.pagination import Page, PaginationParams, paginate
from app.models.auth import User
from app.models.hr import Department, Designation, Employee
from app.schemas.hr import DepartmentIn, DepartmentOut, DesignationOut, NameIn
from app.services.audit import audit

router = APIRouter(tags=["organization"])
write = require_permissions("departments:write")


def register(path: str, model, schema_in, schema_out, column):
    async def listing(params: PaginationParams = Depends(), db: AsyncSession = Depends(get_db)):
        stmt = select(model).where(model.is_active)
        if params.search:
            stmt = stmt.where(model.name.icontains(params.search, autoescape=True))
        return await paginate(db, stmt, params, {"created_at": model.created_at, "name": model.name})

    async def create(data: schema_in, actor: User = Depends(write), db: AsyncSession = Depends(get_db)):
        item = model(**data.model_dump())
        db.add(item)
        await db.flush()
        audit(db, actor.id, f"{path}.created", item.id, path)
        await db.commit()
        return item

    async def update(item_id: UUID, data: schema_in, actor: User = Depends(write),
                     db: AsyncSession = Depends(get_db)):
        item = await db.get(model, item_id)
        if not item:
            raise HTTPException(404, "Not found")
        for key, value in data.model_dump(exclude_unset=True, exclude={"parent_id"}).items():
            setattr(item, key, value)
        audit(db, actor.id, f"{path}.updated", item.id, path)
        await db.commit()
        return item

    async def deactivate(item_id: UUID, actor: User = Depends(write), db: AsyncSession = Depends(get_db)):
        item = await db.get(model, item_id, with_for_update=True)
        if not item:
            raise HTTPException(404, "Not found")
        in_use = [exists().where(column == item_id, Employee.deleted_at.is_(None))]
        if model is Department:
            in_use.append(exists().where(Department.parent_id == item_id, Department.is_active))
        if await db.scalar(select(or_(*in_use))):
            raise HTTPException(409, "Reassign active dependencies first")
        item.is_active = False
        audit(db, actor.id, f"{path}.deactivated", item.id, path)
        await db.commit()

    router.get(f"/{path}", response_model=Page[schema_out], dependencies=[Depends(get_current_user)])(listing)
    router.post(f"/{path}", response_model=schema_out, status_code=201)(create)
    router.patch(f"/{path}/{{item_id}}", response_model=schema_out)(update)
    router.delete(f"/{path}/{{item_id}}", status_code=204)(deactivate)


register("departments", Department, DepartmentIn, DepartmentOut, Employee.department_id)
register("designations", Designation, NameIn, DesignationOut, Employee.designation_id)

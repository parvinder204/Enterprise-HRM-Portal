from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import Select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession


async def keyset(db: AsyncSession, stmt: Select, model, before: UUID | None, limit: int) -> dict:
    if before:
        anchor = await db.get(model, before)
        if not anchor:
            raise HTTPException(422, "Invalid cursor")
        stmt = stmt.where(tuple_(model.created_at, model.id) < (anchor.created_at, anchor.id))
    rows = list(await db.scalars(stmt.order_by(model.created_at.desc(), model.id.desc()).limit(limit + 1)))
    return {"items": rows[:limit], "next_cursor": rows[limit - 1].id if len(rows) > limit else None}

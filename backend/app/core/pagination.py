from math import ceil
from typing import Generic, Literal, TypeVar

from fastapi import HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

T = TypeVar("T")


class PageMeta(BaseModel):
    page: int
    limit: int
    total_items: int
    total_pages: int
    has_next: bool
    has_previous: bool


class Page(BaseModel, Generic[T]):
    items: list[T]
    pagination: PageMeta


class PaginationParams:
    def __init__(
        self,
        page: int = Query(1, ge=1),
        limit: int = Query(20, ge=1, le=100),
        search: str | None = Query(None, max_length=100),
        sort_by: str = "created_at",
        sort_order: Literal["asc", "desc"] = "desc",
    ):
        self.page, self.limit, self.search = page, limit, search
        self.sort_by, self.sort_order = sort_by, sort_order


async def paginate(db: AsyncSession, stmt: Select, params: PaginationParams, sortable: dict) -> dict:
    if params.sort_by not in sortable:
        raise HTTPException(422, "Unsupported sort column")
    total = await db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    column = sortable[params.sort_by]
    order = column.asc() if params.sort_order == "asc" else column.desc()
    tiebreak = stmt.selected_columns.id
    rows = await db.scalars(
        stmt.order_by(order, tiebreak).limit(params.limit).offset((params.page - 1) * params.limit)
    )
    pages = ceil(total / params.limit)
    return {
        "items": rows.all(),
        "pagination": {"page": params.page, "limit": params.limit, "total_items": total,
                       "total_pages": pages, "has_next": params.page < pages,
                       "has_previous": params.page > 1},
    }

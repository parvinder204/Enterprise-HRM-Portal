from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, require_permissions
from app.core.database import SessionLocal, get_db
from app.core.pagination import Page, PaginationParams, paginate
from app.models.auth import User
from app.models.hr import Employee
from app.models.performance import Cycle, Goal, Metric, Review
from app.schemas.performance import (Assessment, CycleIn, CycleOut, GoalIn, GoalOut, MetricIn,
                                     MetricOut, ReviewOut)
from app.services.audit import audit
from app.services.employees import visible_ids
from app.services.notifications import dispatch

router = APIRouter(prefix="/performance", tags=["performance"])
manage = require_permissions("employees:write")


async def open_cycle(db: AsyncSession, cycle_id: UUID) -> Cycle:
    cycle = await db.get(Cycle, cycle_id)
    if not cycle or not cycle.is_open:
        raise HTTPException(409, "Cycle is not open")
    return cycle


async def relation(db: AsyncSession, user: User, employee_id: UUID) -> str | None:
    employee = await db.get(Employee, employee_id)
    if not employee or employee.deleted_at:
        return None
    if employee.user_id == user.id:
        return "self"
    manager = employee.manager_id and await db.get(Employee, employee.manager_id)
    if manager and manager.user_id == user.id:
        return "manager"
    return "hr" if "employees:write" in user.permission_names else None


def present(review: Review, own: bool) -> ReviewOut:
    result = ReviewOut.model_validate(review)
    if own and review.status != "completed":
        result.manager_rating = result.manager_comment = None
    return result


async def announce(user_ids: list[UUID], cycle_id: UUID, name: str) -> None:
    async with SessionLocal() as db:
        await dispatch(db, user_ids, "hr", "Performance review opened",
                       f"Complete your self-assessment for {name}.", key=f"cycle:{cycle_id}")


@router.get("/cycles", response_model=Page[CycleOut], dependencies=[Depends(get_current_user)])
async def cycles(params: PaginationParams = Depends(), db: AsyncSession = Depends(get_db)):
    return await paginate(db, select(Cycle), params,
                          {"created_at": Cycle.created_at, "start_date": Cycle.start_date})


@router.post("/cycles", response_model=CycleOut, status_code=201)
async def create_cycle(data: CycleIn, actor: User = Depends(manage), db: AsyncSession = Depends(get_db)):
    cycle = Cycle(**data.model_dump())
    db.add(cycle)
    await db.flush()
    audit(db, actor.id, "cycle.created", cycle.id, "cycle")
    await db.commit()
    return cycle


@router.post("/cycles/{cycle_id}/enroll", dependencies=[Depends(manage)])
async def enroll(cycle_id: UUID, background: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    cycle = await open_cycle(db, cycle_id)
    enrolled = select(Review.employee_id).where(Review.cycle_id == cycle.id)
    employees = list(await db.scalars(select(Employee).where(
        Employee.deleted_at.is_(None), Employee.id.not_in(enrolled))))
    db.add_all(Review(cycle_id=cycle.id, employee_id=e.id) for e in employees)
    await db.commit()
    background.add_task(announce, [e.user_id for e in employees], cycle.id, cycle.name)
    return {"enrolled": len(employees)}


@router.post("/cycles/{cycle_id}/close", response_model=CycleOut)
async def close_cycle(cycle_id: UUID, actor: User = Depends(manage), db: AsyncSession = Depends(get_db)):
    cycle = await open_cycle(db, cycle_id)
    cycle.is_open = False
    audit(db, actor.id, "cycle.closed", cycle.id, "cycle")
    await db.commit()
    return cycle


@router.get("/reviews", response_model=Page[ReviewOut])
async def reviews(params: PaginationParams = Depends(), cycle_id: UUID | None = None,
                  employee_id: UUID | None = None, user: User = Depends(get_current_user),
                  db: AsyncSession = Depends(get_db)):
    stmt = select(Review).where(Review.employee_id.in_(visible_ids(user)))
    if cycle_id:
        stmt = stmt.where(Review.cycle_id == cycle_id)
    if employee_id:
        stmt = stmt.where(Review.employee_id == employee_id)
    page = await paginate(db, stmt, params, {"created_at": Review.created_at})
    mine = await db.scalar(select(Employee.id).where(Employee.user_id == user.id))
    return {**page, "items": [present(r, r.employee_id == mine) for r in page["items"]]}


@router.put("/reviews/{review_id}/{stage}", response_model=ReviewOut)
async def assess(review_id: UUID, stage: str, data: Assessment, user: User = Depends(get_current_user),
                 db: AsyncSession = Depends(get_db)):
    review = await db.get(Review, review_id, with_for_update=True)
    role = review and await relation(db, user, review.employee_id)
    if not role or stage not in ("self", "manager"):
        raise HTTPException(404, "Review not found")
    cycle = await open_cycle(db, review.cycle_id)
    if data.rating > cycle.rating_max:
        raise HTTPException(422, f"Rating must be at most {cycle.rating_max}")
    if (stage == "self") != (role == "self"):
        raise HTTPException(403, "Not allowed")
    if review.status == "completed" or (stage == "manager" and review.status != "pending_manager"):
        raise HTTPException(409, "Review is not awaiting this step")
    setattr(review, f"{stage}_rating", data.rating)
    setattr(review, f"{stage}_comment", data.comment)
    review.status = "pending_manager" if stage == "self" else "completed"
    if stage == "manager":
        review.reviewer_id = user.id
    audit(db, user.id, f"review.{stage}_submitted", review.id, "review")
    await db.commit()
    return present(review, role == "self")


@router.get("/goals", response_model=Page[GoalOut])
async def goals(params: PaginationParams = Depends(), cycle_id: UUID | None = None,
                employee_id: UUID | None = None, user: User = Depends(get_current_user),
                db: AsyncSession = Depends(get_db)):
    stmt = select(Goal).where(Goal.employee_id.in_(visible_ids(user)))
    if cycle_id:
        stmt = stmt.where(Goal.cycle_id == cycle_id)
    if employee_id:
        stmt = stmt.where(Goal.employee_id == employee_id)
    return await paginate(db, stmt, params, {"created_at": Goal.created_at, "title": Goal.title})


@router.post("/goals", response_model=GoalOut, status_code=201)
async def create_goal(data: GoalIn, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if not await relation(db, user, data.employee_id):
        raise HTTPException(403, "Not allowed")
    await open_cycle(db, data.cycle_id)
    goal = Goal(**data.model_dump(), current=data.baseline,
                employee=await db.get(Employee, data.employee_id))
    db.add(goal)
    await db.flush()
    audit(db, user.id, "goal.created", goal.id, "goal")
    await db.commit()
    return goal


async def get_goal(db: AsyncSession, user: User, goal_id: UUID) -> Goal:
    goal = await db.get(Goal, goal_id)
    if not goal or not await relation(db, user, goal.employee_id):
        raise HTTPException(404, "Goal not found")
    return goal


@router.post("/goals/{goal_id}/progress", response_model=GoalOut)
async def record(goal_id: UUID, data: MetricIn, user: User = Depends(get_current_user),
                 db: AsyncSession = Depends(get_db)):
    goal = await get_goal(db, user, goal_id)
    await open_cycle(db, goal.cycle_id)
    goal.current = data.value
    db.add(Metric(goal_id=goal.id, author_id=user.id, **data.model_dump()))
    await db.commit()
    return goal


@router.get("/goals/{goal_id}/history", response_model=Page[MetricOut])
async def history(goal_id: UUID, params: PaginationParams = Depends(),
                  user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await get_goal(db, user, goal_id)
    return await paginate(db, select(Metric).where(Metric.goal_id == goal_id), params,
                          {"created_at": Metric.created_at})

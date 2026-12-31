from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, require_permissions
from app.core import security as sec
from app.core.database import get_db
from app.core.pagination import Page, PaginationParams, paginate
from app.models.auth import RefreshSession, Role, User
from app.models.hr import Employee
from app.schemas.hr import Contact, EmployeeCreate, EmployeeDetail, EmployeeOut, EmployeeUpdate
from app.services import auth
from app.services.audit import audit
from app.services.employees import check_manager, guard_privileged, own_profile, visible_ids

router = APIRouter(prefix="/employees", tags=["employees"])
write = require_permissions("employees:write")


async def find(db: AsyncSession, employee_id: UUID) -> Employee:
    employee = await db.get(Employee, employee_id)
    if not employee or employee.deleted_at:
        raise HTTPException(404, "Employee not found")
    return employee


@router.get("", response_model=Page[EmployeeOut])
async def listing(params: PaginationParams = Depends(), department: UUID | None = None,
                  designation: UUID | None = None, status: str | None = Query(None, max_length=20),
                  user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    stmt = select(Employee).join(Employee.user).where(
        Employee.deleted_at.is_(None), Employee.id.in_(visible_ids(user)))
    if params.search:
        stmt = stmt.where(or_(*(c.icontains(params.search, autoescape=True)
                                for c in (User.full_name, User.email, Employee.employee_code))))
    for column, value in ((Employee.department_id, department), (Employee.designation_id, designation),
                          (Employee.status, status)):
        if value:
            stmt = stmt.where(column == value)
    return await paginate(db, stmt, params, {
        "created_at": Employee.created_at, "name": User.full_name, "joining_date": Employee.joining_date})


@router.get("/me", response_model=EmployeeDetail)
async def mine(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await own_profile(db, user)


@router.patch("/me", response_model=EmployeeDetail)
async def update_mine(data: Contact, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    employee = await own_profile(db, user)
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(employee, key, value)
    audit(db, user.id, "employee.self_updated", employee.id, "employee")
    await db.commit()
    return employee


@router.get("/{employee_id}", response_model=EmployeeDetail)
async def detail(employee_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if not await db.scalar(visible_ids(user).where(Employee.id == employee_id)):
        raise HTTPException(404, "Employee not found")
    employee = await find(db, employee_id)
    if employee.user_id == user.id:
        return employee
    if "employees:write" not in user.permission_names:
        return EmployeeOut.model_validate(employee).model_dump()
    audit(db, user.id, "employee.sensitive_viewed", employee.id, "employee")
    await db.commit()
    return employee


@router.post("", response_model=EmployeeOut, status_code=201)
async def create(data: EmployeeCreate, actor: User = Depends(write), db: AsyncSession = Depends(get_db)):
    await check_manager(db, None, data.manager_id)
    user = await db.scalar(select(User).where(User.email == data.email))
    invite = user is None
    if user and "users:manage" not in actor.permission_names:
        raise HTTPException(409, "Email already registered")
    if invite:
        role = await db.scalar(select(Role).where(Role.name == data.role))
        user = User(email=data.email, full_name=data.full_name, roles=[role],
                    password_hash=await sec.hash_password(sec.new_token()))
    employee = Employee(user=user, **data.model_dump(exclude={"email", "full_name", "role"}))
    db.add(employee)
    await db.flush()
    audit(db, actor.id, "employee.created", employee.id, "employee")
    if invite:
        await auth.send_password_link(db, user, "Welcome: activate your account")
    else:
        await db.commit()
    return employee


@router.patch("/{employee_id}", response_model=EmployeeOut)
async def update(employee_id: UUID, data: EmployeeUpdate, actor: User = Depends(write),
                 db: AsyncSession = Depends(get_db)):
    employee = await find(db, employee_id)
    guard_privileged(actor, employee.user)
    changes = data.model_dump(exclude_unset=True)
    if employee.user_id == actor.id and {"salary", "status"} & changes.keys():
        raise HTTPException(403, "You cannot change your own salary or status")
    if "manager_id" in changes:
        await check_manager(db, employee.id, data.manager_id)
    for key, value in changes.items():
        setattr(employee, key, value)
    audit(db, actor.id, "employee.updated", employee.id, "employee", fields=sorted(changes))
    await db.commit()
    return employee


@router.delete("/{employee_id}", status_code=204)
async def remove(employee_id: UUID, actor: User = Depends(write), db: AsyncSession = Depends(get_db)):
    employee = await find(db, employee_id)
    guard_privileged(actor, employee.user)
    if employee.user_id == actor.id:
        raise HTTPException(409, "You cannot remove yourself")
    employee.deleted_at, employee.status = sec.now(), "exited"
    employee.user.is_active = False
    await auth.revoke(db, RefreshSession.user_id == employee.user_id)
    audit(db, actor.id, "employee.removed", employee.id, "employee")
    await db.commit()

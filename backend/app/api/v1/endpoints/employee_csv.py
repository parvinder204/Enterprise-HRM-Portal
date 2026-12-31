import csv
import io

from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_permissions
from app.api.v1.endpoints.reports import safe
from app.core import security as sec
from app.core.database import get_db
from app.core.redis import rate_limit
from app.models.auth import Role, User
from app.models.hr import Department, Designation, Employee
from app.schemas.hr import EmployeeCreate
from app.services import auth
from app.services.audit import audit

router = APIRouter(prefix="/employees", tags=["employees"])
write = require_permissions("employees:write")
MAX_ROWS = 500
PLAIN = ("email", "full_name", "employee_code", "employment_type", "joining_date", "role", "work_location", "salary")
COLUMNS = (*PLAIN, "department", "designation", "manager_code")


@router.get("/export.csv")
async def export(actor: User = Depends(write), db: AsyncSession = Depends(get_db)):
    employees = list(await db.scalars(select(Employee).where(Employee.deleted_at.is_(None))
                                      .order_by(Employee.employee_code)))
    departments = dict((await db.execute(select(Department.id, Department.name))).all())
    designations = dict((await db.execute(select(Designation.id, Designation.name))).all())
    codes = {e.id: e.employee_code for e in employees}
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(COLUMNS)
    for e in employees:
        role = "Manager" if "Manager" in e.user.role_names else "Employee"
        writer.writerow(map(safe, (
            e.email, e.full_name, e.employee_code, e.employment_type, e.joining_date, role, e.work_location,
            e.salary, departments.get(e.department_id), designations.get(e.designation_id), codes.get(e.manager_id))))
    audit(db, actor.id, "employee.exported", None, "employee", rows=len(employees))
    await db.commit()
    return Response(buffer.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="employees.csv"'})


async def read_rows(file: UploadFile) -> list[dict]:
    try:
        text = (await file.read()).decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        rows = list(reader)
    except (UnicodeDecodeError, csv.Error):
        raise HTTPException(422, "Upload a UTF-8 CSV file")
    if not set(COLUMNS) <= set(reader.fieldnames or []):
        raise HTTPException(422, f"Required columns: {', '.join(COLUMNS)}")
    if not rows or len(rows) > MAX_ROWS:
        raise HTTPException(422, f"Import between 1 and {MAX_ROWS} rows")
    return rows


@router.post("/import", status_code=201, dependencies=[Depends(rate_limit("import", 5, 300))])
async def import_csv(file: UploadFile, actor: User = Depends(write), db: AsyncSession = Depends(get_db)):
    rows = await read_rows(file)
    departments = {n.lower(): i for i, n in await db.execute(
        select(Department.id, Department.name).where(Department.is_active))}
    designations = {n.lower(): i for i, n in await db.execute(
        select(Designation.id, Designation.name).where(Designation.is_active))}
    managers = {c: i for i, c in await db.execute(
        select(Employee.id, Employee.employee_code).where(Employee.deleted_at.is_(None)))}
    codes = set(await db.scalars(select(Employee.employee_code)))
    emails = set(await db.scalars(select(func.lower(User.email))))
    roles = {r.name: r for r in await db.scalars(select(Role))}
    unusable = await sec.hash_password(sec.new_token())
    errors, users, pending = [], [], {}
    for number, row in enumerate(rows, start=2):
        values = {k: (row.get(k) or "").strip() or None for k in COLUMNS}
        try:
            data = EmployeeCreate(**{k: values[k] for k in PLAIN if values[k] is not None})
        except ValidationError as error:
            first = error.errors()[0]
            errors.append(f"Row {number}: {first['loc'][0]}: {first['msg']}")
            continue
        refs = {}
        for key, lookup in (("department", departments), ("designation", designations)):
            if values[key]:
                refs[f"{key}_id"] = lookup.get(values[key].lower())
                if not refs[f"{key}_id"]:
                    errors.append(f"Row {number}: unknown {key}")
        if data.email in emails or data.employee_code in codes:
            errors.append(f"Row {number}: email or employee ID already exists")
            continue
        emails.add(data.email)
        codes.add(data.employee_code)
        user = User(email=data.email, full_name=data.full_name, password_hash=unusable, roles=[roles[data.role]])
        employee = Employee(user=user, **data.model_dump(exclude={
            "email", "full_name", "role", "department_id", "designation_id", "manager_id"}), **refs)
        db.add(employee)
        users.append(user)
        pending[data.employee_code] = (employee, values["manager_code"], number)
    if not errors:
        await db.flush()
        for code, (employee, manager_code, number) in pending.items():
            if not manager_code:
                continue
            manager = pending[manager_code][0].id if manager_code in pending else managers.get(manager_code)
            if not manager or manager_code == code:
                errors.append(f"Row {number}: invalid manager_code")
            employee.manager_id = manager
        for code, (_, manager_code, number) in pending.items():
            seen = {code}
            while manager_code in pending:
                if manager_code in seen:
                    errors.append(f"Row {number}: circular reporting line")
                    break
                seen.add(manager_code)
                manager_code = pending[manager_code][1]
    if errors:
        await db.rollback()
        raise HTTPException(422, [{"msg": e} for e in errors[:10]])
    audit(db, actor.id, "employee.imported", None, "employee", rows=len(users))
    await db.commit()
    for user in users:
        await auth.send_password_link(db, user, "Welcome: activate your account")
    return {"imported": len(users)}

import csv
import io
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.auth import User
from app.models.hr import Attendance, Employee, LeaveRequest
from app.services.audit import audit
from app.services.employees import visible_ids

router = APIRouter(prefix="/reports", tags=["reports"])
MAX_ROWS = 10_000
REPORTS = {
    "attendance": (Attendance, Attendance.work_date,
                   ("work_date", "check_in", "check_out", "worked_minutes", "is_late", "left_early")),
    "leaves": (LeaveRequest, LeaveRequest.start_date, ("start_date", "end_date", "days", "status")),
}


def safe(value) -> str:
    text = "" if value is None else str(value)
    return f"'{text}" if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


@router.get("/{name}.csv")
async def export(name: str, date_from: date, date_to: date, user: User = Depends(get_current_user),
                 db: AsyncSession = Depends(get_db)):
    if name not in REPORTS:
        raise HTTPException(404, "Unknown report")
    model, day, fields = REPORTS[name]
    rows = (await db.execute(
        select(model, Employee).join(Employee, Employee.id == model.employee_id)
        .where(model.employee_id.in_(visible_ids(user)), day.between(date_from, date_to))
        .order_by(day, model.id).limit(MAX_ROWS + 1))).all()
    if len(rows) > MAX_ROWS:
        raise HTTPException(422, "Too many rows; narrow the date range")
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(("employee_code", "name", *fields))
    for record, employee in rows:
        writer.writerow(map(safe, (employee.employee_code, employee.full_name,
                                   *(getattr(record, f) for f in fields))))
    audit(db, user.id, "report.exported", None, "report", name=name, rows=len(rows))
    await db.commit()
    return Response(buffer.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{name}.csv"'})

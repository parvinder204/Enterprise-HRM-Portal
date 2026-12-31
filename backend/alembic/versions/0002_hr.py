from uuid import uuid4

from alembic import op

from app.models import hr

revision = "0002"
down_revision = "0001"

TABLES = [m.__table__ for m in (hr.Department, hr.Designation, hr.Employee, hr.Attendance,
                                hr.LeaveType, hr.Holiday, hr.LeaveRequest)]


def upgrade():
    hr.Base.metadata.create_all(op.get_bind(), tables=TABLES)
    op.bulk_insert(hr.LeaveType.__table__, [
        {"id": uuid4(), "name": name, "annual_days": days, "requires_hr": needs_hr}
        for name, days, needs_hr in (("Annual", 18, False), ("Sick", 10, False),
                                     ("Casual", 7, False), ("Unpaid", None, True))])


def downgrade():
    hr.Base.metadata.drop_all(op.get_bind(), tables=TABLES)

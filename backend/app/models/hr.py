from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import ForeignKey, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.auth import Base, Id, User


class Stamped(Id):
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


class Department(Stamped, Base):
    __tablename__ = "departments"
    name: Mapped[str] = mapped_column(String(100), unique=True)
    parent_id: Mapped[UUID | None] = mapped_column(ForeignKey("departments.id"))
    head_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("employees.id", use_alter=True, name="fk_department_head"))
    is_active: Mapped[bool] = mapped_column(default=True)


class Designation(Stamped, Base):
    __tablename__ = "designations"
    name: Mapped[str] = mapped_column(String(100), unique=True)
    is_active: Mapped[bool] = mapped_column(default=True)


class Employee(Stamped, Base):
    __tablename__ = "employees"
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), unique=True)
    employee_code: Mapped[str] = mapped_column(String(30), unique=True)
    department_id: Mapped[UUID | None] = mapped_column(ForeignKey("departments.id"), index=True)
    designation_id: Mapped[UUID | None] = mapped_column(ForeignKey("designations.id"), index=True)
    manager_id: Mapped[UUID | None] = mapped_column(ForeignKey("employees.id"), index=True)
    employment_type: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), default="active", index=True)
    joining_date: Mapped[date]
    work_location: Mapped[str | None] = mapped_column(String(100))
    phone: Mapped[str | None] = mapped_column(String(30))
    date_of_birth: Mapped[date | None]
    address: Mapped[str | None] = mapped_column(String(500))
    emergency_contact: Mapped[str | None] = mapped_column(String(200))
    salary: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    deleted_at: Mapped[datetime | None]
    user: Mapped[User] = relationship(lazy="selectin")

    @property
    def full_name(self) -> str:
        return self.user.full_name

    @property
    def email(self) -> str:
        return self.user.email


class Attendance(Stamped, Base):
    __tablename__ = "attendance_records"
    __table_args__ = (UniqueConstraint("employee_id", "work_date"),)
    employee_id: Mapped[UUID] = mapped_column(ForeignKey("employees.id"))
    work_date: Mapped[date] = mapped_column(index=True)
    check_in: Mapped[datetime]
    check_out: Mapped[datetime | None]
    is_late: Mapped[bool] = mapped_column(default=False)
    left_early: Mapped[bool] = mapped_column(default=False)
    worked_minutes: Mapped[int] = mapped_column(default=0)
    employee: Mapped[Employee] = relationship(lazy="selectin")

    @property
    def employee_name(self) -> str:
        return self.employee.full_name


class LeaveType(Stamped, Base):
    __tablename__ = "leave_types"
    name: Mapped[str] = mapped_column(String(50), unique=True)
    annual_days: Mapped[int | None]
    requires_hr: Mapped[bool] = mapped_column(default=False)


class Holiday(Stamped, Base):
    __tablename__ = "holidays"
    day: Mapped[date] = mapped_column(unique=True)
    name: Mapped[str] = mapped_column(String(100))


class LeaveRequest(Stamped, Base):
    __tablename__ = "leave_requests"
    employee_id: Mapped[UUID] = mapped_column(ForeignKey("employees.id"), index=True)
    leave_type_id: Mapped[UUID] = mapped_column(ForeignKey("leave_types.id"))
    start_date: Mapped[date]
    end_date: Mapped[date]
    days: Mapped[int]
    reason: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    decided_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    employee: Mapped[Employee] = relationship(lazy="selectin")
    leave_type: Mapped[LeaveType] = relationship(lazy="selectin")

    @property
    def employee_name(self) -> str:
        return self.employee.full_name

    @property
    def leave_type_name(self) -> str:
        return self.leave_type.name

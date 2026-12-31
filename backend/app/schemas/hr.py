from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.auth import Email

EmploymentType = Literal["full_time", "part_time", "contract", "intern"]


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID


class NameIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)


class DepartmentIn(NameIn):
    parent_id: UUID | None = None
    head_id: UUID | None = None


class DesignationOut(Out):
    name: str
    is_active: bool


class DepartmentOut(DesignationOut):
    parent_id: UUID | None
    head_id: UUID | None


class Contact(BaseModel):
    phone: str | None = Field(None, max_length=30)
    address: str | None = Field(None, max_length=500)
    emergency_contact: str | None = Field(None, max_length=200)


class EmployeeFields(Contact):
    department_id: UUID | None = None
    designation_id: UUID | None = None
    manager_id: UUID | None = None
    work_location: str | None = Field(None, max_length=100)
    date_of_birth: date | None = None
    salary: Decimal | None = Field(None, ge=0, max_digits=12, decimal_places=2)


class EmployeeCreate(EmployeeFields):
    email: Email
    full_name: str = Field(min_length=2, max_length=150)
    role: Literal["Employee", "Manager"] = "Employee"
    employee_code: str = Field(min_length=1, max_length=30)
    employment_type: EmploymentType
    joining_date: date


class EmployeeUpdate(EmployeeFields):
    employment_type: EmploymentType | None = None
    joining_date: date | None = None
    status: Literal["active", "probation", "notice"] | None = None

    @model_validator(mode="after")
    def required_not_null(self):
        for name in ("employment_type", "joining_date", "status"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} cannot be null")
        return self


class EmployeeOut(Out):
    employee_code: str
    full_name: str
    email: str
    department_id: UUID | None
    designation_id: UUID | None
    manager_id: UUID | None
    employment_type: str
    status: str
    joining_date: date
    work_location: str | None


class EmployeeDetail(EmployeeOut):
    phone: str | None = None
    address: str | None = None
    emergency_contact: str | None = None
    date_of_birth: date | None = None
    salary: Decimal | None = None


class Correction(BaseModel):
    check_in: datetime
    check_out: datetime
    reason: str = Field(min_length=5, max_length=300)

    @model_validator(mode="after")
    def ordered(self):
        if not self.check_in.tzinfo or not self.check_out.tzinfo or self.check_out <= self.check_in:
            raise ValueError("Times need a timezone, and check_out must follow check_in")
        return self


class AttendanceOut(Out):
    employee_id: UUID
    employee_name: str
    work_date: date
    check_in: datetime
    check_out: datetime | None
    is_late: bool
    left_early: bool
    worked_minutes: int


class LeaveIn(BaseModel):
    leave_type_id: UUID
    start_date: date
    end_date: date
    reason: str = Field(min_length=3, max_length=500)

    @model_validator(mode="after")
    def ordered(self):
        if self.end_date < self.start_date or self.start_date.year != self.end_date.year:
            raise ValueError("Dates must be in order and within one calendar year")
        return self


class LeaveOut(Out):
    employee_id: UUID
    employee_name: str
    leave_type_name: str
    leave_type_id: UUID
    start_date: date
    end_date: date
    days: int
    reason: str
    status: str


class HolidayIn(NameIn):
    day: date


class HolidayOut(Out):
    day: date
    name: str


class BalanceOut(BaseModel):
    leave_type_id: UUID
    name: str
    allocated: int | None
    remaining: int | None

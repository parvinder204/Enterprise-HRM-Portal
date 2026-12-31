from datetime import date, datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.schemas.hr import Out

Amount = Annotated[Decimal, Field(max_digits=14, decimal_places=2)]


class CycleIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    start_date: date
    end_date: date
    rating_max: int = Field(5, ge=3, le=10)

    @model_validator(mode="after")
    def ordered(self):
        if self.end_date <= self.start_date:
            raise ValueError("end_date must follow start_date")
        return self


class CycleOut(Out):
    name: str
    start_date: date
    end_date: date
    rating_max: int
    is_open: bool


class Assessment(BaseModel):
    rating: int = Field(ge=1, le=10)
    comment: str = Field(min_length=3, max_length=3000)


class ReviewOut(Out):
    cycle_id: UUID
    employee_id: UUID
    employee_name: str
    status: str
    self_rating: int | None
    self_comment: str | None
    manager_rating: int | None
    manager_comment: str | None


class GoalIn(BaseModel):
    cycle_id: UUID
    employee_id: UUID
    title: str = Field(min_length=3, max_length=150)
    unit: str = Field(min_length=1, max_length=30)
    baseline: Amount = Decimal(0)
    target: Amount

    @model_validator(mode="after")
    def measurable(self):
        if self.target == self.baseline:
            raise ValueError("target must differ from baseline")
        return self


class GoalOut(Out):
    cycle_id: UUID
    employee_id: UUID
    employee_name: str
    title: str
    unit: str
    baseline: Decimal
    target: Decimal
    current: Decimal
    progress: int


class MetricIn(BaseModel):
    value: Amount
    note: str = Field("", max_length=500)


class MetricOut(Out):
    value: Decimal
    note: str
    author_id: UUID
    created_at: datetime

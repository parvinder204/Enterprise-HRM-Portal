from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.schemas.hr import Out

Priority = Literal["low", "medium", "high", "critical"]
ProjectStatus = Literal["planning", "not_started", "in_progress", "on_hold", "completed", "cancelled"]
TaskStatus = Literal["todo", "in_progress", "in_review", "blocked", "completed"]


class Patch(BaseModel):
    nullable: tuple[str, ...] = Field((), exclude=True)

    @model_validator(mode="after")
    def no_nulls(self):
        optional = {"budget", "team_id", "due_date", "lead_id"}
        for name in self.model_fields_set - optional:
            if getattr(self, name) is None:
                raise ValueError(f"{name} cannot be null")
        return self


class Members(BaseModel):
    employee_ids: list[UUID] = Field(max_length=100)


class TeamIn(Members):
    name: str = Field(min_length=2, max_length=100)
    kind: Literal["team", "group"] = "team"
    lead_id: UUID | None = None


class TeamOut(Out):
    name: str
    kind: str
    lead_id: UUID | None
    member_ids: list[UUID]


class ProjectIn(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    description: str = Field("", max_length=2000)
    start_date: date
    end_date: date
    priority: Priority = "medium"
    budget: Decimal | None = Field(None, ge=0, max_digits=14, decimal_places=2)
    manager_id: UUID | None = None
    team_id: UUID | None = None

    @model_validator(mode="after")
    def ordered(self):
        if self.end_date < self.start_date:
            raise ValueError("end_date must not precede start_date")
        return self


class ProjectPatch(Patch):
    name: str | None = Field(None, min_length=2, max_length=150)
    description: str | None = Field(None, max_length=2000)
    start_date: date | None = None
    end_date: date | None = None
    status: ProjectStatus | None = None
    priority: Priority | None = None
    budget: Decimal | None = Field(None, ge=0, max_digits=14, decimal_places=2)


class ProjectOut(Out):
    name: str
    description: str
    start_date: date
    end_date: date
    status: str
    priority: str
    manager_id: UUID
    team_id: UUID | None
    member_ids: list[UUID]
    member_names: list[str]


class ProjectDetail(ProjectOut):
    budget: Decimal | None = None
    progress: int = 0


class MilestoneIn(BaseModel):
    title: str = Field(min_length=2, max_length=150)
    due_date: date
    done: bool = False


class MilestoneOut(Out, MilestoneIn):
    pass


class TaskIn(BaseModel):
    project_id: UUID
    title: str = Field(min_length=2, max_length=150)
    description: str = Field("", max_length=2000)
    priority: Priority = "medium"
    due_date: date | None = None
    dependency_ids: list[UUID] = Field([], max_length=20)


class TaskPatch(Patch):
    title: str | None = Field(None, min_length=2, max_length=150)
    description: str | None = Field(None, max_length=2000)
    priority: Priority | None = None
    due_date: date | None = None
    status: TaskStatus | None = None
    progress: int | None = Field(None, ge=0, le=100)
    dependency_ids: list[UUID] | None = Field(None, max_length=20)


class TaskOut(Out):
    project_id: UUID
    title: str
    description: str
    status: str
    priority: str
    due_date: date | None
    progress: int
    assignee_ids: list[UUID]
    assignee_names: list[str]
    dependency_ids: list[UUID]


class CommentIn(BaseModel):
    body: str = Field(min_length=1, max_length=2000)


class CommentOut(Out):
    author_id: UUID
    author_name: str
    body: str
    created_at: datetime

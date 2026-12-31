from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Column, ForeignKey, Numeric, String, Table
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.auth import User
from app.models.hr import Base, Employee, Stamped


def pair(name: str, left: tuple[str, str], right: tuple[str, str]) -> Table:
    return Table(name, Base.metadata, *(
        Column(col, ForeignKey(f"{table}.id", ondelete="CASCADE"), primary_key=True)
        for col, table in (left, right)))


team_members = pair("team_members", ("team_id", "teams"), ("employee_id", "employees"))
project_members = pair("project_members", ("project_id", "projects"), ("employee_id", "employees"))
task_assignees = pair("task_assignees", ("task_id", "tasks"), ("employee_id", "employees"))
task_dependencies = pair("task_dependencies", ("task_id", "tasks"), ("depends_on_id", "tasks"))


class Team(Stamped, Base):
    __tablename__ = "teams"
    name: Mapped[str] = mapped_column(String(100), unique=True)
    kind: Mapped[str] = mapped_column(String(10))
    owner_id: Mapped[UUID | None] = mapped_column(ForeignKey("employees.id"), index=True)
    lead_id: Mapped[UUID | None] = mapped_column(ForeignKey("employees.id"))
    members: Mapped[list[Employee]] = relationship(secondary=team_members, lazy="selectin")

    @property
    def member_ids(self) -> list[UUID]:
        return [m.id for m in self.members]


class Project(Stamped, Base):
    __tablename__ = "projects"
    name: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(String(2000), default="")
    start_date: Mapped[date]
    end_date: Mapped[date]
    status: Mapped[str] = mapped_column(String(20), default="planning", index=True)
    priority: Mapped[str] = mapped_column(String(10), default="medium")
    budget: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    manager_id: Mapped[UUID] = mapped_column(ForeignKey("employees.id"), index=True)
    team_id: Mapped[UUID | None] = mapped_column(ForeignKey("teams.id"))
    archived_at: Mapped[datetime | None]
    members: Mapped[list[Employee]] = relationship(secondary=project_members, lazy="selectin")

    @property
    def member_ids(self) -> list[UUID]:
        return [m.id for m in self.members]

    @property
    def member_names(self) -> list[str]:
        return [m.full_name for m in self.members]


class Milestone(Stamped, Base):
    __tablename__ = "project_milestones"
    project_id: Mapped[UUID] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(150))
    due_date: Mapped[date]
    done: Mapped[bool] = mapped_column(default=False)


class Task(Stamped, Base):
    __tablename__ = "tasks"
    project_id: Mapped[UUID] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(String(2000), default="")
    status: Mapped[str] = mapped_column(String(20), default="todo", index=True)
    priority: Mapped[str] = mapped_column(String(10), default="medium")
    due_date: Mapped[date | None] = mapped_column(index=True)
    progress: Mapped[int] = mapped_column(default=0)
    assignees: Mapped[list[Employee]] = relationship(secondary=task_assignees, lazy="selectin")
    dependencies: Mapped[list["Task"]] = relationship(
        secondary=task_dependencies, lazy="selectin",
        primaryjoin="Task.id == task_dependencies.c.task_id",
        secondaryjoin="Task.id == task_dependencies.c.depends_on_id")

    @property
    def assignee_ids(self) -> list[UUID]:
        return [a.id for a in self.assignees]

    @property
    def assignee_names(self) -> list[str]:
        return [a.full_name for a in self.assignees]

    @property
    def dependency_ids(self) -> list[UUID]:
        return [d.id for d in self.dependencies]


class TaskComment(Stamped, Base):
    __tablename__ = "task_comments"
    task_id: Mapped[UUID] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), index=True)
    author_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    body: Mapped[str] = mapped_column(String(2000))
    author: Mapped[User] = relationship(lazy="selectin")

    @property
    def author_name(self) -> str:
        return self.author.full_name

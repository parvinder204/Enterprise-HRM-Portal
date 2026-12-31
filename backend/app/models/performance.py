from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.comms import Base, Stamped
from app.models.hr import Employee


class Cycle(Stamped, Base):
    __tablename__ = "performance_cycles"
    name: Mapped[str] = mapped_column(String(100), unique=True)
    start_date: Mapped[date]
    end_date: Mapped[date]
    rating_max: Mapped[int] = mapped_column(default=5)
    is_open: Mapped[bool] = mapped_column(default=True)


class Review(Stamped, Base):
    __tablename__ = "performance_reviews"
    __table_args__ = (UniqueConstraint("cycle_id", "employee_id"),)
    cycle_id: Mapped[UUID] = mapped_column(ForeignKey("performance_cycles.id"))
    employee_id: Mapped[UUID] = mapped_column(ForeignKey("employees.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="pending_self")
    self_rating: Mapped[int | None]
    self_comment: Mapped[str | None] = mapped_column(String(3000))
    manager_rating: Mapped[int | None]
    manager_comment: Mapped[str | None] = mapped_column(String(3000))
    reviewer_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    employee: Mapped[Employee] = relationship(lazy="selectin")

    @property
    def employee_name(self) -> str:
        return self.employee.full_name


class Goal(Stamped, Base):
    __tablename__ = "performance_goals"
    cycle_id: Mapped[UUID] = mapped_column(ForeignKey("performance_cycles.id"), index=True)
    employee_id: Mapped[UUID] = mapped_column(ForeignKey("employees.id"), index=True)
    title: Mapped[str] = mapped_column(String(150))
    unit: Mapped[str] = mapped_column(String(30))
    baseline: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    target: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    current: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    employee: Mapped[Employee] = relationship(lazy="selectin")

    @property
    def employee_name(self) -> str:
        return self.employee.full_name

    @property
    def progress(self) -> int:
        ratio = (self.current - self.baseline) / (self.target - self.baseline)
        return round(max(0, min(ratio, 1)) * 100)


class Metric(Stamped, Base):
    __tablename__ = "performance_metrics"
    goal_id: Mapped[UUID] = mapped_column(ForeignKey("performance_goals.id", ondelete="CASCADE"), index=True)
    author_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    value: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    note: Mapped[str] = mapped_column(String(500), default="")

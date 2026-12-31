from datetime import datetime
from uuid import UUID

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.document import Base, Stamped


class Announcement(Stamped, Base):
    __tablename__ = "announcements"
    title: Mapped[str] = mapped_column(String(150))
    body: Mapped[str] = mapped_column(String(4000))
    scope: Mapped[str] = mapped_column(String(12))
    scope_id: Mapped[UUID | None]
    important: Mapped[bool] = mapped_column(default=False)
    publish_at: Mapped[datetime] = mapped_column(index=True)
    expires_at: Mapped[datetime | None]
    author_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    notified_at: Mapped[datetime | None]
    deleted_at: Mapped[datetime | None]

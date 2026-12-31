from datetime import datetime
from uuid import UUID

from sqlalchemy import ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.auth import User
from app.models.work import Base, Stamped


def user_fk(**kw) -> Mapped[UUID]:
    return mapped_column(ForeignKey("users.id", ondelete="CASCADE"), **kw)


class ConversationMember(Base):
    __tablename__ = "conversation_members"
    conversation_id: Mapped[UUID] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[UUID] = user_fk(primary_key=True, index=True)
    last_read_at: Mapped[datetime | None]
    last_delivered_at: Mapped[datetime | None]
    user: Mapped[User] = relationship(lazy="selectin")

    @property
    def full_name(self) -> str:
        return self.user.full_name


class Conversation(Stamped, Base):
    __tablename__ = "conversations"
    kind: Mapped[str] = mapped_column(String(10))
    title: Mapped[str | None] = mapped_column(String(100))
    direct_key: Mapped[str | None] = mapped_column(String(80), unique=True)
    team_id: Mapped[UUID | None] = mapped_column(ForeignKey("teams.id"), unique=True)
    members: Mapped[list[ConversationMember]] = relationship(lazy="selectin", cascade="all, delete-orphan")

    @property
    def user_ids(self) -> list[UUID]:
        return [m.user_id for m in self.members]


class Message(Stamped, Base):
    __tablename__ = "messages"
    __table_args__ = (UniqueConstraint("sender_id", "client_id"),
                      Index("ix_messages_history", "conversation_id", "created_at", "id"))
    conversation_id: Mapped[UUID] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"))
    sender_id: Mapped[UUID] = user_fk()
    client_id: Mapped[UUID]
    body: Mapped[str] = mapped_column(String(4000))


class Notification(Stamped, Base):
    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notifications_feed", "user_id", "created_at", "id"),)
    user_id: Mapped[UUID] = user_fk()
    category: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(150))
    body: Mapped[str] = mapped_column(String(500))
    read_at: Mapped[datetime | None]
    dedupe_key: Mapped[str | None] = mapped_column(String(150), unique=True)


class Preference(Base):
    __tablename__ = "notification_preferences"
    user_id: Mapped[UUID] = user_fk(primary_key=True)
    category: Mapped[str] = mapped_column(String(20), primary_key=True)
    in_app: Mapped[bool]
    email: Mapped[bool]

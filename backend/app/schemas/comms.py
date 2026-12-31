from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.hr import Out

Category = Literal["message", "project", "task", "leave", "announcement", "hr"]


class ConversationIn(BaseModel):
    user_ids: list[UUID] = Field([], max_length=50)
    title: str | None = Field(None, min_length=2, max_length=100)
    team_id: UUID | None = None


class MemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    user_id: UUID
    full_name: str
    last_read_at: datetime | None
    last_delivered_at: datetime | None


class ConversationOut(Out):
    kind: str
    title: str | None
    members: list[MemberOut]
    updated_at: datetime
    unread: int = 0


class MessageIn(BaseModel):
    client_id: UUID
    body: str = Field(min_length=1, max_length=4000)


class MessageOut(Out):
    conversation_id: UUID
    sender_id: UUID
    client_id: UUID
    body: str
    created_at: datetime


class NotificationOut(Out):
    category: str
    title: str
    body: str
    read_at: datetime | None
    created_at: datetime


class MessageFeed(BaseModel):
    items: list[MessageOut]
    next_cursor: UUID | None


class NotificationFeed(BaseModel):
    items: list[NotificationOut]
    next_cursor: UUID | None
    unread: int


class PreferenceIn(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    category: Category
    in_app: bool
    email: bool


class Contact(Out):
    full_name: str

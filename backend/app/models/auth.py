from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import JSON, Column, DateTime, ForeignKey, String, Table, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True)}


class Id:
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)


def link(name: str, left: str, right: str) -> Table:
    return Table(name, Base.metadata, *(
        Column(f"{t}_id", ForeignKey(f"{t}s.id", ondelete="CASCADE"), primary_key=True) for t in (left, right)))


user_roles = link("user_roles", "user", "role")
role_permissions = link("role_permissions", "role", "permission")


class Permission(Id, Base):
    __tablename__ = "permissions"
    name: Mapped[str] = mapped_column(String(64), unique=True)


class Role(Id, Base):
    __tablename__ = "roles"
    name: Mapped[str] = mapped_column(String(64), unique=True)
    permissions: Mapped[list[Permission]] = relationship(secondary=role_permissions, lazy="selectin")


class User(Id, Base):
    __tablename__ = "users"
    email: Mapped[str] = mapped_column(String(254), unique=True)
    full_name: Mapped[str] = mapped_column(String(150))
    password_hash: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(default=True)
    failed_attempts: Mapped[int] = mapped_column(default=0)
    locked_until: Mapped[datetime | None]
    email_verified_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
    roles: Mapped[list[Role]] = relationship(secondary=user_roles, lazy="selectin")

    @property
    def role_names(self) -> list[str]:
        return [r.name for r in self.roles]

    @property
    def permission_names(self) -> list[str]:
        return sorted({p.name for r in self.roles for p in r.permissions})


class TokenColumns(Id):
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime]


class RefreshSession(TokenColumns, Base):
    __tablename__ = "refresh_sessions"
    family_id: Mapped[UUID] = mapped_column(index=True)
    revoked_at: Mapped[datetime | None]


class PasswordResetToken(TokenColumns, Base):
    __tablename__ = "password_reset_tokens"
    used_at: Mapped[datetime | None]


class AuditLog(Id, Base):
    __tablename__ = "audit_logs"
    actor_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    action: Mapped[str] = mapped_column(String(64), index=True)
    resource_type: Mapped[str] = mapped_column(String(64))
    resource_id: Mapped[UUID | None]
    meta: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), index=True)

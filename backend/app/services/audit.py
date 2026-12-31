from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth import AuditLog


def audit(db: AsyncSession, actor: UUID | None, action: str, resource: UUID | None = None,
          kind: str = "user", **meta) -> None:
    db.add(AuditLog(actor_id=actor, action=action, resource_type=kind, resource_id=resource, meta=meta))

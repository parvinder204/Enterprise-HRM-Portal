import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def pk():
    return sa.Column("id", sa.Uuid, primary_key=True)


def ts(name, nullable=True, default=False):
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable,
                     server_default=sa.func.now() if default else None)


def fk(name, target, **kw):
    return sa.Column(name, sa.Uuid, sa.ForeignKey(target, ondelete=kw.pop("ondelete", "CASCADE")), **kw)


def upgrade():
    op.create_table("users", pk(),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
        sa.Column("full_name", sa.String(150), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False),
        sa.Column("failed_attempts", sa.Integer, nullable=False),
        ts("locked_until"), ts("email_verified_at"),
        ts("created_at", False, True), ts("updated_at", False, True))
    for table in ("roles", "permissions"):
        op.create_table(table, pk(), sa.Column("name", sa.String(64), nullable=False, unique=True))
    op.create_table("user_roles",
        fk("user_id", "users.id", primary_key=True), fk("role_id", "roles.id", primary_key=True))
    op.create_table("role_permissions",
        fk("role_id", "roles.id", primary_key=True), fk("permission_id", "permissions.id", primary_key=True))
    for table, extra in (("refresh_sessions", "revoked_at"), ("password_reset_tokens", "used_at")):
        family = [sa.Column("family_id", sa.Uuid, nullable=False, index=True)] if table == "refresh_sessions" else []
        op.create_table(table, pk(), fk("user_id", "users.id", nullable=False, index=True), *family,
            sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
            ts("expires_at", False), ts(extra))
    op.create_table("audit_logs", pk(),
        fk("actor_id", "users.id", ondelete="SET NULL", index=True),
        sa.Column("action", sa.String(64), nullable=False, index=True),
        sa.Column("resource_type", sa.String(64), nullable=False),
        sa.Column("resource_id", sa.Uuid),
        sa.Column("meta", sa.JSON, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True))


def downgrade():
    for table in ("audit_logs", "password_reset_tokens", "refresh_sessions",
                  "role_permissions", "user_roles", "permissions", "roles", "users"):
        op.drop_table(table)

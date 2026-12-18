"""users authentication and notification outbox

Revision ID: 39be6d18f7f2
Revises:
Create Date: 2026-12-18 15:41:29.210178

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "39be6d18f7f2"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "auth_throttle",
        sa.Column("bucket", sa.String(), nullable=False),
        sa.Column("until", sa.DateTime(timezone=True), nullable=False),
        sa.Column("hits", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("bucket"),
    )
    op.create_index(op.f("ix_auth_throttle_until"), "auth_throttle", ["until"], unique=False)
    op.create_table(
        "users_account",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("locale", sa.String(length=2), nullable=False),
        sa.Column("region", sa.String(length=2), nullable=True),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("closing_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("locale IN ('en','fr')"),
        sa.CheckConstraint("status IN ('pending','active','suspended','closing')"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_users_account_closing_at"), "users_account", ["closing_at"], unique=False
    )
    op.create_table(
        "auth_action",
        sa.Column("digest", sa.String(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("purpose", sa.String(), nullable=False),
        sa.Column("expires", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users_account.id"],
        ),
        sa.PrimaryKeyConstraint("digest"),
    )
    op.create_index(op.f("ix_auth_action_expires"), "auth_action", ["expires"], unique=False)
    op.create_index(op.f("ix_auth_action_user_id"), "auth_action", ["user_id"], unique=False)
    op.create_table(
        "auth_credential",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("password_hash", sa.String(), nullable=False),
        sa.Column("role", sa.String(), nullable=False),
        sa.Column("factor", sa.LargeBinary(), nullable=True),
        sa.Column("last_step", sa.Integer(), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("role IN ('learner','editor','reviewer','auditor')"),
        sa.CheckConstraint("email=lower(email)"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users_account.id"],
        ),
        sa.PrimaryKeyConstraint("user_id"),
        sa.UniqueConstraint("email"),
    )
    op.create_table(
        "auth_session",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(), nullable=False),
        sa.Column("created", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires", sa.DateTime(timezone=True), nullable=False),
        sa.Column("idle_until", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users_account.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_auth_session_user_id"), "auth_session", ["user_id"], unique=False)
    op.create_table(
        "notifications_delivery",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("action_digest", sa.String(), nullable=False),
        sa.Column("envelope", sa.LargeBinary(), nullable=True),
        sa.Column("state", sa.String(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("due", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires", sa.DateTime(timezone=True), nullable=False),
        sa.Column("lease", sa.Uuid(), nullable=True),
        sa.Column("lease_until", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users_account.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("action_digest"),
    )
    op.create_index(
        op.f("ix_notifications_delivery_due"), "notifications_delivery", ["due"], unique=False
    )
    op.create_index(
        op.f("ix_notifications_delivery_expires"),
        "notifications_delivery",
        ["expires"],
        unique=False,
    )
    op.create_index(
        op.f("ix_notifications_delivery_user_id"),
        "notifications_delivery",
        ["user_id"],
        unique=False,
    )
    op.create_table(
        "auth_refresh",
        sa.Column("digest", sa.String(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("used", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["auth_session.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("digest"),
    )
    op.create_index(
        op.f("ix_auth_refresh_session_id"), "auth_refresh", ["session_id"], unique=False
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f("ix_auth_refresh_session_id"), table_name="auth_refresh")
    op.drop_table("auth_refresh")
    op.drop_index(op.f("ix_notifications_delivery_user_id"), table_name="notifications_delivery")
    op.drop_index(op.f("ix_notifications_delivery_expires"), table_name="notifications_delivery")
    op.drop_index(op.f("ix_notifications_delivery_due"), table_name="notifications_delivery")
    op.drop_table("notifications_delivery")
    op.drop_index(op.f("ix_auth_session_user_id"), table_name="auth_session")
    op.drop_table("auth_session")
    op.drop_table("auth_credential")
    op.drop_index(op.f("ix_auth_action_user_id"), table_name="auth_action")
    op.drop_index(op.f("ix_auth_action_expires"), table_name="auth_action")
    op.drop_table("auth_action")
    op.drop_index(op.f("ix_users_account_closing_at"), table_name="users_account")
    op.drop_table("users_account")
    op.drop_index(op.f("ix_auth_throttle_until"), table_name="auth_throttle")
    op.drop_table("auth_throttle")

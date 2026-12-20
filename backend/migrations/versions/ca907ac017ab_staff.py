"""Isolated staff management and bounded reporting."""

import sqlalchemy as sa
from alembic import op

revision = "ca907ac017ab"
down_revision = "b9f14ec31501"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("auth_credential_role_check", "auth_credential", type_="check")
    op.create_check_constraint(
        "auth_credential_role_check",
        "auth_credential",
        "role IN ('learner','editor','reviewer','auditor','administrator')",
    )
    op.add_column(
        "users_account", sa.Column("registered_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_table(
        "administration_event",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("actor", sa.Uuid(), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False),
        *(
            sa.Column(field, sa.String(), nullable=False)
            for field in ("action", "resource", "reason", "outcome", "previous")
        ),
    )
    op.execute(
        "CREATE TRIGGER frozen BEFORE UPDATE OR DELETE ON administration_event "
        "FOR EACH ROW EXECUTE FUNCTION publication_frozen()"
    )
    for table, col in [
        ("users_account", "registered_at"),
        ("progress_observation", "occurred_at"),
        ("questions_practice_session", "started"),
        ("examinations_attempt", "started"),
        ("administration_event", "at"),
        ("publication_audit", "at"),
        ("publication_import_event", "at"),
    ]:
        op.create_index("ix_report_" + table, table, [col])


def downgrade() -> None:
    raise RuntimeError("Preserve administrative decisions. Restore a verified backup.")

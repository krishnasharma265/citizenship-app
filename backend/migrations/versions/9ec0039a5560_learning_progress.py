"""learning_progress

Revision ID: 9ec0039a5560
Revises: 6bb9e08194f5
Create Date: 2026-12-18 20:34:36.302261

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "9ec0039a5560"
down_revision: str | Sequence[str] | None = "6bb9e08194f5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_index(
        "ix_exam_finalized",
        "examinations_attempt",
        ["learner", "finalized"],
        unique=False,
        postgresql_where=sa.text("state='COMPLETED'"),
    )
    op.alter_column("progress_observation", "correct", existing_type=sa.BOOLEAN(), nullable=True)
    op.create_index(
        "ix_progress_time", "progress_observation", ["learner", "occurred_at", "id"], unique=False
    )
    op.create_index(
        "uq_lesson_completion",
        "progress_observation",
        ["learner", "revision"],
        unique=True,
        postgresql_where=sa.text("evidence='lesson'"),
    )

    op.drop_constraint("progress_observation_check", "progress_observation", type_="check")
    op.create_check_constraint(
        "progress_observation_check",
        "progress_observation",
        "jsonb_array_length(concepts)>0 AND ((evidence IN ('practice','mock') "
        "AND correct IS NOT NULL) OR (evidence='lesson' AND correct IS NULL))",
    )
    op.execute("""
    CREATE FUNCTION preserve_progress() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF TG_OP='DELETE' AND NOT EXISTS (
            SELECT FROM users_account WHERE id=OLD.learner
        ) THEN RETURN OLD; END IF;
        RAISE EXCEPTION 'immutable learning evidence';
    END $$""")
    op.execute("""CREATE TRIGGER preserve_evidence BEFORE UPDATE OR DELETE
        ON progress_observation FOR EACH ROW EXECUTE FUNCTION preserve_progress()""")


def downgrade() -> None:
    """Downgrade schema, removing lesson completions."""
    op.execute("DROP TRIGGER preserve_evidence ON progress_observation")
    op.execute("DROP FUNCTION preserve_progress()")
    op.execute("DELETE FROM progress_observation WHERE evidence='lesson'")
    op.drop_constraint("progress_observation_check", "progress_observation", type_="check")
    op.create_check_constraint(
        "progress_observation_check",
        "progress_observation",
        "evidence IN ('practice','mock') AND jsonb_array_length(concepts)>0",
    )
    op.drop_index(
        "uq_lesson_completion",
        table_name="progress_observation",
        postgresql_where=sa.text("evidence='lesson'"),
    )
    op.drop_index("ix_progress_time", table_name="progress_observation")
    op.alter_column("progress_observation", "correct", existing_type=sa.BOOLEAN(), nullable=False)
    op.drop_index(
        "ix_exam_finalized",
        table_name="examinations_attempt",
        postgresql_where=sa.text("state='COMPLETED'"),
    )

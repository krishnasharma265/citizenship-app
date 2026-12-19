"""practice

Revision ID: 2eb0f5165dd5
Revises: 980d51d34974
Create Date: 2026-12-18 19:02:35.649309

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "2eb0f5165dd5"
down_revision: str | Sequence[str] | None = "980d51d34974"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "progress_observation",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("learner", sa.Uuid(), nullable=False),
        sa.Column("revision", sa.Uuid(), nullable=False),
        sa.Column("concepts", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("correct", sa.Boolean(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("evidence", sa.String(), nullable=False),
        sa.CheckConstraint("evidence='practice' AND jsonb_array_length(concepts)>0"),
        sa.ForeignKeyConstraint(["learner"], ["users_account.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_observation_history",
        "progress_observation",
        ["learner", "evidence", "occurred_at"],
        unique=False,
    )
    op.create_table(
        "questions_practice_session",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("learner", sa.Uuid(), nullable=True),
        sa.Column("guest_digest", sa.String(), nullable=True),
        sa.Column("locale", sa.String(), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("started", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("locale IN ('en','fr') AND size BETWEEN 1 AND 50"),
        sa.CheckConstraint("(learner IS NULL) <> (guest_digest IS NULL)"),
        sa.CheckConstraint("completed IS NULL OR completed >= started"),
        sa.ForeignKeyConstraint(["learner"], ["users_account.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_practice_history",
        "questions_practice_session",
        ["learner", "started", "id"],
        unique=False,
    )
    op.create_table(
        "questions_practice_turn",
        sa.Column("session", sa.Uuid(), nullable=False),
        sa.Column("revision", sa.Uuid(), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("ordering", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("submission", sa.Uuid(), nullable=True),
        sa.Column("choice_digest", sa.String(), nullable=True),
        sa.Column("correct", sa.Boolean(), nullable=True),
        sa.Column("answered", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "(submission IS NULL) = (answered IS NULL) AND "
            "(submission IS NULL) = (choice_digest IS NULL) AND "
            "(answered IS NOT NULL OR correct IS NULL)"
        ),
        sa.CheckConstraint(
            "ordinal BETWEEN 1 AND 50 AND jsonb_array_length(ordering) BETWEEN 2 AND 8"
        ),
        sa.ForeignKeyConstraint(
            ["revision"],
            ["questions_question_revision.release_id"],
        ),
        sa.ForeignKeyConstraint(["session"], ["questions_practice_session.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("session", "revision"),
        sa.UniqueConstraint("session", "ordinal"),
        sa.UniqueConstraint("submission"),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("questions_practice_turn")
    op.drop_index("ix_practice_history", table_name="questions_practice_session")
    op.drop_table("questions_practice_session")
    op.drop_index("ix_observation_history", table_name="progress_observation")
    op.drop_table("progress_observation")

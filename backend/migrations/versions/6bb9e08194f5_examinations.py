"""examinations

Revision ID: 6bb9e08194f5
Revises: 2eb0f5165dd5
Create Date: 2026-12-18 20:10:55.193244

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "6bb9e08194f5"
down_revision: str | Sequence[str] | None = "2eb0f5165dd5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""

    op.create_table(
        "examinations_attempt",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("learner", sa.Uuid(), nullable=False),
        sa.Column("key", sa.Uuid(), nullable=False),
        sa.Column("locale", sa.String(length=2), nullable=False),
        sa.Column("spec", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("started", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deadline", sa.DateTime(timezone=True), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("state", sa.String(), nullable=False),
        sa.Column("answers", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "result", postgresql.JSONB(none_as_null=True, astext_type=sa.Text()), nullable=True
        ),
        sa.Column("finalized", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "(state='IN_PROGRESS' AND finalized IS NULL AND result IS NULL) OR "
            "(state='COMPLETED' AND finalized IS NOT NULL AND result IS NOT NULL) OR "
            "(state='INVALIDATED' AND finalized IS NOT NULL AND result IS NULL)"
        ),
        sa.CheckConstraint("deadline > started AND version>0 AND locale IN ('en','fr')"),
        sa.ForeignKeyConstraint(["learner"], ["users_account.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("learner", "key"),
    )
    op.create_index(
        "ix_exam_due",
        "examinations_attempt",
        ["deadline", "id"],
        unique=False,
        postgresql_where=sa.text("state='IN_PROGRESS'"),
    )
    op.create_table(
        "examinations_item",
        sa.Column("attempt", sa.Uuid(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("revision", sa.Uuid(), nullable=False),
        sa.Column("identity", sa.String(), nullable=False),
        sa.Column("options", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.CheckConstraint("position>0 AND jsonb_array_length(options)>=2"),
        sa.ForeignKeyConstraint(["attempt"], ["examinations_attempt.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["revision"],
            ["questions_question_revision.release_id"],
        ),
        sa.PrimaryKeyConstraint("attempt", "position"),
        sa.UniqueConstraint("attempt", "identity"),
        sa.UniqueConstraint("attempt", "revision"),
    )

    op.drop_constraint("progress_observation_check", "progress_observation", type_="check")
    op.create_check_constraint(
        "progress_observation_check",
        "progress_observation",
        "evidence IN ('practice','mock') AND jsonb_array_length(concepts)>0",
    )
    op.execute("""
    CREATE FUNCTION guard_exam() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF TG_TABLE_NAME = 'examinations_item' THEN
            IF TG_OP = 'DELETE' AND NOT EXISTS (
                SELECT FROM examinations_attempt WHERE id=OLD.attempt
            ) THEN RETURN OLD; END IF;
            RAISE EXCEPTION 'immutable exam pin';
        END IF;
        IF OLD.state <> 'IN_PROGRESS' OR NEW.version <> OLD.version+1 OR
           (NEW.id,NEW.learner,NEW.key,NEW.spec,NEW.locale,NEW.started,NEW.deadline)
           IS DISTINCT FROM
           (OLD.id,OLD.learner,OLD.key,OLD.spec,OLD.locale,OLD.started,OLD.deadline)
        THEN RAISE EXCEPTION 'immutable exam record'; END IF;
        RETURN NEW;
    END $$""")
    op.execute("""CREATE TRIGGER preserve_attempt BEFORE UPDATE ON examinations_attempt
        FOR EACH ROW EXECUTE FUNCTION guard_exam()""")
    op.execute("""CREATE TRIGGER preserve_pin BEFORE UPDATE OR DELETE ON examinations_item
        FOR EACH ROW EXECUTE FUNCTION guard_exam()""")


def downgrade() -> None:
    """Downgrade schema, removing mock evidence alongside attempts."""
    op.execute("DELETE FROM progress_observation WHERE evidence='mock'")
    op.drop_constraint("progress_observation_check", "progress_observation", type_="check")
    op.create_check_constraint(
        "progress_observation_check",
        "progress_observation",
        "evidence='practice' AND jsonb_array_length(concepts)>0",
    )

    op.drop_table("examinations_item")
    op.drop_index(
        "ix_exam_due",
        table_name="examinations_attempt",
        postgresql_where=sa.text("state='IN_PROGRESS'"),
    )
    op.drop_table("examinations_attempt")
    op.execute("DROP FUNCTION guard_exam()")

"""bilingual publication and feature snapshots

Revision ID: 980d51d34974
Revises: 39be6d18f7f2
Create Date: 2026-12-18 16:12:54.804031

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "980d51d34974"
down_revision: str | Sequence[str] | None = "39be6d18f7f2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


IMMUTABLE = (
    "publication_audit",
    "publication_dependency",
    "publication_identity",
    "legal_content_source_revision",
    "legal_content_rule_revision",
    "learning_chapter_revision",
    "learning_topic_revision",
    "learning_concept_revision",
    "learning_lesson_revision",
    "questions_question_revision",
    "citizenship_guidance_guide_revision",
)


def upgrade() -> None:
    """Upgrade schema."""

    op.create_table(
        "publication_identity",
        sa.Column("key", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("pool", sa.String(), nullable=True),
        sa.CheckConstraint(
            "(kind='question' and pool is not null and pool in ('practice','mock')) "
            "or (kind!='question' and pool is null)"
        ),
        sa.CheckConstraint(
            "kind in ('source','rule','chapter','topic','concept','lesson','guide','question')"
        ),
        sa.PrimaryKeyConstraint("key"),
    )
    op.create_index("ix_identity_kind_pool", "publication_identity", ["kind", "pool"], unique=False)
    op.create_table(
        "publication_release",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("key", sa.String(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("fingerprint", sa.String(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("author", sa.Uuid(), nullable=False),
        sa.Column("reviewer", sa.Uuid(), nullable=True),
        sa.Column("state", sa.String(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=True),
        sa.Column("effective_until", sa.Date(), nullable=True),
        sa.Column("review_due", sa.Date(), nullable=False),
        sa.CheckConstraint(
            "state in ('draft','in_review','published','withdrawn','rejected','superseded')"
        ),
        sa.CheckConstraint(
            "state not in ('published','superseded','withdrawn') or reviewer is not null"
        ),
        sa.CheckConstraint("reviewer is null or reviewer <> author"),
        sa.CheckConstraint("revision > 0 and version > 0"),
        sa.ForeignKeyConstraint(
            ["key"],
            ["publication_identity.key"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("key", "revision"),
    )
    op.create_index(
        "ix_release_read", "publication_release", ["state", "position", "key"], unique=False
    )
    op.create_index("ix_release_review", "publication_release", ["review_due"], unique=False)
    op.create_index(
        "uq_release_current",
        "publication_release",
        ["key"],
        unique=True,
        postgresql_where=sa.text("state = 'published'"),
    )
    op.create_table(
        "citizenship_guidance_guide_revision",
        sa.Column("release_id", sa.Uuid(), nullable=False),
        sa.Column("document", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["release_id"],
            ["publication_release.id"],
        ),
        sa.PrimaryKeyConstraint("release_id"),
    )
    op.create_table(
        "learning_chapter_revision",
        sa.Column("release_id", sa.Uuid(), nullable=False),
        sa.Column("document", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["release_id"],
            ["publication_release.id"],
        ),
        sa.PrimaryKeyConstraint("release_id"),
    )
    op.create_table(
        "learning_concept_revision",
        sa.Column("release_id", sa.Uuid(), nullable=False),
        sa.Column("document", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["release_id"],
            ["publication_release.id"],
        ),
        sa.PrimaryKeyConstraint("release_id"),
    )
    op.create_table(
        "learning_lesson_revision",
        sa.Column("release_id", sa.Uuid(), nullable=False),
        sa.Column("document", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["release_id"],
            ["publication_release.id"],
        ),
        sa.PrimaryKeyConstraint("release_id"),
    )
    op.create_table(
        "learning_topic_revision",
        sa.Column("release_id", sa.Uuid(), nullable=False),
        sa.Column("document", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["release_id"],
            ["publication_release.id"],
        ),
        sa.PrimaryKeyConstraint("release_id"),
    )
    op.create_table(
        "legal_content_rule_revision",
        sa.Column("release_id", sa.Uuid(), nullable=False),
        sa.Column("document", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["release_id"],
            ["publication_release.id"],
        ),
        sa.PrimaryKeyConstraint("release_id"),
    )
    op.create_table(
        "legal_content_source_revision",
        sa.Column("release_id", sa.Uuid(), nullable=False),
        sa.Column("document", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["release_id"],
            ["publication_release.id"],
        ),
        sa.PrimaryKeyConstraint("release_id"),
    )
    op.create_table(
        "publication_audit",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("release_id", sa.Uuid(), nullable=False),
        sa.Column("actor", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(), nullable=False),
        sa.Column("reason", sa.String(), nullable=False),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["release_id"],
            ["publication_release.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_publication_audit_release_id"), "publication_audit", ["release_id"], unique=False
    )
    op.create_table(
        "publication_dependency",
        sa.Column("owner", sa.Uuid(), nullable=False),
        sa.Column("target", sa.Uuid(), nullable=False),
        sa.CheckConstraint("owner <> target"),
        sa.ForeignKeyConstraint(
            ["owner"],
            ["publication_release.id"],
        ),
        sa.ForeignKeyConstraint(
            ["target"],
            ["publication_release.id"],
        ),
        sa.PrimaryKeyConstraint("owner", "target"),
    )
    op.create_index(
        op.f("ix_publication_dependency_target"), "publication_dependency", ["target"], unique=False
    )
    op.create_table(
        "questions_question_revision",
        sa.Column("release_id", sa.Uuid(), nullable=False),
        sa.Column("document", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["release_id"],
            ["publication_release.id"],
        ),
        sa.PrimaryKeyConstraint("release_id"),
    )

    op.execute("""
        CREATE FUNCTION publication_frozen() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'immutable publication record';
        END $$""")
    for table in IMMUTABLE:
        op.execute(
            f"CREATE TRIGGER frozen BEFORE UPDATE OR DELETE ON {table} "
            "FOR EACH ROW EXECUTE FUNCTION publication_frozen()"
        )
    op.execute("""
        CREATE TRIGGER release_frozen BEFORE DELETE OR UPDATE OF
        id, key, revision, fingerprint, position, author, effective_from,
        effective_until, review_due ON publication_release
        FOR EACH ROW EXECUTE FUNCTION publication_frozen()""")


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_table("questions_question_revision")
    op.drop_index(op.f("ix_publication_dependency_target"), table_name="publication_dependency")
    op.drop_table("publication_dependency")
    op.drop_index(op.f("ix_publication_audit_release_id"), table_name="publication_audit")
    op.drop_table("publication_audit")
    op.drop_table("legal_content_source_revision")
    op.drop_table("legal_content_rule_revision")
    op.drop_table("learning_topic_revision")
    op.drop_table("learning_lesson_revision")
    op.drop_table("learning_concept_revision")
    op.drop_table("learning_chapter_revision")
    op.drop_table("citizenship_guidance_guide_revision")
    op.drop_index(
        "uq_release_current",
        table_name="publication_release",
        postgresql_where=sa.text("state = 'published'"),
    )
    op.drop_index("ix_release_review", table_name="publication_release")
    op.drop_index("ix_release_read", table_name="publication_release")
    op.drop_table("publication_release")
    op.drop_index("ix_identity_kind_pool", table_name="publication_identity")
    op.drop_table("publication_identity")
    op.execute("DROP FUNCTION publication_frozen()")

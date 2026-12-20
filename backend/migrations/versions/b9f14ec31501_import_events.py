"""Append-only bulk validation and execution receipts."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "b9f14ec31501"
down_revision = "ae9d20fe2310"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "publication_import_event",
        sa.Column("import_id", sa.Uuid(), primary_key=True),
        sa.Column("final", sa.Boolean(), primary_key=True),
        sa.Column("actor", sa.Uuid(), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("checksum", sa.String(), nullable=False),
        sa.Column("schema_version", sa.Integer(), nullable=False),
        sa.Column("content_type", sa.String(), nullable=False),
        sa.Column("policy", sa.String(), nullable=False),
        sa.Column("file_format", sa.String(), nullable=False),
        sa.Column("outcome", sa.String(), nullable=False),
        sa.Column("snapshot", sa.BigInteger(), nullable=False),
        sa.Column("result", JSONB(), nullable=False),
    )
    op.create_index("ix_import_actor_at", "publication_import_event", ["actor", "at"])
    op.execute(
        "CREATE TRIGGER frozen BEFORE UPDATE OR DELETE ON publication_import_event "
        "FOR EACH ROW EXECUTE FUNCTION publication_frozen()"
    )


def downgrade() -> None:
    raise RuntimeError("Import audit history is append-only. Restore a verified backup.")

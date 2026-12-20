"""Correlate committed editorial mutations without rewriting frozen history."""

import sqlalchemy as sa
from alembic import op

revision = "d89ad423c712"
down_revision = "9ec0039a5560"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("publication_audit", sa.Column("request_id", sa.Uuid(), nullable=True))
    op.add_column("publication_audit", sa.Column("outcome", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("publication_audit", "outcome")
    op.drop_column("publication_audit", "request_id")

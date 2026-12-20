"""Keep staff proposals separate from immutable runtime attempt snapshots."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "f281ba374a29"
down_revision = "d89ad423c712"
branch_labels = None
depends_on = None

KINDS = "'source','rule','chapter','topic','concept','lesson','guide','question'"


def kinds(extra: str) -> None:
    name = "publication_identity_kind_check"
    op.drop_constraint(name, "publication_identity", type_="check")
    op.create_check_constraint(name, "publication_identity", f"kind in ({KINDS}{extra})")


def upgrade() -> None:
    kinds(",'specification'")
    op.create_table(
        "examinations_proposal",
        sa.Column(
            "release_id", sa.Uuid(), sa.ForeignKey("publication_release.id"), primary_key=True
        ),
        sa.Column("document", JSONB(), nullable=False),
    )
    op.execute(
        "CREATE TRIGGER frozen BEFORE UPDATE OR DELETE ON examinations_proposal "
        "FOR EACH ROW EXECUTE FUNCTION publication_frozen()"
    )


def downgrade() -> None:
    # Restrict first. PostgreSQL refuses to discard any existing proposal history.
    kinds("")
    op.drop_table("examinations_proposal")

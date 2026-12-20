"""Separate independent approval from publication and retain decision context."""

import sqlalchemy as sa
from alembic import op

revision = "ae9d20fe2310"
down_revision = "f281ba374a29"
branch_labels = None
depends_on = None


def states(extra: str) -> None:
    name = "publication_release_state_check"
    op.drop_constraint(name, "publication_release", type_="check")
    op.create_check_constraint(
        name,
        "publication_release",
        f"state in ('draft','in_review','published','withdrawn','rejected','superseded'{extra})",
    )


def upgrade() -> None:
    states(",'approved'")
    op.create_check_constraint(
        "approved_reviewer", "publication_release", "state != 'approved' or reviewer is not null"
    )
    for name, kind in (
        ("previous_state", sa.String()),
        ("comment", sa.String()),
        ("reviewer", sa.Uuid()),
        ("bilingual", sa.Boolean()),
    ):
        op.add_column("publication_audit", sa.Column(name, kind, nullable=True))


def downgrade() -> None:
    raise RuntimeError("Review evidence is append-only. Restore a verified backup.")

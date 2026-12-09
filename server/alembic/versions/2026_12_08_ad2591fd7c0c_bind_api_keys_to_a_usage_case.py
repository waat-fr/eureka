"""bind api keys to a usage case

An automation's key may be bound to the one use case it reports runs of, and
to one of its targets.

Revision ID: ad2591fd7c0c
Revises: 6d65522b5966
Create Date: 2026-12-08 09:27:39.563611

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "ad2591fd7c0c"
down_revision: str | None = "6d65522b5966"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("api_keys", sa.Column("usage_case_id", sa.Integer(), nullable=True))
    op.add_column(
        "api_keys", sa.Column("target_name", sa.String(length=255), nullable=True)
    )
    op.create_index(
        op.f("ix_api_keys_usage_case_id"), "api_keys", ["usage_case_id"], unique=False
    )
    op.create_foreign_key(
        "api_keys_usage_case_id_fkey",
        "api_keys",
        "usage_cases",
        ["usage_case_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint("api_keys_usage_case_id_fkey", "api_keys", type_="foreignkey")
    op.drop_index(op.f("ix_api_keys_usage_case_id"), table_name="api_keys")
    op.drop_column("api_keys", "target_name")
    op.drop_column("api_keys", "usage_case_id")

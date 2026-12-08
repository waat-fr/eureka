"""create the usages tables

The use cases, their targets, history, execution log and time spent; the
monthly answers to « temps passé sur l'automatisation »; and the column that
gives a case its own journal in the audit log.

Revision ID: 6d65522b5966
Revises: dd4211f0cdd3
Create Date: 2026-12-02 09:59:35.146387

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "6d65522b5966"
down_revision: str | None = "dd4211f0cdd3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "automation_shares",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("month", sa.Date(), nullable=False),
        sa.Column("share", sa.Integer(), nullable=False),
        sa.Column("answered_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "month", name="uq_automation_share_month"),
    )
    op.create_index(
        op.f("ix_automation_shares_month"), "automation_shares", ["month"], unique=False
    )
    op.create_index(
        op.f("ix_automation_shares_user_id"),
        "automation_shares",
        ["user_id"],
        unique=False,
    )
    op.create_table(
        "usage_cases",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=16), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column(
            "kind",
            sa.Enum(
                "NEED", "IN_PLACE", name="usage_kind", native_enum=False, length=16
            ),
            nullable=False,
        ),
        sa.Column(
            "pole",
            sa.Enum(
                "OPERATIONS",
                "SUPPORT",
                "CUSTOMER_SERVICE",
                "TERTIARY",
                "CO_OWNERSHIP",
                "LANDLORDS",
                name="usage_pole",
                native_enum=False,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum(
                "NEED",
                "REPORTED",
                "TESTING",
                "KEPT",
                "RECOMMENDED",
                "PROJECT",
                "ABANDONED",
                "MERGED",
                "WITHDRAWN",
                name="usage_status",
                native_enum=False,
                length=16,
            ),
            nullable=False,
        ),
        sa.Column(
            "level",
            sa.Enum(
                "N0", "N1", "N2", "N3", name="usage_level", native_enum=False, length=4
            ),
            nullable=True,
        ),
        sa.Column("champion_id", sa.Integer(), nullable=True),
        sa.Column("owner", sa.String(length=255), nullable=False),
        sa.Column("created_by_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("entry", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "qualification", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column(
            "checkpoint", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column("test", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("next_review", sa.Date(), nullable=True),
        sa.Column("possible_duplicate_of_id", sa.Integer(), nullable=True),
        sa.Column("merged_into_id", sa.Integer(), nullable=True),
        sa.Column("interested", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["champion_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["merged_into_id"], ["usage_cases.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["possible_duplicate_of_id"], ["usage_cases.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_usage_cases_champion_id"), "usage_cases", ["champion_id"], unique=False
    )
    op.create_index(op.f("ix_usage_cases_code"), "usage_cases", ["code"], unique=True)
    op.create_index(
        op.f("ix_usage_cases_created_by_id"),
        "usage_cases",
        ["created_by_id"],
        unique=False,
    )
    op.create_index(op.f("ix_usage_cases_pole"), "usage_cases", ["pole"], unique=False)
    op.create_index(
        op.f("ix_usage_cases_status"), "usage_cases", ["status"], unique=False
    )
    op.create_table(
        "usage_executions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("case_id", sa.Integer(), nullable=False),
        sa.Column("target_name", sa.String(length=255), nullable=True),
        sa.Column("occurred_on", sa.Date(), nullable=False),
        sa.Column("count", sa.Integer(), nullable=False),
        sa.Column(
            "source",
            sa.Enum(
                "API_KEY",
                "HUMAN",
                name="usage_execution_source",
                native_enum=False,
                length=16,
            ),
            nullable=False,
        ),
        sa.Column("api_key_id", sa.Integer(), nullable=True),
        sa.Column("recorded_by_id", sa.Integer(), nullable=True),
        sa.Column(
            "recorded_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["api_key_id"], ["api_keys.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["case_id"], ["usage_cases.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recorded_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_usage_executions_case_id"),
        "usage_executions",
        ["case_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_usage_executions_occurred_on"),
        "usage_executions",
        ["occurred_on"],
        unique=False,
    )
    op.create_table(
        "usage_status_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("case_id", sa.Integer(), nullable=False),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "NEED",
                "REPORTED",
                "TESTING",
                "KEPT",
                "RECOMMENDED",
                "PROJECT",
                "ABANDONED",
                "MERGED",
                "WITHDRAWN",
                name="usage_status",
                native_enum=False,
                length=16,
            ),
            nullable=False,
        ),
        sa.Column("by_id", sa.Integer(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["case_id"], ["usage_cases.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_usage_status_history_case_id"),
        "usage_status_history",
        ["case_id"],
        unique=False,
    )
    op.create_table(
        "usage_targets",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("case_id", sa.Integer(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("people", sa.Integer(), nullable=False),
        sa.Column("frequency", sa.Float(), nullable=False),
        sa.Column(
            "period",
            sa.Enum(
                "DAY", "WEEK", "MONTH", name="usage_period", native_enum=False, length=8
            ),
            nullable=False,
        ),
        sa.Column("per_person", sa.Boolean(), nullable=False),
        sa.Column("minutes_before", sa.Float(), nullable=False),
        sa.Column("minutes_after", sa.Float(), nullable=False),
        sa.Column("completion_rate", sa.Float(), nullable=False),
        sa.Column(
            "confidence",
            sa.Enum(
                "MEASURED",
                "ESTIMATED",
                "DECLARED",
                name="usage_confidence",
                native_enum=False,
                length=16,
            ),
            nullable=False,
        ),
        sa.Column("expected_frequency", sa.Float(), nullable=False),
        sa.Column("expected_minutes_saved", sa.Float(), nullable=False),
        sa.ForeignKeyConstraint(["case_id"], ["usage_cases.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_usage_targets_case_id"), "usage_targets", ["case_id"], unique=False
    )
    op.create_table(
        "usage_time_entries",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("case_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("month", sa.Date(), nullable=False),
        sa.Column("hours", sa.Numeric(precision=6, scale=2), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column(
            "declared_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["case_id"], ["usage_cases.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("case_id", "user_id", "month", name="uq_usage_time_entry"),
    )
    op.create_index(
        op.f("ix_usage_time_entries_case_id"),
        "usage_time_entries",
        ["case_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_usage_time_entries_user_id"),
        "usage_time_entries",
        ["user_id"],
        unique=False,
    )
    op.add_column("audit_log", sa.Column("usage_case_id", sa.Integer(), nullable=True))
    op.create_index(
        op.f("ix_audit_log_usage_case_id"), "audit_log", ["usage_case_id"], unique=False
    )
    op.create_foreign_key(
        "audit_log_usage_case_id_fkey",
        "audit_log",
        "usage_cases",
        ["usage_case_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("audit_log_usage_case_id_fkey", "audit_log", type_="foreignkey")
    op.drop_index(op.f("ix_audit_log_usage_case_id"), table_name="audit_log")
    op.drop_column("audit_log", "usage_case_id")
    op.drop_index(
        op.f("ix_usage_time_entries_user_id"), table_name="usage_time_entries"
    )
    op.drop_index(
        op.f("ix_usage_time_entries_case_id"), table_name="usage_time_entries"
    )
    op.drop_table("usage_time_entries")
    op.drop_index(op.f("ix_usage_targets_case_id"), table_name="usage_targets")
    op.drop_table("usage_targets")
    op.drop_index(
        op.f("ix_usage_status_history_case_id"), table_name="usage_status_history"
    )
    op.drop_table("usage_status_history")
    op.drop_index(
        op.f("ix_usage_executions_occurred_on"), table_name="usage_executions"
    )
    op.drop_index(op.f("ix_usage_executions_case_id"), table_name="usage_executions")
    op.drop_table("usage_executions")
    op.drop_index(op.f("ix_usage_cases_status"), table_name="usage_cases")
    op.drop_index(op.f("ix_usage_cases_pole"), table_name="usage_cases")
    op.drop_index(op.f("ix_usage_cases_created_by_id"), table_name="usage_cases")
    op.drop_index(op.f("ix_usage_cases_code"), table_name="usage_cases")
    op.drop_index(op.f("ix_usage_cases_champion_id"), table_name="usage_cases")
    op.drop_table("usage_cases")
    op.drop_index(op.f("ix_automation_shares_user_id"), table_name="automation_shares")
    op.drop_index(op.f("ix_automation_shares_month"), table_name="automation_shares")
    op.drop_table("automation_shares")

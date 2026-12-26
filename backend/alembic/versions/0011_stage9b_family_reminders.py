"""Stage 9B son-managed family reminders and occurrences.

Revision ID: 0011_stage9b_family_reminders
Revises: 0010_stage9a_medicine_reminders
Create Date: 2026-12-26
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0011_stage9b_family_reminders"
down_revision: str | None = "0010_stage9a_medicine_reminders"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "family_reminders" not in tables:
        op.create_table(
            "family_reminders",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("relationship_id", sa.String(length=36), nullable=False),
            sa.Column("created_by_son_id", sa.String(length=36), nullable=False),
            sa.Column("recipient_mother_id", sa.String(length=36), nullable=False),
            sa.Column("title", sa.String(length=160), nullable=False),
            sa.Column(
                "category",
                sa.String(length=24),
                nullable=False,
                server_default="custom",
            ),
            sa.Column("spoken_message", sa.String(length=300), nullable=False),
            sa.Column(
                "schedule_type",
                sa.String(length=24),
                nullable=False,
                server_default="daily",
            ),
            sa.Column("scheduled_local_time", sa.String(length=8), nullable=False),
            sa.Column(
                "timezone",
                sa.String(length=64),
                nullable=False,
                server_default="UTC",
            ),
            sa.Column("recurrence_days", sa.String(length=64), nullable=True),
            sa.Column("start_date", sa.String(length=16), nullable=False),
            sa.Column("end_date", sa.String(length=16), nullable=True),
            sa.Column(
                "status",
                sa.String(length=24),
                nullable=False,
                server_default="active",
            ),
            sa.Column(
                "version",
                sa.Integer(),
                nullable=False,
                server_default="1",
            ),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(
                ["relationship_id"], ["family_relationships.id"], ondelete="CASCADE"
            ),
            sa.ForeignKeyConstraint(
                ["created_by_son_id"], ["users.id"], ondelete="CASCADE"
            ),
            sa.ForeignKeyConstraint(
                ["recipient_mother_id"], ["users.id"], ondelete="CASCADE"
            ),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(
            "ix_fam_rem_rel_status", "family_reminders", ["relationship_id", "status"]
        )
        op.create_index(
            "ix_fam_rem_mother_status",
            "family_reminders",
            ["recipient_mother_id", "status"],
        )
        op.create_index("ix_fam_rem_son", "family_reminders", ["created_by_son_id"])

    if "family_reminder_occurrences" not in tables:
        op.create_table(
            "family_reminder_occurrences",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("reminder_id", sa.String(length=36), nullable=False),
            sa.Column("recipient_mother_id", sa.String(length=36), nullable=False),
            sa.Column(
                "reminder_version",
                sa.Integer(),
                nullable=False,
                server_default="1",
            ),
            sa.Column("scheduled_at_utc", sa.DateTime(timezone=True), nullable=False),
            sa.Column("local_timezone", sa.String(length=64), nullable=False),
            sa.Column("spoken_message_snapshot", sa.String(length=300), nullable=False),
            sa.Column(
                "status",
                sa.String(length=32),
                nullable=False,
                server_default="scheduled",
            ),
            sa.Column("synced_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column(
                "notification_displayed_at", sa.DateTime(timezone=True), nullable=True
            ),
            sa.Column("speech_started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("speech_completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("idempotency_key", sa.String(length=128), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(
                ["reminder_id"], ["family_reminders.id"], ondelete="CASCADE"
            ),
            sa.ForeignKeyConstraint(
                ["recipient_mother_id"], ["users.id"], ondelete="CASCADE"
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "reminder_id",
                "scheduled_at_utc",
                name="uq_fam_occ_reminder_sched_utc",
            ),
        )
        op.create_index(
            "ix_fam_occ_mother_status_sched",
            "family_reminder_occurrences",
            ["recipient_mother_id", "status", "scheduled_at_utc"],
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "family_reminder_occurrences" in tables:
        op.drop_index(
            "ix_fam_occ_mother_status_sched", table_name="family_reminder_occurrences"
        )
        op.drop_table("family_reminder_occurrences")

    if "family_reminders" in tables:
        op.drop_index("ix_fam_rem_son", table_name="family_reminders")
        op.drop_index("ix_fam_rem_mother_status", table_name="family_reminders")
        op.drop_index("ix_fam_rem_rel_status", table_name="family_reminders")
        op.drop_table("family_reminders")

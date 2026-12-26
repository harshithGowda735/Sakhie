"""Stage 9A medicine reminders, occurrences, and consent flag.

Revision ID: 0010_stage9a_medicine_reminders
Revises: 0009_stage8b_travel_actions
Create Date: 2026-12-26
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0010_stage9a_medicine_reminders"
down_revision: str | None = "0009_stage8b_travel_actions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "family_consents" in tables:
        cols = {c["name"] for c in inspector.get_columns("family_consents")}
        if "share_medicine_reminders" not in cols:
            op.add_column(
                "family_consents",
                sa.Column(
                    "share_medicine_reminders",
                    sa.Boolean(),
                    nullable=False,
                    server_default=sa.false(),
                ),
            )

    if "medicine_reminders" not in tables:
        op.create_table(
            "medicine_reminders",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("user_id", sa.String(length=36), nullable=False),
            sa.Column("family_relationship_id", sa.String(length=36), nullable=True),
            sa.Column("title", sa.String(length=160), nullable=False),
            sa.Column("medicine_name", sa.String(length=160), nullable=True),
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
            sa.Column("user_provided_instructions", sa.Text(), nullable=True),
            sa.Column(
                "status",
                sa.String(length=32),
                nullable=False,
                server_default="pending_confirmation",
            ),
            sa.Column("created_by", sa.String(length=36), nullable=False),
            sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(
                ["family_relationship_id"],
                ["family_relationships.id"],
                ondelete="SET NULL",
            ),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(
            "ix_med_rem_user_status", "medicine_reminders", ["user_id", "status"]
        )
        op.create_index(
            "ix_med_rem_rel", "medicine_reminders", ["family_relationship_id"]
        )

    if "medicine_reminder_occurrences" not in tables:
        op.create_table(
            "medicine_reminder_occurrences",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("reminder_id", sa.String(length=36), nullable=False),
            sa.Column("user_id", sa.String(length=36), nullable=False),
            sa.Column("scheduled_at_utc", sa.DateTime(timezone=True), nullable=False),
            sa.Column("local_timezone", sa.String(length=64), nullable=False),
            sa.Column(
                "status",
                sa.String(length=32),
                nullable=False,
                server_default="scheduled",
            ),
            sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("response_type", sa.String(length=24), nullable=True),
            sa.Column("snoozed_until", sa.DateTime(timezone=True), nullable=True),
            sa.Column("notification_id", sa.String(length=64), nullable=True),
            sa.Column("idempotency_key", sa.String(length=128), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(
                ["reminder_id"], ["medicine_reminders.id"], ondelete="CASCADE"
            ),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "reminder_id",
                "scheduled_at_utc",
                name="uq_med_occ_reminder_scheduled_utc",
            ),
        )
        op.create_index(
            "ix_med_occ_user_status_sched",
            "medicine_reminder_occurrences",
            ["user_id", "status", "scheduled_at_utc"],
        )
        op.create_index(
            "ix_med_occ_reminder_sched",
            "medicine_reminder_occurrences",
            ["reminder_id", "scheduled_at_utc"],
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "medicine_reminder_occurrences" in tables:
        op.drop_index(
            "ix_med_occ_reminder_sched", table_name="medicine_reminder_occurrences"
        )
        op.drop_index(
            "ix_med_occ_user_status_sched", table_name="medicine_reminder_occurrences"
        )
        op.drop_table("medicine_reminder_occurrences")

    if "medicine_reminders" in tables:
        op.drop_index("ix_med_rem_rel", table_name="medicine_reminders")
        op.drop_index("ix_med_rem_user_status", table_name="medicine_reminders")
        op.drop_table("medicine_reminders")

    if "family_consents" in tables:
        cols = {c["name"] for c in inspector.get_columns("family_consents")}
        if "share_medicine_reminders" in cols:
            with op.batch_alter_table("family_consents") as batch:
                batch.drop_column("share_medicine_reminders")

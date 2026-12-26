"""Stage 8B travel actions table.

Revision ID: 0009_stage8b_travel_actions
Revises: 0008_stage8a_music_actions
Create Date: 2026-12-26
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0009_stage8b_travel_actions"
down_revision: str | None = "0008_stage8a_music_actions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "travel_actions" not in set(inspector.get_table_names()):
        op.create_table(
            "travel_actions",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("user_id", sa.String(length=36), nullable=False),
            sa.Column("session_id", sa.String(length=36), nullable=True),
            sa.Column("family_relationship_id", sa.String(length=36), nullable=True),
            sa.Column("activity_event_id", sa.String(length=36), nullable=True),
            sa.Column("action_type", sa.String(length=40), nullable=False),
            sa.Column(
                "status",
                sa.String(length=32),
                nullable=False,
                server_default="requested",
            ),
            sa.Column("source_utterance", sa.Text(), nullable=False),
            sa.Column("pickup_location", sa.String(length=255), nullable=True),
            sa.Column("destination", sa.String(length=255), nullable=True),
            sa.Column("provider", sa.String(length=80), nullable=True),
            sa.Column("vehicle_category", sa.String(length=32), nullable=True),
            sa.Column("fare_source", sa.String(length=32), nullable=True),
            sa.Column("estimated_fare", sa.Float(), nullable=True),
            sa.Column("quoted_fare", sa.Float(), nullable=True),
            sa.Column(
                "currency",
                sa.String(length=8),
                nullable=False,
                server_default="INR",
            ),
            sa.Column("estimated_duration_minutes", sa.Integer(), nullable=True),
            sa.Column("distance_km", sa.Float(), nullable=True),
            sa.Column("quote_expires_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("provider_booking_id", sa.String(length=128), nullable=True),
            sa.Column("idempotency_key", sa.String(length=128), nullable=True),
            sa.Column(
                "confirmation_timestamp", sa.DateTime(timezone=True), nullable=True
            ),
            sa.Column("booking_timestamp", sa.DateTime(timezone=True), nullable=True),
            sa.Column("provider_response_metadata", sa.Text(), nullable=True),
            sa.Column("error_code", sa.String(length=64), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(
                ["session_id"], ["conversation_sessions.id"], ondelete="SET NULL"
            ),
            sa.ForeignKeyConstraint(
                ["family_relationship_id"],
                ["family_relationships.id"],
                ondelete="SET NULL",
            ),
            sa.ForeignKeyConstraint(
                ["activity_event_id"],
                ["family_activity_events.id"],
                ondelete="SET NULL",
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "user_id",
                "idempotency_key",
                name="uq_travel_actions_user_idem",
            ),
        )
        op.create_index(
            "ix_travel_actions_user_status_created",
            "travel_actions",
            ["user_id", "status", "created_at"],
        )
        op.create_index(
            "ix_travel_actions_rel_created",
            "travel_actions",
            ["family_relationship_id", "created_at"],
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "travel_actions" in set(inspector.get_table_names()):
        op.drop_index("ix_travel_actions_rel_created", table_name="travel_actions")
        op.drop_index(
            "ix_travel_actions_user_status_created", table_name="travel_actions"
        )
        op.drop_table("travel_actions")

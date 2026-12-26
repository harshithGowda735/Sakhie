"""Stage 6 family activity timeline and payment request tracking tables.

Revision ID: 0006_stage6_activity_payments
Revises: 0005_stage4b_voice_messages
Create Date: 2026-12-26
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0006_stage6_activity_payments"
down_revision: str | None = "0005_stage4b_voice_messages"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = set(inspector.get_table_names())

    if "family_activity_events" not in existing_tables:
        op.create_table(
            "family_activity_events",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("relationship_id", sa.String(length=36), nullable=False),
            sa.Column("elderly_user_id", sa.String(length=36), nullable=False),
            sa.Column("session_id", sa.String(length=36), nullable=True),
            sa.Column("event_id", sa.String(length=36), nullable=True),
            sa.Column("action_type", sa.String(length=64), nullable=False),
            sa.Column("source", sa.String(length=24), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False),
            sa.Column("summary_text", sa.Text(), nullable=False),
            sa.Column("user_utterance", sa.Text(), nullable=True),
            sa.Column("understood_intent", sa.String(length=120), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(
                ["relationship_id"], ["family_relationships.id"], ondelete="CASCADE"
            ),
            sa.ForeignKeyConstraint(
                ["elderly_user_id"], ["users.id"], ondelete="CASCADE"
            ),
            sa.ForeignKeyConstraint(
                ["session_id"], ["conversation_sessions.id"], ondelete="SET NULL"
            ),
            sa.ForeignKeyConstraint(
                ["event_id"], ["conversation_events.id"], ondelete="SET NULL"
            ),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(
            "ix_family_activity_rel_created",
            "family_activity_events",
            ["relationship_id", "created_at"],
        )
        op.create_index(
            "ix_family_activity_elderly_created",
            "family_activity_events",
            ["elderly_user_id", "created_at"],
        )
        op.create_index(
            "ix_family_activity_session",
            "family_activity_events",
            ["session_id"],
        )

    if "payment_requests" not in existing_tables:
        op.create_table(
            "payment_requests",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("relationship_id", sa.String(length=36), nullable=False),
            sa.Column("elderly_user_id", sa.String(length=36), nullable=False),
            sa.Column("session_id", sa.String(length=36), nullable=True),
            sa.Column("activity_event_id", sa.String(length=36), nullable=True),
            sa.Column("source_utterance", sa.Text(), nullable=False),
            sa.Column("payee_or_description", sa.String(length=255), nullable=False),
            sa.Column("amount_text", sa.String(length=64), nullable=True),
            sa.Column(
                "status",
                sa.String(length=32),
                nullable=False,
                server_default="pending_review",
            ),
            sa.Column("reviewed_by_user_id", sa.String(length=36), nullable=True),
            sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("decision_note", sa.Text(), nullable=True),
            sa.Column("execution_note", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(
                ["relationship_id"], ["family_relationships.id"], ondelete="CASCADE"
            ),
            sa.ForeignKeyConstraint(
                ["elderly_user_id"], ["users.id"], ondelete="CASCADE"
            ),
            sa.ForeignKeyConstraint(
                ["session_id"], ["conversation_sessions.id"], ondelete="SET NULL"
            ),
            sa.ForeignKeyConstraint(
                ["activity_event_id"],
                ["family_activity_events.id"],
                ondelete="SET NULL",
            ),
            sa.ForeignKeyConstraint(
                ["reviewed_by_user_id"], ["users.id"], ondelete="SET NULL"
            ),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(
            "ix_payment_req_rel_status_created",
            "payment_requests",
            ["relationship_id", "status", "created_at"],
        )
        op.create_index(
            "ix_payment_req_elderly_created",
            "payment_requests",
            ["elderly_user_id", "created_at"],
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = set(inspector.get_table_names())

    if "payment_requests" in existing_tables:
        op.drop_index("ix_payment_req_elderly_created", table_name="payment_requests")
        op.drop_index(
            "ix_payment_req_rel_status_created", table_name="payment_requests"
        )
        op.drop_table("payment_requests")

    if "family_activity_events" in existing_tables:
        op.drop_index(
            "ix_family_activity_session", table_name="family_activity_events"
        )
        op.drop_index(
            "ix_family_activity_elderly_created",
            table_name="family_activity_events",
        )
        op.drop_index(
            "ix_family_activity_rel_created", table_name="family_activity_events"
        )
        op.drop_table("family_activity_events")

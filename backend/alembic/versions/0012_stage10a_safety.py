"""Stage 10A trusted contacts, help requests, and emergency events.

Revision ID: 0012_stage10a_safety
Revises: 0011_stage9b_family_reminders
Create Date: 2026-12-26
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0012_stage10a_safety"
down_revision: str | None = "0011_stage9b_family_reminders"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "trusted_contacts" not in tables:
        op.create_table(
            "trusted_contacts",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("relationship_id", sa.String(length=36), nullable=False),
            sa.Column("elderly_user_id", sa.String(length=36), nullable=False),
            sa.Column("created_by_user_id", sa.String(length=36), nullable=False),
            sa.Column("contact_name", sa.String(length=120), nullable=False),
            sa.Column("relationship_label", sa.String(length=64), nullable=False),
            sa.Column("phone_number", sa.String(length=32), nullable=False),
            sa.Column("priority", sa.Integer(), nullable=False, server_default="1"),
            sa.Column(
                "contact_type",
                sa.String(length=32),
                nullable=False,
                server_default="family",
            ),
            sa.Column(
                "is_active",
                sa.Boolean(),
                nullable=False,
                server_default=sa.true(),
            ),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(
                ["relationship_id"], ["family_relationships.id"], ondelete="CASCADE"
            ),
            sa.ForeignKeyConstraint(
                ["elderly_user_id"], ["users.id"], ondelete="CASCADE"
            ),
            sa.ForeignKeyConstraint(
                ["created_by_user_id"], ["users.id"], ondelete="CASCADE"
            ),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(
            "ix_trusted_contacts_rel_priority",
            "trusted_contacts",
            ["relationship_id", "priority"],
        )
        op.create_index(
            "ix_trusted_contacts_mother", "trusted_contacts", ["elderly_user_id"]
        )

    if "help_requests" not in tables:
        op.create_table(
            "help_requests",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("elderly_user_id", sa.String(length=36), nullable=False),
            sa.Column("relationship_id", sa.String(length=36), nullable=True),
            sa.Column("selected_contact_id", sa.String(length=36), nullable=True),
            sa.Column("session_id", sa.String(length=36), nullable=True),
            sa.Column("intent", sa.String(length=40), nullable=False),
            sa.Column(
                "is_urgent",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            ),
            sa.Column(
                "status",
                sa.String(length=32),
                nullable=False,
                server_default="help_requested",
            ),
            sa.Column("source_utterance", sa.Text(), nullable=False),
            sa.Column("idempotency_key", sa.String(length=128), nullable=True),
            sa.Column(
                "alert_delivery_status",
                sa.String(length=32),
                nullable=False,
                server_default="pending_no_push_provider",
            ),
            sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(
                ["elderly_user_id"], ["users.id"], ondelete="CASCADE"
            ),
            sa.ForeignKeyConstraint(
                ["relationship_id"], ["family_relationships.id"], ondelete="SET NULL"
            ),
            sa.ForeignKeyConstraint(
                ["selected_contact_id"], ["trusted_contacts.id"], ondelete="SET NULL"
            ),
            sa.ForeignKeyConstraint(
                ["session_id"], ["conversation_sessions.id"], ondelete="SET NULL"
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "elderly_user_id",
                "idempotency_key",
                name="uq_help_req_mother_idem",
            ),
        )
        op.create_index(
            "ix_help_req_mother_status",
            "help_requests",
            ["elderly_user_id", "status", "created_at"],
        )
        op.create_index(
            "ix_help_req_rel", "help_requests", ["relationship_id", "created_at"]
        )

    if "emergency_events" not in tables:
        op.create_table(
            "emergency_events",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("help_request_id", sa.String(length=36), nullable=False),
            sa.Column("event_type", sa.String(length=48), nullable=False),
            sa.Column("details", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(
                ["help_request_id"], ["help_requests.id"], ondelete="CASCADE"
            ),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(
            "ix_emergency_events_req_created",
            "emergency_events",
            ["help_request_id", "created_at"],
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "emergency_events" in tables:
        op.drop_index("ix_emergency_events_req_created", table_name="emergency_events")
        op.drop_table("emergency_events")
    if "help_requests" in tables:
        op.drop_index("ix_help_req_rel", table_name="help_requests")
        op.drop_index("ix_help_req_mother_status", table_name="help_requests")
        op.drop_table("help_requests")
    if "trusted_contacts" in tables:
        op.drop_index("ix_trusted_contacts_mother", table_name="trusted_contacts")
        op.drop_index(
            "ix_trusted_contacts_rel_priority", table_name="trusted_contacts"
        )
        op.drop_table("trusted_contacts")

"""Stage 3 conversation orchestration and personal memory.

Revision ID: 0002_stage3_orchestration_memory
Revises: 0001_stage1_foundation
Create Date: 2026-12-25
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0002_stage3_orchestration_memory"
down_revision: str | None = "0001_stage1_foundation"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    session_cols = {c["name"] for c in inspector.get_columns("conversation_sessions")}
    session_indexes = {
        idx["name"] for idx in inspector.get_indexes("conversation_sessions")
    }
    with op.batch_alter_table("conversation_sessions") as batch_op:
        if "status" not in session_cols:
            batch_op.add_column(
                sa.Column(
                    "status",
                    sa.String(length=24),
                    nullable=False,
                    server_default="active",
                )
            )
        if "last_activity_at" not in session_cols:
            batch_op.add_column(
                sa.Column(
                    "last_activity_at",
                    sa.DateTime(timezone=True),
                    nullable=False,
                    server_default=sa.func.now(),
                )
            )
        if "ix_conv_sessions_user_status_activity" not in session_indexes:
            batch_op.create_index(
                "ix_conv_sessions_user_status_activity",
                ["user_id", "status", "last_activity_at"],
            )

    event_cols = {c["name"] for c in inspector.get_columns("conversation_events")}
    event_indexes = {
        idx["name"] for idx in inspector.get_indexes("conversation_events")
    }
    event_uqs = {
        uq["name"] for uq in inspector.get_unique_constraints("conversation_events")
    }
    with op.batch_alter_table("conversation_events") as batch_op:
        if "role" not in event_cols:
            batch_op.add_column(sa.Column("role", sa.String(length=16), nullable=True))
        if "idempotency_key" not in event_cols:
            batch_op.add_column(
                sa.Column("idempotency_key", sa.String(length=128), nullable=True)
            )
        if "sequence_number" not in event_cols:
            batch_op.add_column(
                sa.Column("sequence_number", sa.Integer(), nullable=True)
            )
        if "ix_conv_events_session_created" not in event_indexes:
            batch_op.create_index(
                "ix_conv_events_session_created", ["session_id", "created_at"]
            )
        if "uq_conv_events_session_idempotency_key" not in event_uqs:
            batch_op.create_unique_constraint(
                "uq_conv_events_session_idempotency_key",
                ["session_id", "idempotency_key"],
            )

    if "personal_memories" not in tables:
        op.create_table(
            "personal_memories",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("user_id", sa.String(length=36), nullable=False),
            sa.Column("category", sa.String(length=32), nullable=False),
            sa.Column("key", sa.String(length=120), nullable=False),
            sa.Column("value", sa.Text(), nullable=False),
            sa.Column("source_session_id", sa.String(length=36), nullable=True),
            sa.Column("source_event_id", sa.String(length=36), nullable=True),
            sa.Column("evidence_text", sa.Text(), nullable=True),
            sa.Column("confidence", sa.Float(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_accessed_at", sa.DateTime(timezone=True), nullable=True),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(
                ["source_session_id"], ["conversation_sessions.id"], ondelete="SET NULL"
            ),
            sa.ForeignKeyConstraint(
                ["source_event_id"], ["conversation_events.id"], ondelete="SET NULL"
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "user_id", "category", "key", name="uq_personal_memories_user_cat_key"
            ),
        )
        op.create_index(
            "ix_personal_memories_user_cat_active",
            "personal_memories",
            ["user_id", "category", "is_active"],
        )

    if "memory_preferences" not in tables:
        op.create_table(
            "memory_preferences",
            sa.Column("user_id", sa.String(length=36), nullable=False),
            sa.Column("memory_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("user_id"),
        )


def downgrade() -> None:
    op.drop_table("memory_preferences")
    op.drop_index(
        "ix_personal_memories_user_cat_active", table_name="personal_memories"
    )
    op.drop_table("personal_memories")

    with op.batch_alter_table("conversation_events") as batch_op:
        batch_op.drop_constraint(
            "uq_conv_events_session_idempotency_key", type_="unique"
        )
        batch_op.drop_index("ix_conv_events_session_created")
        batch_op.drop_column("sequence_number")
        batch_op.drop_column("idempotency_key")
        batch_op.drop_column("role")

    with op.batch_alter_table("conversation_sessions") as batch_op:
        batch_op.drop_index("ix_conv_sessions_user_status_activity")
        batch_op.drop_column("last_activity_at")
        batch_op.drop_column("status")

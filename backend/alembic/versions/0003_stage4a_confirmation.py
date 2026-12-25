"""Stage 4A relationship-aware memory confirmation table.

Revision ID: 0003_stage4a_relationship_confirmation
Revises: 0002_stage3_orchestration_memory
Create Date: 2026-12-25
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0003_stage4a_confirmation"
down_revision: str | None = "0002_stage3_orchestration_memory"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "pending_memories" not in tables:
        op.create_table(
            "pending_memories",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("user_id", sa.String(length=36), nullable=False),
            sa.Column("category", sa.String(length=40), nullable=False),
            sa.Column("key", sa.String(length=120), nullable=False),
            sa.Column("value", sa.Text(), nullable=False),
            sa.Column("evidence_text", sa.Text(), nullable=True),
            sa.Column("prompt_text", sa.Text(), nullable=True),
            sa.Column("confidence", sa.Float(), nullable=False),
            sa.Column(
                "status",
                sa.String(length=24),
                nullable=False,
                server_default="pending",
            ),
            sa.Column("source_session_id", sa.String(length=36), nullable=True),
            sa.Column("source_event_id", sa.String(length=36), nullable=True),
            sa.Column("confirmed_memory_id", sa.String(length=36), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(
                ["source_session_id"], ["conversation_sessions.id"], ondelete="SET NULL"
            ),
            sa.ForeignKeyConstraint(
                ["source_event_id"], ["conversation_events.id"], ondelete="SET NULL"
            ),
            sa.ForeignKeyConstraint(
                ["confirmed_memory_id"], ["personal_memories.id"], ondelete="SET NULL"
            ),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(
            "ix_pending_memories_user_status_expires",
            "pending_memories",
            ["user_id", "status", "expires_at"],
        )
        op.create_index(
            "ix_pending_memories_user_cat_key",
            "pending_memories",
            ["user_id", "category", "key"],
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "pending_memories" in set(inspector.get_table_names()):
        op.drop_index(
            "ix_pending_memories_user_cat_key", table_name="pending_memories"
        )
        op.drop_index(
            "ix_pending_memories_user_status_expires", table_name="pending_memories"
        )
        op.drop_table("pending_memories")

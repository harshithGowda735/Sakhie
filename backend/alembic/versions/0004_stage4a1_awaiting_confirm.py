"""Stage 4A.1 awaiting confirmation pointer on conversation_sessions.

Revision ID: 0004_stage4a1_awaiting_confirm
Revises: 0003_stage4a_confirmation
Create Date: 2026-12-25
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0004_stage4a1_awaiting_confirm"
down_revision: str | None = "0003_stage4a_confirmation"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    cols = {c["name"] for c in inspector.get_columns("conversation_sessions")}
    if "awaiting_pending_memory_id" not in cols:
        with op.batch_alter_table("conversation_sessions") as batch_op:
            batch_op.add_column(
                sa.Column(
                    "awaiting_pending_memory_id",
                    sa.String(length=36),
                    nullable=True,
                )
            )
            batch_op.create_foreign_key(
                "fk_conv_sessions_awaiting_pending_memory",
                "pending_memories",
                ["awaiting_pending_memory_id"],
                ["id"],
                ondelete="SET NULL",
            )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    cols = {c["name"] for c in inspector.get_columns("conversation_sessions")}
    if "awaiting_pending_memory_id" in cols:
        with op.batch_alter_table("conversation_sessions") as batch_op:
            batch_op.drop_constraint(
                "fk_conv_sessions_awaiting_pending_memory",
                type_="foreignkey",
            )
            batch_op.drop_column("awaiting_pending_memory_id")

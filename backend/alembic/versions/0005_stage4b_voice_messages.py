"""Stage 4B genuine son-to-mother family voice messages table.

Revision ID: 0005_stage4b_voice_messages
Revises: 0004_stage4a1_awaiting_confirm
Create Date: 2026-12-26
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0005_stage4b_voice_messages"
down_revision: str | None = "0004_stage4a1_awaiting_confirm"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "family_voice_messages" not in set(inspector.get_table_names()):
        op.create_table(
            "family_voice_messages",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("relationship_id", sa.String(length=36), nullable=False),
            sa.Column("sender_user_id", sa.String(length=36), nullable=False),
            sa.Column("recipient_user_id", sa.String(length=36), nullable=False),
            sa.Column("storage_key", sa.String(length=255), nullable=False),
            sa.Column("content_type", sa.String(length=64), nullable=False),
            sa.Column("file_size_bytes", sa.Integer(), nullable=False),
            sa.Column("duration_seconds", sa.Float(), nullable=True),
            sa.Column(
                "status",
                sa.String(length=24),
                nullable=False,
                server_default="sent",
            ),
            sa.Column("idempotency_key", sa.String(length=128), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("played_at", sa.DateTime(timezone=True), nullable=True),
            sa.ForeignKeyConstraint(
                ["relationship_id"], ["family_relationships.id"], ondelete="CASCADE"
            ),
            sa.ForeignKeyConstraint(["sender_user_id"], ["users.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(
                ["recipient_user_id"], ["users.id"], ondelete="CASCADE"
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "sender_user_id",
                "idempotency_key",
                name="uq_family_voice_msg_sender_idem",
            ),
        )
        op.create_index(
            "ix_family_voice_msg_recipient_status_created",
            "family_voice_messages",
            ["recipient_user_id", "status", "created_at"],
        )
        op.create_index(
            "ix_family_voice_msg_relationship_created",
            "family_voice_messages",
            ["relationship_id", "created_at"],
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "family_voice_messages" in set(inspector.get_table_names()):
        op.drop_index(
            "ix_family_voice_msg_relationship_created",
            table_name="family_voice_messages",
        )
        op.drop_index(
            "ix_family_voice_msg_recipient_status_created",
            table_name="family_voice_messages",
        )
        op.drop_table("family_voice_messages")

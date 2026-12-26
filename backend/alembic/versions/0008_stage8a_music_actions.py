"""Stage 8A music actions table.

Revision ID: 0008_stage8a_music_actions
Revises: 0007_stage7_auth_pairing_consent
Create Date: 2026-12-26
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0008_stage8a_music_actions"
down_revision: str | None = "0007_stage7_auth_pairing_consent"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "music_actions" not in set(inspector.get_table_names()):
        op.create_table(
            "music_actions",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("user_id", sa.String(length=36), nullable=False),
            sa.Column("relationship_id", sa.String(length=36), nullable=True),
            sa.Column("session_id", sa.String(length=36), nullable=True),
            sa.Column("activity_event_id", sa.String(length=36), nullable=True),
            sa.Column("idempotency_key", sa.String(length=128), nullable=True),
            sa.Column("intent", sa.String(length=40), nullable=False),
            sa.Column(
                "parameters_json",
                sa.Text(),
                nullable=False,
                server_default="{}",
            ),
            sa.Column("source_utterance", sa.Text(), nullable=False),
            sa.Column(
                "status",
                sa.String(length=32),
                nullable=False,
                server_default="queued",
            ),
            sa.Column("selected_track_title", sa.String(length=255), nullable=True),
            sa.Column("selected_track_artist", sa.String(length=255), nullable=True),
            sa.Column("error_code", sa.String(length=64), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(
                ["relationship_id"], ["family_relationships.id"], ondelete="SET NULL"
            ),
            sa.ForeignKeyConstraint(
                ["session_id"], ["conversation_sessions.id"], ondelete="SET NULL"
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
                name="uq_music_actions_user_idem",
            ),
        )
        op.create_index(
            "ix_music_actions_user_status_created",
            "music_actions",
            ["user_id", "status", "created_at"],
        )
        op.create_index(
            "ix_music_actions_rel_created",
            "music_actions",
            ["relationship_id", "created_at"],
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "music_actions" in set(inspector.get_table_names()):
        op.drop_index("ix_music_actions_rel_created", table_name="music_actions")
        op.drop_index(
            "ix_music_actions_user_status_created", table_name="music_actions"
        )
        op.drop_table("music_actions")

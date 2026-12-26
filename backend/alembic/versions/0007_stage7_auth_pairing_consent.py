"""Stage 7 authentication, QR family pairing, and explicit consent management.

Revision ID: 0007_stage7_auth_pairing_consent
Revises: 0006_stage6_activity_payments
Create Date: 2026-12-26
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0007_stage7_auth_pairing_consent"
down_revision: str | None = "0006_stage6_activity_payments"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _cols(inspector: sa.Inspector, table: str) -> set[str]:
    return {c["name"] for c in inspector.get_columns(table)}


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    # 1. Extend users with nullable auth columns (preserves existing users).
    if "users" in tables:
        user_cols = _cols(inspector, "users")
        if "email" not in user_cols:
            op.add_column("users", sa.Column("email", sa.String(length=255), nullable=True))
            op.create_index("ix_users_email", "users", ["email"], unique=True)
        if "password_hash" not in user_cols:
            op.add_column(
                "users", sa.Column("password_hash", sa.String(length=255), nullable=True)
            )
        if "email_verified" not in user_cols:
            op.add_column(
                "users",
                sa.Column(
                    "email_verified",
                    sa.Boolean(),
                    nullable=False,
                    server_default=sa.false(),
                ),
            )

    # 2. Extend family_relationships with lifecycle metadata (preserves existing rows).
    if "family_relationships" in tables:
        rel_cols = _cols(inspector, "family_relationships")
        if "status" not in rel_cols:
            op.add_column(
                "family_relationships",
                sa.Column(
                    "status",
                    sa.String(length=24),
                    nullable=False,
                    server_default="accepted",
                ),
            )
        if "accepted_at" not in rel_cols:
            op.add_column(
                "family_relationships",
                sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
            )
        if "revoked_at" not in rel_cols:
            op.add_column(
                "family_relationships",
                sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
            )
        if "revoked_by_user_id" not in rel_cols:
            op.add_column(
                "family_relationships",
                sa.Column("revoked_by_user_id", sa.String(length=36), nullable=True),
            )

    # 3. auth_sessions
    if "auth_sessions" not in tables:
        op.create_table(
            "auth_sessions",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("user_id", sa.String(length=36), nullable=False),
            sa.Column("refresh_token_hash", sa.String(length=64), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("refresh_token_hash"),
        )
        op.create_index(
            "ix_auth_sessions_refresh_token_hash",
            "auth_sessions",
            ["refresh_token_hash"],
            unique=True,
        )
        op.create_index(
            "ix_auth_sessions_user_revoked",
            "auth_sessions",
            ["user_id", "revoked_at"],
        )

    # 4. family_invitations
    if "family_invitations" not in tables:
        op.create_table(
            "family_invitations",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("created_by_user_id", sa.String(length=36), nullable=False),
            sa.Column("token_hash", sa.String(length=64), nullable=False),
            sa.Column(
                "relationship_label",
                sa.String(length=64),
                nullable=False,
                server_default="son",
            ),
            sa.Column(
                "status",
                sa.String(length=24),
                nullable=False,
                server_default="pending",
            ),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("accepted_by_user_id", sa.String(length=36), nullable=True),
            sa.Column("relationship_id", sa.String(length=36), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.ForeignKeyConstraint(
                ["created_by_user_id"], ["users.id"], ondelete="CASCADE"
            ),
            sa.ForeignKeyConstraint(
                ["accepted_by_user_id"], ["users.id"], ondelete="SET NULL"
            ),
            sa.ForeignKeyConstraint(
                ["relationship_id"], ["family_relationships.id"], ondelete="SET NULL"
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("token_hash"),
        )
        op.create_index(
            "ix_family_invitations_token_hash",
            "family_invitations",
            ["token_hash"],
            unique=True,
        )
        op.create_index(
            "ix_family_inv_creator_status",
            "family_invitations",
            ["created_by_user_id", "status"],
        )
        op.create_index(
            "ix_family_inv_expires",
            "family_invitations",
            ["expires_at"],
        )

    # 5. family_consents
    if "family_consents" not in tables:
        op.create_table(
            "family_consents",
            sa.Column("relationship_id", sa.String(length=36), nullable=False),
            sa.Column(
                "share_conversation_transcripts",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            ),
            sa.Column(
                "share_activity_history",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            ),
            sa.Column(
                "share_voice_message_status",
                sa.Boolean(),
                nullable=False,
                server_default=sa.true(),
            ),
            sa.Column(
                "share_payment_requests",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            ),
            sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(
                ["relationship_id"], ["family_relationships.id"], ondelete="CASCADE"
            ),
            sa.PrimaryKeyConstraint("relationship_id"),
        )

    # 6. family_consent_history
    if "family_consent_history" not in tables:
        op.create_table(
            "family_consent_history",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("relationship_id", sa.String(length=36), nullable=False),
            sa.Column("changed_by_user_id", sa.String(length=36), nullable=True),
            sa.Column("permission_name", sa.String(length=64), nullable=False),
            sa.Column("old_value", sa.Boolean(), nullable=False),
            sa.Column("new_value", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(
                ["relationship_id"], ["family_relationships.id"], ondelete="CASCADE"
            ),
            sa.ForeignKeyConstraint(
                ["changed_by_user_id"], ["users.id"], ondelete="SET NULL"
            ),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(
            "ix_family_consent_hist_rel_created",
            "family_consent_history",
            ["relationship_id", "created_at"],
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "family_consent_history" in tables:
        op.drop_index(
            "ix_family_consent_hist_rel_created", table_name="family_consent_history"
        )
        op.drop_table("family_consent_history")
    if "family_consents" in tables:
        op.drop_table("family_consents")
    if "family_invitations" in tables:
        op.drop_index("ix_family_inv_expires", table_name="family_invitations")
        op.drop_index("ix_family_inv_creator_status", table_name="family_invitations")
        op.drop_index(
            "ix_family_invitations_token_hash", table_name="family_invitations"
        )
        op.drop_table("family_invitations")
    if "auth_sessions" in tables:
        op.drop_index("ix_auth_sessions_user_revoked", table_name="auth_sessions")
        op.drop_index(
            "ix_auth_sessions_refresh_token_hash", table_name="auth_sessions"
        )
        op.drop_table("auth_sessions")

    if "family_relationships" in tables:
        rel_cols = _cols(inspector, "family_relationships")
        with op.batch_alter_table("family_relationships") as batch:
            for col in ("revoked_by_user_id", "revoked_at", "accepted_at", "status"):
                if col in rel_cols:
                    batch.drop_column(col)

    if "users" in tables:
        user_cols = _cols(inspector, "users")
        with op.batch_alter_table("users") as batch:
            for col in ("email_verified", "password_hash", "email"):
                if col in user_cols:
                    if col == "email":
                        try:
                            batch.drop_index("ix_users_email")
                        except Exception:
                            pass
                    batch.drop_column(col)

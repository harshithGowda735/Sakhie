"""SQLAlchemy data models for Sakhie (Stages 1-3)."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid4())


class User(Base):
    """Represents an elderly user or a paired family caregiver."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="elderly")
    preferred_language: Mapped[str] = mapped_column(
        String(16), nullable=False, default="hi-IN"
    )
    phone_number: Mapped[str | None] = mapped_column(String(32), nullable=True)
    email: Mapped[str | None] = mapped_column(
        String(255), nullable=True, unique=True, index=True
    )
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    email_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    devices: Mapped[list["Device"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    memories: Mapped[list["PersonalMemory"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    memory_preference: Mapped["MemoryPreference | None"] = relationship(
        back_populates="user", cascade="all, delete-orphan", uselist=False
    )


class FamilyRelationship(Base):
    """Links an elderly user and a caregiver with a relationship label."""

    __tablename__ = "family_relationships"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    elderly_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    caregiver_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    relationship_label: Mapped[str] = mapped_column(String(64), nullable=False)
    is_primary_contact: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="accepted"
    )
    accepted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    revoked_by_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class Device(Base):
    """Represents a paired Android device associated with a user."""

    __tablename__ = "devices"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    device_name: Mapped[str] = mapped_column(String(120), nullable=False)
    platform: Mapped[str] = mapped_column(String(32), nullable=False, default="android")
    pairing_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="pending"
    )
    last_seen_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    user: Mapped["User"] = relationship(back_populates="devices")


class ConversationSession(Base):
    """Tracks a persistent conversation session for an elderly user."""

    __tablename__ = "conversation_sessions"
    __table_args__ = (
        Index("ix_conv_sessions_user_status_activity", "user_id", "status", "last_activity_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    device_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("devices.id", ondelete="SET NULL"), nullable=True
    )
    language_code: Mapped[str] = mapped_column(
        String(16), nullable=False, default="hi-IN"
    )
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="active")
    is_mock: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    last_activity_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    ended_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    awaiting_pending_memory_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("pending_memories.id", ondelete="SET NULL"),
        nullable=True,
    )

    events: Mapped[list["ConversationEvent"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class ConversationEvent(Base):
    """Stores an individual message or event within a conversation session."""

    __tablename__ = "conversation_events"
    __table_args__ = (
        Index("ix_conv_events_session_created", "session_id", "created_at"),
        UniqueConstraint(
            "session_id",
            "idempotency_key",
            name="uq_conv_events_session_idempotency_key",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    session_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("conversation_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    role: Mapped[str | None] = mapped_column(String(16), nullable=True)
    summary_text: Mapped[str] = mapped_column(Text, nullable=False)
    language_code: Mapped[str] = mapped_column(
        String(16), nullable=False, default="hi-IN"
    )
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    sequence_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_mock: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    session: Mapped["ConversationSession"] = relationship(back_populates="events")


class PersonalMemory(Base):
    """Structured long-term personal memory explicitly shared by a user."""

    __tablename__ = "personal_memories"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "category",
            "key",
            name="uq_personal_memories_user_cat_key",
        ),
        Index("ix_personal_memories_user_cat_active", "user_id", "category", "is_active"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    key: Mapped[str] = mapped_column(String(120), nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    source_session_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("conversation_sessions.id", ondelete="SET NULL"),
        nullable=True,
    )
    source_event_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("conversation_events.id", ondelete="SET NULL"),
        nullable=True,
    )
    evidence_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    last_accessed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user: Mapped["User"] = relationship(back_populates="memories")


class MemoryPreference(Base):
    """Per-user consent setting controlling future personal memory collection."""

    __tablename__ = "memory_preferences"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    memory_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    user: Mapped["User"] = relationship(back_populates="memory_preference")


class PendingMemory(Base):
    """Memory candidate awaiting explicit user confirmation before activation."""

    __tablename__ = "pending_memories"
    __table_args__ = (
        Index("ix_pending_memories_user_status_expires", "user_id", "status", "expires_at"),
        Index("ix_pending_memories_user_cat_key", "user_id", "category", "key"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    key: Mapped[str] = mapped_column(String(120), nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    prompt_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.6)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")
    source_session_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("conversation_sessions.id", ondelete="SET NULL"),
        nullable=True,
    )
    source_event_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("conversation_events.id", ondelete="SET NULL"),
        nullable=True,
    )
    confirmed_memory_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("personal_memories.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class FamilyVoiceMessage(Base):
    """Genuine voice recording sent from a son (caregiver) to his mother (elderly user)."""

    __tablename__ = "family_voice_messages"
    __table_args__ = (
        UniqueConstraint(
            "sender_user_id",
            "idempotency_key",
            name="uq_family_voice_msg_sender_idem",
        ),
        Index(
            "ix_family_voice_msg_recipient_status_created",
            "recipient_user_id",
            "status",
            "created_at",
        ),
        Index(
            "ix_family_voice_msg_relationship_created",
            "relationship_id",
            "created_at",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    relationship_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("family_relationships.id", ondelete="CASCADE"),
        nullable=False,
    )
    sender_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    recipient_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    storage_key: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(64), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="sent")
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    delivered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    played_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class FamilyActivityEvent(Base):
    """Traceable activity timeline entry linked to a verified family relationship."""

    __tablename__ = "family_activity_events"
    __table_args__ = (
        Index(
            "ix_family_activity_rel_created",
            "relationship_id",
            "created_at",
        ),
        Index(
            "ix_family_activity_elderly_created",
            "elderly_user_id",
            "created_at",
        ),
        Index(
            "ix_family_activity_session",
            "session_id",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    relationship_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("family_relationships.id", ondelete="CASCADE"),
        nullable=False,
    )
    elderly_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    session_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("conversation_sessions.id", ondelete="SET NULL"),
        nullable=True,
    )
    event_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("conversation_events.id", ondelete="SET NULL"),
        nullable=True,
    )
    action_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source: Mapped[str] = mapped_column(String(24), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    summary_text: Mapped[str] = mapped_column(Text, nullable=False)
    user_utterance: Mapped[str | None] = mapped_column(Text, nullable=True)
    understood_intent: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class PaymentRequest(Base):
    """Payment request recorded for human review ONLY (never auto-executed)."""

    __tablename__ = "payment_requests"
    __table_args__ = (
        Index(
            "ix_payment_req_rel_status_created",
            "relationship_id",
            "status",
            "created_at",
        ),
        Index(
            "ix_payment_req_elderly_created",
            "elderly_user_id",
            "created_at",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    relationship_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("family_relationships.id", ondelete="CASCADE"),
        nullable=False,
    )
    elderly_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    session_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("conversation_sessions.id", ondelete="SET NULL"),
        nullable=True,
    )
    activity_event_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("family_activity_events.id", ondelete="SET NULL"),
        nullable=True,
    )
    source_utterance: Mapped[str] = mapped_column(Text, nullable=False)
    payee_or_description: Mapped[str] = mapped_column(String(255), nullable=False)
    amount_text: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="pending_review"
    )
    reviewed_by_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    decision_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    execution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class AuthSession(Base):
    """Server-side authenticated session storing only hashed refresh tokens."""

    __tablename__ = "auth_sessions"
    __table_args__ = (
        Index("ix_auth_sessions_user_revoked", "user_id", "revoked_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    refresh_token_hash: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class FamilyInvitation(Base):
    """Single-use, expiring QR invitation generated by an authenticated son."""

    __tablename__ = "family_invitations"
    __table_args__ = (
        Index("ix_family_inv_creator_status", "created_by_user_id", "status"),
        Index("ix_family_inv_expires", "expires_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    created_by_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    token_hash: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True
    )
    relationship_label: Mapped[str] = mapped_column(
        String(64), nullable=False, default="son"
    )
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="pending"
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    accepted_by_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    relationship_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("family_relationships.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class FamilyConsent(Base):
    """Granular, mother-controlled consent permissions for a family relationship."""

    __tablename__ = "family_consents"

    relationship_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("family_relationships.id", ondelete="CASCADE"),
        primary_key=True,
    )
    share_conversation_transcripts: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    share_activity_history: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    share_voice_message_status: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    share_payment_requests: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    share_medicine_reminders: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    granted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class FamilyConsentHistory(Base):
    """Immutable audit log recording every consent permission change."""

    __tablename__ = "family_consent_history"
    __table_args__ = (
        Index("ix_family_consent_hist_rel_created", "relationship_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    relationship_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("family_relationships.id", ondelete="CASCADE"),
        nullable=False,
    )
    changed_by_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    permission_name: Mapped[str] = mapped_column(String(64), nullable=False)
    old_value: Mapped[bool] = mapped_column(Boolean, nullable=False)
    new_value: Mapped[bool] = mapped_column(Boolean, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class MusicAction(Base):
    """Structured music playback action proposal and verified Android execution state."""

    __tablename__ = "music_actions"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_music_actions_user_idem",
        ),
        Index("ix_music_actions_user_status_created", "user_id", "status", "created_at"),
        Index("ix_music_actions_rel_created", "relationship_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    relationship_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("family_relationships.id", ondelete="SET NULL"),
        nullable=True,
    )
    session_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("conversation_sessions.id", ondelete="SET NULL"),
        nullable=True,
    )
    activity_event_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("family_activity_events.id", ondelete="SET NULL"),
        nullable=True,
    )
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    intent: Mapped[str] = mapped_column(String(40), nullable=False)
    parameters_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    source_utterance: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="queued")
    selected_track_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    selected_track_artist: Mapped[str | None] = mapped_column(String(255), nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class TravelAction(Base):
    """Structured travel discovery, fare estimate, and safe booking record.

    NEVER stores payment credentials. Only transitions to ``confirmed`` when an
    authorized external provider genuinely confirms the booking.
    """

    __tablename__ = "travel_actions"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_travel_actions_user_idem",
        ),
        Index("ix_travel_actions_user_status_created", "user_id", "status", "created_at"),
        Index("ix_travel_actions_rel_created", "family_relationship_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    session_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("conversation_sessions.id", ondelete="SET NULL"),
        nullable=True,
    )
    family_relationship_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("family_relationships.id", ondelete="SET NULL"),
        nullable=True,
    )
    activity_event_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("family_activity_events.id", ondelete="SET NULL"),
        nullable=True,
    )
    action_type: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="requested"
    )
    source_utterance: Mapped[str] = mapped_column(Text, nullable=False)
    pickup_location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    destination: Mapped[str | None] = mapped_column(String(255), nullable=True)
    provider: Mapped[str | None] = mapped_column(String(80), nullable=True)
    vehicle_category: Mapped[str | None] = mapped_column(String(32), nullable=True)
    fare_source: Mapped[str | None] = mapped_column(String(32), nullable=True)
    estimated_fare: Mapped[float | None] = mapped_column(Float, nullable=True)
    quoted_fare: Mapped[float | None] = mapped_column(Float, nullable=True)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="INR")
    estimated_duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    distance_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    quote_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    provider_booking_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    confirmation_timestamp: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    booking_timestamp: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    provider_response_metadata: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class MedicineReminder(Base):
    """Durable, mother-owned medicine reminder (NEVER prescribes or modifies dosage)."""

    __tablename__ = "medicine_reminders"
    __table_args__ = (
        Index("ix_med_rem_user_status", "user_id", "status"),
        Index("ix_med_rem_rel", "family_relationship_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    family_relationship_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("family_relationships.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    medicine_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    schedule_type: Mapped[str] = mapped_column(String(24), nullable=False, default="daily")
    scheduled_local_time: Mapped[str] = mapped_column(String(8), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="UTC")
    recurrence_days: Mapped[str | None] = mapped_column(String(64), nullable=True)
    start_date: Mapped[str] = mapped_column(String(16), nullable=False)
    end_date: Mapped[str | None] = mapped_column(String(16), nullable=True)
    user_provided_instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="pending_confirmation"
    )
    created_by: Mapped[str] = mapped_column(String(36), nullable=False)
    confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class MedicineReminderOccurrence(Base):
    """Individual scheduled UTC occurrence with idempotent response tracking."""

    __tablename__ = "medicine_reminder_occurrences"
    __table_args__ = (
        UniqueConstraint(
            "reminder_id",
            "scheduled_at_utc",
            name="uq_med_occ_reminder_scheduled_utc",
        ),
        Index("ix_med_occ_user_status_sched", "user_id", "status", "scheduled_at_utc"),
        Index("ix_med_occ_reminder_sched", "reminder_id", "scheduled_at_utc"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    reminder_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("medicine_reminders.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    scheduled_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    local_timezone: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="scheduled")
    delivered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    responded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    response_type: Mapped[str | None] = mapped_column(String(24), nullable=True)
    snoozed_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    notification_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class FamilyReminder(Base):
    """Son-created, mother-received daily reminder (meal, medicine, activity, custom).

    Sakhie speaks ``spoken_message`` warmly without mentioning the reminder creator.
    """

    __tablename__ = "family_reminders"
    __table_args__ = (
        Index("ix_fam_rem_rel_status", "relationship_id", "status"),
        Index("ix_fam_rem_mother_status", "recipient_mother_id", "status"),
        Index("ix_fam_rem_son", "created_by_son_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    relationship_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("family_relationships.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_by_son_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    recipient_mother_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(24), nullable=False, default="custom")
    spoken_message: Mapped[str] = mapped_column(String(300), nullable=False)
    schedule_type: Mapped[str] = mapped_column(String(24), nullable=False, default="daily")
    scheduled_local_time: Mapped[str] = mapped_column(String(8), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="UTC")
    recurrence_days: Mapped[str | None] = mapped_column(String(64), nullable=True)
    start_date: Mapped[str] = mapped_column(String(16), nullable=False)
    end_date: Mapped[str | None] = mapped_column(String(16), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="active")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class FamilyReminderOccurrence(Base):
    """Scheduled occurrence synchronized to the mother's device with honest delivery state."""

    __tablename__ = "family_reminder_occurrences"
    __table_args__ = (
        UniqueConstraint(
            "reminder_id",
            "scheduled_at_utc",
            name="uq_fam_occ_reminder_sched_utc",
        ),
        Index(
            "ix_fam_occ_mother_status_sched",
            "recipient_mother_id",
            "status",
            "scheduled_at_utc",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    reminder_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("family_reminders.id", ondelete="CASCADE"), nullable=False
    )
    recipient_mother_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    reminder_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    scheduled_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    local_timezone: Mapped[str] = mapped_column(String(64), nullable=False)
    spoken_message_snapshot: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="scheduled")
    synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    notification_displayed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    speech_started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    speech_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    acknowledged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class TrustedContact(Base):
    """Validated trusted contact linked to an accepted mother-son relationship."""

    __tablename__ = "trusted_contacts"
    __table_args__ = (
        Index("ix_trusted_contacts_rel_priority", "relationship_id", "priority"),
        Index("ix_trusted_contacts_mother", "elderly_user_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    relationship_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("family_relationships.id", ondelete="CASCADE"),
        nullable=False,
    )
    elderly_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    created_by_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    contact_name: Mapped[str] = mapped_column(String(120), nullable=False)
    relationship_label: Mapped[str] = mapped_column(String(64), nullable=False)
    phone_number: Mapped[str] = mapped_column(String(32), nullable=False)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    contact_type: Mapped[str] = mapped_column(String(32), nullable=False, default="family")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class HelpRequest(Base):
    """Explicitly tracked help or emergency assistance request (never fakes call connected)."""

    __tablename__ = "help_requests"
    __table_args__ = (
        UniqueConstraint(
            "elderly_user_id",
            "idempotency_key",
            name="uq_help_req_mother_idem",
        ),
        Index("ix_help_req_mother_status", "elderly_user_id", "status", "created_at"),
        Index("ix_help_req_rel", "relationship_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    elderly_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    relationship_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("family_relationships.id", ondelete="SET NULL"),
        nullable=True,
    )
    selected_contact_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("trusted_contacts.id", ondelete="SET NULL"),
        nullable=True,
    )
    session_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("conversation_sessions.id", ondelete="SET NULL"),
        nullable=True,
    )
    intent: Mapped[str] = mapped_column(String(40), nullable=False)
    is_urgent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="help_requested")
    source_utterance: Mapped[str] = mapped_column(Text, nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    alert_delivery_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="pending_no_push_provider"
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    cancelled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class EmergencyEvent(Base):
    """Immutable audit log of state changes for a help or emergency request."""

    __tablename__ = "emergency_events"
    __table_args__ = (
        Index("ix_emergency_events_req_created", "help_request_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    help_request_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("help_requests.id", ondelete="CASCADE"), nullable=False
    )
    event_type: Mapped[str] = mapped_column(String(48), nullable=False)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

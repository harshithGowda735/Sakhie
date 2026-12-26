"""Schemas for Stage 7 authentication, QR family invitations, and explicit consent."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

UserRole = Literal["elderly", "caregiver"]
InvitationStatus = Literal["pending", "accepted", "rejected", "expired", "cancelled"]
RelationshipStatus = Literal["accepted", "revoked"]


class RegisterRequest(BaseModel):
    """Account registration payload for either mother (elderly) or son (caregiver)."""

    name: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    role: UserRole
    preferred_language: str = Field(default="kn-IN", max_length=16)


class LoginRequest(BaseModel):
    """Email/password sign-in payload."""

    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    """Refresh-token rotation payload."""

    refresh_token: str = Field(min_length=16, max_length=256)


class LogoutRequest(BaseModel):
    """Optional refresh token for session revocation."""

    refresh_token: str | None = Field(default=None, max_length=256)


class AuthUserResponse(BaseModel):
    """Safe authenticated user profile (never exposes password_hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: str | None
    role: str
    preferred_language: str


class AuthTokenResponse(BaseModel):
    """Short-lived access token + single-use refresh token returned on login/register/refresh."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_at: datetime
    user: AuthUserResponse


class InvitationCreateRequest(BaseModel):
    """Request by authenticated son to generate a QR invitation for his mother."""

    relationship_label: str = Field(default="son", min_length=1, max_length=64)


class InvitationCreateResponse(BaseModel):
    """Newly created QR invitation containing only the opaque pairing payload."""

    id: str
    status: InvitationStatus
    relationship_label: str
    qr_payload: str = Field(
        description="Opaque deep link to encode in QR (contains NO user IDs or secrets)."
    )
    raw_token: str = Field(
        description="Opaque single-use token (also inside qr_payload) for manual fallback."
    )
    expires_at: datetime
    created_at: datetime


class InvitationSummaryResponse(BaseModel):
    """Public summary of a son's invitation (never returns raw token after creation)."""

    id: str
    status: InvitationStatus
    relationship_label: str
    expires_at: datetime
    relationship_id: str | None
    created_at: datetime
    resolved_at: datetime | None


class InvitationListResponse(BaseModel):
    """List of invitations created by the authenticated son."""

    items: list[InvitationSummaryResponse]


class InvitationValidateRequest(BaseModel):
    """Raw token or scanned QR payload submitted by the authenticated mother."""

    token_or_payload: str = Field(min_length=8, max_length=512)


class ConsentPermissions(BaseModel):
    """Granular, mother-controlled sharing permissions."""

    share_conversation_transcripts: bool = False
    share_activity_history: bool = False
    share_voice_message_status: bool = True
    share_payment_requests: bool = False
    share_medicine_reminders: bool = False


class InvitationValidateResponse(BaseModel):
    """Details shown to the mother before she decides to Accept or Reject."""

    invitation_id: str
    status: InvitationStatus
    inviter_name: str
    relationship_label: str
    expires_at: datetime
    requested_permissions: list[str]


class InvitationRespondRequest(BaseModel):
    """Mother's explicit decision after scanning and reviewing the invitation."""

    token_or_payload: str = Field(min_length=8, max_length=512)
    decision: Literal["accept", "reject"]
    permissions: ConsentPermissions = Field(default_factory=ConsentPermissions)


class InvitationOnboardRequest(BaseModel):
    """Passwordless mother onboarding exchange using a single-use invitation token."""

    token_or_payload: str = Field(min_length=8, max_length=512)
    mother_name: str = Field(default="Amma", min_length=1, max_length=120)
    preferred_language: str = Field(default="kn-IN", max_length=16)
    permissions: ConsentPermissions = Field(default_factory=ConsentPermissions)


class InvitationRespondResponse(BaseModel):
    """Outcome of the mother's explicit accept/reject action."""

    invitation_id: str
    status: InvitationStatus
    relationship_id: str | None = None
    relationship_status: str | None = None
    consents: ConsentPermissions | None = None


class ConsentUpdateRequest(BaseModel):
    """Mother-only permission update (partial or full)."""

    share_conversation_transcripts: bool | None = None
    share_activity_history: bool | None = None
    share_voice_message_status: bool | None = None
    share_payment_requests: bool | None = None
    share_medicine_reminders: bool | None = None


class ConsentResponse(BaseModel):
    """Current granular consent state for a relationship."""

    relationship_id: str
    relationship_status: str
    share_conversation_transcripts: bool
    share_activity_history: bool
    share_voice_message_status: bool
    share_payment_requests: bool
    share_medicine_reminders: bool = False
    granted_at: datetime
    updated_at: datetime


class ConsentHistoryEntry(BaseModel):
    """Immutable audit record of a single consent toggle."""

    id: str
    permission_name: str
    old_value: bool
    new_value: bool
    created_at: datetime


class PairedRelationshipResponse(BaseModel):
    """Connected or revoked relationship summary including consent state."""

    id: str
    elderly_user_id: str
    elderly_name: str
    caregiver_user_id: str
    caregiver_name: str
    relationship_label: str
    status: str
    accepted_at: datetime | None
    revoked_at: datetime | None
    consents: ConsentResponse | None = None


class PairedRelationshipListResponse(BaseModel):
    """List of relationships with lifecycle and consent details."""

    items: list[PairedRelationshipResponse]

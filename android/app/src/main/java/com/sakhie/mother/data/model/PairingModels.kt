package com.sakhie.mother.data.model

data class AuthTokens(
    val accessToken: String,
    val refreshToken: String,
    val userId: String,
    val userName: String,
    val userEmail: String
)

data class ConsentPermissions(
    val shareConversationTranscripts: Boolean = false,
    val shareActivityHistory: Boolean = false,
    val shareVoiceMessageStatus: Boolean = true,
    val sharePaymentRequests: Boolean = false
)

data class ValidatedInvitation(
    val invitationId: String,
    val inviterName: String,
    val relationshipLabel: String,
    val expiresAt: String
)

data class PairedFamilyRelationship(
    val id: String,
    val caregiverName: String,
    val relationshipLabel: String,
    val status: String,
    val consents: ConsentPermissions
)

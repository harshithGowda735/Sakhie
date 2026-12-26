package com.sakhie.mother.data.remote

import com.sakhie.mother.data.model.AuthTokens
import com.sakhie.mother.data.model.ConsentPermissions
import com.sakhie.mother.data.model.PairedFamilyRelationship
import com.sakhie.mother.data.model.ValidatedInvitation
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.util.concurrent.TimeUnit

class PairingApiClient(
    private val baseUrlProvider: () -> String,
    private val accessTokenProvider: () -> String,
    private val client: OkHttpClient = OkHttpClient.Builder()
        .connectTimeout(15, TimeUnit.SECONDS)
        .readTimeout(25, TimeUnit.SECONDS)
        .build()
) {
    private val jsonMedia = "application/json; charset=utf-8".toMediaType()

    private fun url(path: String): String {
        val base = baseUrlProvider().trimEnd('/')
        return if (path.startsWith("/")) "$base$path" else "$base/$path"
    }

    private fun Request.Builder.withBearer(): Request.Builder {
        val token = accessTokenProvider().trim()
        if (token.isNotEmpty()) {
            header("Authorization", "Bearer $token")
        }
        return this
    }

    private fun parseError(body: String, code: Int): String {
        return try {
            val json = JSONObject(body)
            json.optString("message").ifBlank { "Request failed ($code)." }
        } catch (_: Exception) {
            "Request failed ($code)."
        }
    }

    suspend fun login(email: String, password: String): AuthTokens = withContext(Dispatchers.IO) {
        val payload = JSONObject()
            .put("email", email.trim())
            .put("password", password)
            .toString()
        val req = Request.Builder()
            .url(url("/api/v1/auth/login"))
            .post(payload.toRequestBody(jsonMedia))
            .build()
        client.newCall(req).execute().use { resp ->
            val body = resp.body?.string().orEmpty()
            if (!resp.isSuccessful) throw IllegalStateException(parseError(body, resp.code))
            parseAuthTokens(body)
        }
    }

    suspend fun registerMother(
        name: String,
        email: String,
        password: String,
        languageCode: String
    ): AuthTokens = withContext(Dispatchers.IO) {
        val payload = JSONObject()
            .put("name", name.trim())
            .put("email", email.trim())
            .put("password", password)
            .put("role", "elderly")
            .put("preferred_language", languageCode)
            .toString()
        val req = Request.Builder()
            .url(url("/api/v1/auth/register"))
            .post(payload.toRequestBody(jsonMedia))
            .build()
        client.newCall(req).execute().use { resp ->
            val body = resp.body?.string().orEmpty()
            if (!resp.isSuccessful) throw IllegalStateException(parseError(body, resp.code))
            parseAuthTokens(body)
        }
    }

    suspend fun previewInvitationPublic(tokenOrPayload: String): ValidatedInvitation =
        withContext(Dispatchers.IO) {
            val payload = JSONObject()
                .put("token_or_payload", tokenOrPayload.trim())
                .toString()
            val req = Request.Builder()
                .url(url("/api/v1/pairing/invitations/preview"))
                .post(payload.toRequestBody(jsonMedia))
                .build()
            client.newCall(req).execute().use { resp ->
                val body = resp.body?.string().orEmpty()
                if (!resp.isSuccessful) throw IllegalStateException(parseError(body, resp.code))
                val json = JSONObject(body)
                ValidatedInvitation(
                    invitationId = json.getString("invitation_id"),
                    inviterName = json.getString("inviter_name"),
                    relationshipLabel = json.optString("relationship_label", "son"),
                    expiresAt = json.getString("expires_at")
                )
            }
        }

    suspend fun onboardWithInvitation(
        tokenOrPayload: String,
        motherName: String,
        languageCode: String,
        permissions: ConsentPermissions
    ): AuthTokens = withContext(Dispatchers.IO) {
        val permsJson = JSONObject()
            .put("share_conversation_transcripts", permissions.shareConversationTranscripts)
            .put("share_activity_history", permissions.shareActivityHistory)
            .put("share_voice_message_status", permissions.shareVoiceMessageStatus)
            .put("share_payment_requests", permissions.sharePaymentRequests)
        val payload = JSONObject()
            .put("token_or_payload", tokenOrPayload.trim())
            .put("mother_name", motherName.trim().ifBlank { "Amma" })
            .put("preferred_language", languageCode)
            .put("permissions", permsJson)
            .toString()
        val req = Request.Builder()
            .url(url("/api/v1/pairing/onboard"))
            .post(payload.toRequestBody(jsonMedia))
            .build()
        client.newCall(req).execute().use { resp ->
            val body = resp.body?.string().orEmpty()
            if (!resp.isSuccessful) throw IllegalStateException(parseError(body, resp.code))
            parseAuthTokens(body)
        }
    }

    suspend fun validateInvitation(tokenOrPayload: String): ValidatedInvitation =
        withContext(Dispatchers.IO) {
            val payload = JSONObject()
                .put("token_or_payload", tokenOrPayload.trim())
                .toString()
            val req = Request.Builder()
                .url(url("/api/v1/pairing/invitations/validate"))
                .withBearer()
                .post(payload.toRequestBody(jsonMedia))
                .build()
            client.newCall(req).execute().use { resp ->
                val body = resp.body?.string().orEmpty()
                if (!resp.isSuccessful) throw IllegalStateException(parseError(body, resp.code))
                val json = JSONObject(body)
                ValidatedInvitation(
                    invitationId = json.getString("invitation_id"),
                    inviterName = json.getString("inviter_name"),
                    relationshipLabel = json.optString("relationship_label", "son"),
                    expiresAt = json.getString("expires_at")
                )
            }
        }

    suspend fun respondToInvitation(
        tokenOrPayload: String,
        decision: String,
        permissions: ConsentPermissions
    ): String = withContext(Dispatchers.IO) {
        val permsJson = JSONObject()
            .put("share_conversation_transcripts", permissions.shareConversationTranscripts)
            .put("share_activity_history", permissions.shareActivityHistory)
            .put("share_voice_message_status", permissions.shareVoiceMessageStatus)
            .put("share_payment_requests", permissions.sharePaymentRequests)
        val payload = JSONObject()
            .put("token_or_payload", tokenOrPayload.trim())
            .put("decision", decision)
            .put("permissions", permsJson)
            .toString()
        val req = Request.Builder()
            .url(url("/api/v1/pairing/invitations/respond"))
            .withBearer()
            .post(payload.toRequestBody(jsonMedia))
            .build()
        client.newCall(req).execute().use { resp ->
            val body = resp.body?.string().orEmpty()
            if (!resp.isSuccessful) throw IllegalStateException(parseError(body, resp.code))
            JSONObject(body).getString("status")
        }
    }

    suspend fun listRelationships(): List<PairedFamilyRelationship> = withContext(Dispatchers.IO) {
        val req = Request.Builder()
            .url(url("/api/v1/pairing/relationships"))
            .withBearer()
            .get()
            .build()
        client.newCall(req).execute().use { resp ->
            val body = resp.body?.string().orEmpty()
            if (!resp.isSuccessful) throw IllegalStateException(parseError(body, resp.code))
            val arr = JSONObject(body).getJSONArray("items")
            val result = mutableListOf<PairedFamilyRelationship>()
            for (i in 0 until arr.length()) {
                val obj = arr.getJSONObject(i)
                val consentObj = obj.optJSONObject("consents")
                val consents = if (consentObj != null) {
                    ConsentPermissions(
                        shareConversationTranscripts = consentObj.optBoolean("share_conversation_transcripts", false),
                        shareActivityHistory = consentObj.optBoolean("share_activity_history", false),
                        shareVoiceMessageStatus = consentObj.optBoolean("share_voice_message_status", true),
                        sharePaymentRequests = consentObj.optBoolean("share_payment_requests", false)
                    )
                } else {
                    ConsentPermissions()
                }
                result.add(
                    PairedFamilyRelationship(
                        id = obj.getString("id"),
                        caregiverName = obj.optString("caregiver_name", "Family"),
                        relationshipLabel = obj.optString("relationship_label", "son"),
                        status = obj.optString("status", "accepted"),
                        consents = consents
                    )
                )
            }
            result
        }
    }

    suspend fun updateConsent(
        relationshipId: String,
        permissions: ConsentPermissions
    ): ConsentPermissions = withContext(Dispatchers.IO) {
        val payload = JSONObject()
            .put("share_conversation_transcripts", permissions.shareConversationTranscripts)
            .put("share_activity_history", permissions.shareActivityHistory)
            .put("share_voice_message_status", permissions.shareVoiceMessageStatus)
            .put("share_payment_requests", permissions.sharePaymentRequests)
            .toString()
        val req = Request.Builder()
            .url(url("/api/v1/pairing/relationships/$relationshipId/consent"))
            .withBearer()
            .patch(payload.toRequestBody(jsonMedia))
            .build()
        client.newCall(req).execute().use { resp ->
            val body = resp.body?.string().orEmpty()
            if (!resp.isSuccessful) throw IllegalStateException(parseError(body, resp.code))
            val c = JSONObject(body)
            ConsentPermissions(
                shareConversationTranscripts = c.optBoolean("share_conversation_transcripts", false),
                shareActivityHistory = c.optBoolean("share_activity_history", false),
                shareVoiceMessageStatus = c.optBoolean("share_voice_message_status", true),
                sharePaymentRequests = c.optBoolean("share_payment_requests", false)
            )
        }
    }

    suspend fun revokeRelationship(relationshipId: String): Unit = withContext(Dispatchers.IO) {
        val req = Request.Builder()
            .url(url("/api/v1/pairing/relationships/$relationshipId/revoke"))
            .withBearer()
            .post("{}".toRequestBody(jsonMedia))
            .build()
        client.newCall(req).execute().use { resp ->
            val body = resp.body?.string().orEmpty()
            if (!resp.isSuccessful) throw IllegalStateException(parseError(body, resp.code))
        }
    }

    private fun parseAuthTokens(body: String): AuthTokens {
        val json = JSONObject(body)
        val user = json.getJSONObject("user")
        return AuthTokens(
            accessToken = json.getString("access_token"),
            refreshToken = json.getString("refresh_token"),
            userId = user.getString("id"),
            userName = user.optString("name", "Mother"),
            userEmail = user.optString("email", "")
        )
    }
}

package com.sakhie.mother.data.remote

import com.sakhie.mother.data.model.FamilyMessageItem
import com.sakhie.mother.data.model.FamilyMessageRef
import com.sakhie.mother.data.model.FamilyMessagesPage
import com.sakhie.mother.data.model.SakhieError
import com.sakhie.mother.data.model.VoiceTurnResult
import com.sakhie.mother.music.MusicActionProposal
import com.sakhie.mother.music.MusicActionResult
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withContext
import okhttp3.Call
import okhttp3.Callback
import okhttp3.Response
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import okio.ByteString.Companion.decodeBase64
import org.json.JSONObject
import java.io.IOException
import java.net.SocketTimeoutException
import java.net.UnknownHostException
import java.util.concurrent.TimeUnit
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException

class SakhieApiClient(
    private val baseUrlProvider: () -> String,
    private val userIdProvider: () -> String,
    private val client: OkHttpClient = defaultClient(),
    private val accessTokenProvider: () -> String = { "" }
) {
    private fun url(path: String): String {
        val base = baseUrlProvider().trimEnd('/')
        val rel = if (path.startsWith("/")) path else "/$path"
        return "$base$rel"
    }

    private fun Request.Builder.withDevIdentity(): Request.Builder {
        val token = accessTokenProvider().trim()
        if (token.isNotEmpty()) {
            header("Authorization", "Bearer $token")
            return this
        }
        val uid = userIdProvider().trim()
        if (uid.isNotEmpty()) {
            header("X-User-Id", uid)
        }
        return this
    }

    suspend fun checkHealth(): Boolean = withContext(Dispatchers.IO) {
        val req = Request.Builder().url(url("/health")).get().build()
        try {
            client.newCall(req).execute().use { it.isSuccessful }
        } catch (_: Exception) {
            false
        }
    }

    suspend fun sendVoiceTurn(
        wavBytes: ByteArray,
        languageCode: String,
        sessionId: String?,
        idempotencyKey: String
    ): VoiceTurnResult = withContext(Dispatchers.IO) {
        val audioBody = wavBytes.toRequestBody("audio/wav".toMediaType())
        val formBuilder = MultipartBody.Builder()
            .setType(MultipartBody.FORM)
            .addFormDataPart("audio", "voice.wav", audioBody)
            .addFormDataPart("language_code", languageCode)
            .addFormDataPart("idempotency_key", idempotencyKey)
        if (!sessionId.isNullOrBlank()) {
            formBuilder.addFormDataPart("session_id", sessionId)
        }

        val req = Request.Builder()
            .url(url("/api/v1/voice/audio-turn"))
            .withDevIdentity()
            .post(formBuilder.build())
            .build()

        execute(req) { body ->
            val json = JSONObject(body)
            val audioB64 = json.optString("audio_base64", "")
            val decoded = audioB64.decodeBase64()?.toByteArray()
                ?: throw SakhieError(SakhieError.ErrorKind.SERVER_ERROR, "Invalid audio payload")
            val fmObj = json.optJSONObject("family_message")
            val fmRef = fmObj?.let {
                FamilyMessageRef(
                    available = it.optBoolean("available", false),
                    unreadCount = it.optInt("unread_count", 0),
                    messageId = it.optStringOrNull("message_id"),
                    senderName = it.optStringOrNull("sender_name"),
                    audioEndpoint = it.optStringOrNull("audio_endpoint"),
                    durationSeconds = if (it.isNull("duration_seconds")) null else it.optDouble("duration_seconds"),
                    status = it.optStringOrNull("status")
                )
            }
            val musicObj = json.optJSONObject("music_action")
            val musicProposal = musicObj?.let {
                val params = it.optJSONObject("parameters")
                MusicActionProposal(
                    id = it.getString("id"),
                    intent = it.optString("intent", "UNKNOWN_MUSIC_REQUEST"),
                    songTitle = params?.optStringOrNull("song_title"),
                    artist = params?.optStringOrNull("artist"),
                    language = params?.optStringOrNull("language"),
                    category = params?.optStringOrNull("category"),
                    devotional = params?.optBoolean("devotional", false) ?: false,
                    volumeDirection = params?.optStringOrNull("volume_direction"),
                    volumeDelta = if (params != null && !params.isNull("volume_delta")) params.optInt("volume_delta") else null,
                    sourceUtterance = it.optString("source_utterance", "")
                )
            }
            VoiceTurnResult(
                requestId = json.optString("request_id"),
                sessionId = json.optString("session_id"),
                transcript = json.optString("transcript"),
                detectedLanguage = json.optString("detected_language", languageCode),
                replyText = json.optString("reply_text"),
                audioBytes = decoded,
                isMock = json.optBoolean("is_mock", false),
                familyMessage = fmRef,
                musicAction = musicProposal
            )
        }
    }

    suspend fun ackMusicAction(result: MusicActionResult): Unit = withContext(Dispatchers.IO) {
        val payload = JSONObject().put("status", result.status).apply {
            result.selectedTrackTitle?.let { put("selected_track_title", it) }
            result.selectedTrackArtist?.let { put("selected_track_artist", it) }
            result.errorCode?.let { put("error_code", it) }
            result.errorMessage?.let { put("error_message", it) }
        }.toString()
        val req = Request.Builder()
            .url(url("/api/v1/music/actions/${result.actionId}/ack"))
            .withDevIdentity()
            .post(payload.toRequestBody("application/json; charset=utf-8".toMediaType()))
            .build()
        try {
            client.newCall(req).execute().use { /* best-effort status ack */ }
        } catch (_: Exception) {
            // Do not crash playback UI on transient ack network failure.
        }
    }

    suspend fun listFamilyMessages(
        unreadOnly: Boolean = false,
        limit: Int = 50,
        offset: Int = 0
    ): FamilyMessagesPage = withContext(Dispatchers.IO) {
        val req = Request.Builder()
            .url(url("/api/v1/family/messages?unread_only=$unreadOnly&limit=$limit&offset=$offset"))
            .withDevIdentity()
            .get()
            .build()

        execute(req, retryOnceOnTransient = true) { body ->
            val json = JSONObject(body)
            val arr = json.optJSONArray("items")
            val items = mutableListOf<FamilyMessageItem>()
            if (arr != null) {
                for (i in 0 until arr.length()) {
                    val obj = arr.getJSONObject(i)
                    items.add(parseFamilyMessageItem(obj))
                }
            }
            FamilyMessagesPage(
                items = items,
                total = json.optInt("total", items.size),
                unreadCount = json.optInt("unread_count", 0)
            )
        }
    }

    suspend fun downloadFamilyMessageAudio(audioEndpoint: String): ByteArray =
        withContext(Dispatchers.IO) {
            val req = Request.Builder()
                .url(url(audioEndpoint))
                .withDevIdentity()
                .get()
                .build()
            try {
                client.newCall(req).execute().use { resp ->
                    if (!resp.isSuccessful) {
                        throw mapHttpError(resp.code, resp.body?.string().orEmpty())
                    }
                    val bytes = resp.body?.bytes()
                        ?: throw SakhieError(SakhieError.ErrorKind.EMPTY_MESSAGE, "Empty audio")
                    if (bytes.isEmpty()) {
                        throw SakhieError(SakhieError.ErrorKind.EMPTY_MESSAGE, "Empty audio")
                    }
                    bytes
                }
            } catch (e: SakhieError) {
                throw e
            } catch (e: Exception) {
                throw mapException(e)
            }
        }

    suspend fun acknowledgeMessagePlayed(messageId: String): FamilyMessageItem =
        withContext(Dispatchers.IO) {
            val emptyBody = ByteArray(0).toRequestBody("application/json".toMediaType())
            val req = Request.Builder()
                .url(url("/api/v1/family/messages/$messageId/played"))
                .withDevIdentity()
                .post(emptyBody)
                .build()

            execute(req) { body -> parseFamilyMessageItem(JSONObject(body)) }
        }

    suspend fun endSession(sessionId: String) = withContext(Dispatchers.IO) {
        val emptyBody = ByteArray(0).toRequestBody("application/json".toMediaType())
        val req = Request.Builder()
            .url(url("/api/v1/conversations/sessions/$sessionId/end"))
            .withDevIdentity()
            .post(emptyBody)
            .build()
        try {
            client.newCall(req).execute().close()
        } catch (_: Exception) {
            // Non-fatal on app exit/reset.
        }
    }

    private fun parseFamilyMessageItem(obj: JSONObject): FamilyMessageItem {
        return FamilyMessageItem(
            id = obj.getString("id"),
            relationshipId = obj.optString("relationship_id"),
            senderUserId = obj.optString("sender_user_id"),
            contentType = obj.optString("content_type", "audio/wav"),
            fileSizeBytes = obj.optInt("file_size_bytes", 0),
            durationSeconds = if (obj.isNull("duration_seconds")) null else obj.optDouble("duration_seconds"),
            status = obj.optString("status", "sent"),
            audioEndpoint = obj.getString("audio_endpoint"),
            createdAt = obj.optString("created_at")
        )
    }

    private suspend fun awaitResponse(request: Request): Response =
        suspendCancellableCoroutine { cont ->
            val call = client.newCall(request)
            cont.invokeOnCancellation { call.cancel() }
            call.enqueue(object : Callback {
                override fun onFailure(call: Call, e: IOException) {
                    if (!cont.isCancelled) cont.resumeWithException(e)
                }

                override fun onResponse(call: Call, response: Response) {
                    if (cont.isCancelled) {
                        response.close()
                    } else {
                        cont.resume(response)
                    }
                }
            })
        }

    private suspend fun <T> execute(
        request: Request,
        retryOnceOnTransient: Boolean = false,
        parser: (String) -> T
    ): T {
        val maxAttempts = if (retryOnceOnTransient) 2 else 1
        var lastError: Exception? = null
        for (attempt in 1..maxAttempts) {
            try {
                awaitResponse(request).use { resp ->
                    val bodyStr = resp.body?.string().orEmpty()
                    if (resp.isSuccessful) {
                        return parser(bodyStr)
                    }
                    if (retryOnceOnTransient && attempt < maxAttempts && resp.code in setOf(502, 503, 504)) {
                        lastError = mapHttpError(resp.code, bodyStr)
                        delay(250)
                        return@use
                    }
                    throw mapHttpError(resp.code, bodyStr)
                }
            } catch (e: SakhieError) {
                throw e
            } catch (e: Exception) {
                val mapped = mapException(e)
                if (retryOnceOnTransient && attempt < maxAttempts && e is IOException) {
                    lastError = mapped
                    delay(250)
                    continue
                }
                throw mapped
            }
        }
        throw (lastError as? SakhieError) ?: SakhieError(
            SakhieError.ErrorKind.SERVER_ERROR,
            "Request failed"
        )
    }

    private fun mapHttpError(code: Int, body: String): SakhieError {
        val kind = when (code) {
            401, 403 -> SakhieError.ErrorKind.UNAUTHORIZED
            400, 413, 415, 422 -> SakhieError.ErrorKind.INVALID_AUDIO
            504 -> SakhieError.ErrorKind.TIMEOUT
            else -> SakhieError.ErrorKind.SERVER_ERROR
        }
        val msg = try {
            JSONObject(body).optString("message").ifBlank { "HTTP $code" }
        } catch (_: Exception) {
            "HTTP $code"
        }
        return SakhieError(kind, msg)
    }

    private fun mapException(e: Exception): SakhieError {
        return when (e) {
            is SocketTimeoutException -> SakhieError(SakhieError.ErrorKind.TIMEOUT, "Request timed out")
            is UnknownHostException -> SakhieError(SakhieError.ErrorKind.NO_INTERNET, "No internet connection")
            is IOException -> SakhieError(SakhieError.ErrorKind.NO_INTERNET, e.message ?: "Network error")
            else -> SakhieError(SakhieError.ErrorKind.UNKNOWN, e.message ?: "Unexpected error")
        }
    }

    private fun JSONObject.optStringOrNull(key: String): String? {
        return if (isNull(key)) null else optString(key).takeIf { it.isNotBlank() }
    }

    companion object {
        fun defaultClient(): OkHttpClient {
            return OkHttpClient.Builder()
                .connectTimeout(10, TimeUnit.SECONDS)
                .readTimeout(45, TimeUnit.SECONDS)
                .writeTimeout(30, TimeUnit.SECONDS)
                .build()
        }
    }
}

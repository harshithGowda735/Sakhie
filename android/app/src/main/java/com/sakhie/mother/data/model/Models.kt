package com.sakhie.mother.data.model

import com.sakhie.mother.music.MusicActionProposal

enum class SupportedLanguage(
    val code: String,
    val nativeLabel: String,
    val englishLabel: String
) {
    KANNADA("kn-IN", "ಕನ್ನಡ", "Kannada"),
    HINDI("hi-IN", "हिन्दी", "Hindi"),
    ENGLISH("en-IN", "English", "English");

    companion object {
        fun fromCode(code: String?): SupportedLanguage {
            return entries.firstOrNull { it.code == code } ?: KANNADA
        }
    }
}

data class FamilyMessageRef(
    val available: Boolean,
    val unreadCount: Int,
    val messageId: String?,
    val senderName: String?,
    val audioEndpoint: String?,
    val durationSeconds: Double?,
    val status: String?
)

data class VoiceTurnResult(
    val requestId: String,
    val sessionId: String,
    val transcript: String,
    val detectedLanguage: String,
    val replyText: String,
    val audioBytes: ByteArray,
    val isMock: Boolean,
    val familyMessage: FamilyMessageRef?,
    val musicAction: MusicActionProposal? = null
)

data class FamilyMessageItem(
    val id: String,
    val relationshipId: String,
    val senderUserId: String,
    val contentType: String,
    val fileSizeBytes: Int,
    val durationSeconds: Double?,
    val status: String,
    val audioEndpoint: String,
    val createdAt: String
) {
    val isPlayed: Boolean get() = status == "played"
}

data class FamilyMessagesPage(
    val items: List<FamilyMessageItem>,
    val total: Int,
    val unreadCount: Int
)

enum class VoiceStatus {
    IDLE,
    RECORDING,
    PROCESSING,
    PLAYING,
    INTERRUPTED,
    ERROR
}

class SakhieError(val kind: ErrorKind, override val message: String) : Exception(message) {
    enum class ErrorKind {
        NO_INTERNET,
        TIMEOUT,
        MIC_PERMISSION,
        RECORDING_FAILED,
        PLAYBACK_FAILED,
        SERVER_ERROR,
        UNAUTHORIZED,
        INVALID_AUDIO,
        EMPTY_MESSAGE,
        UNKNOWN
    }
}

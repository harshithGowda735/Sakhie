package com.sakhie.mother.data.repository

import com.sakhie.mother.data.model.FamilyMessageItem
import com.sakhie.mother.data.model.FamilyMessagesPage
import com.sakhie.mother.data.model.SupportedLanguage
import com.sakhie.mother.data.model.VoiceTurnResult
import com.sakhie.mother.data.remote.SakhieApiClient
import com.sakhie.mother.music.MusicActionResult
import java.util.UUID

class SakhieRepository(
    private val api: SakhieApiClient
) {
    suspend fun checkHealth(): Boolean = api.checkHealth()

    suspend fun sendVoiceTurn(
        wavBytes: ByteArray,
        language: SupportedLanguage,
        sessionId: String?
    ): VoiceTurnResult {
        return api.sendVoiceTurn(
            wavBytes = wavBytes,
            languageCode = language.code,
            sessionId = sessionId,
            idempotencyKey = UUID.randomUUID().toString()
        )
    }

    suspend fun fetchFamilyMessages(unreadOnly: Boolean = false): FamilyMessagesPage {
        return api.listFamilyMessages(unreadOnly = unreadOnly)
    }

    suspend fun fetchFamilyMessageAudio(audioEndpoint: String): ByteArray {
        return api.downloadFamilyMessageAudio(audioEndpoint)
    }

    suspend fun markMessagePlayed(messageId: String): FamilyMessageItem {
        return api.acknowledgeMessagePlayed(messageId)
    }

    suspend fun endSession(sessionId: String) {
        api.endSession(sessionId)
    }

    suspend fun ackMusicAction(result: MusicActionResult) {
        api.ackMusicAction(result)
    }
}

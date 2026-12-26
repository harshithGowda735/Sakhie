package com.sakhie.mother.music

import android.net.Uri

data class MusicTrack(
    val id: String,
    val title: String,
    val artist: String?,
    val album: String?,
    val uri: Uri,
    val durationMs: Long
)

data class MusicActionProposal(
    val id: String,
    val intent: String,
    val songTitle: String? = null,
    val artist: String? = null,
    val language: String? = null,
    val category: String? = null,
    val devotional: Boolean = false,
    val volumeDirection: String? = null,
    val volumeDelta: Int? = null,
    val sourceUtterance: String = ""
)

data class MusicActionResult(
    val actionId: String,
    val status: String, // completed | failed | cancelled | awaiting_clarification
    val selectedTrackTitle: String? = null,
    val selectedTrackArtist: String? = null,
    val errorCode: String? = null,
    val errorMessage: String? = null
)

data class MusicPlaybackState(
    val hasTrack: Boolean = false,
    val trackTitle: String? = null,
    val artist: String? = null,
    val isPlaying: Boolean = false,
    val queueSize: Int = 0,
    val errorMessage: String? = null
)

/**
 * Clean source adapter interface so additional authorized streaming providers
 * can be added later without coupling playback to a single music source.
 */
interface MusicSourceAdapter {
    fun search(proposal: MusicActionProposal): List<MusicTrack>
    fun listAll(): List<MusicTrack>
}

/** Pure matcher helper (unit-testable on JVM without Android ContentResolver). */
object MusicTrackMatcher {
    private val devotionalKeywords = listOf(
        "bhajan", "bhakti", "devotional", "aarti", "arti", "stotra", "shloka",
        "mantra", "devara", "suprabhatam", "hanuman", "shiva", "ganesh", "krishna",
        "ಭಕ್ತಿ", "ಭಜನೆ", "ದೇವರ", "भजन", "भक्ति", "आरती"
    )

    fun score(
        title: String,
        artist: String?,
        album: String?,
        proposal: MusicActionProposal
    ): Int {
        val hay = listOfNotNull(title, artist, album).joinToString(" ").lowercase()
        var score = 0

        if (!proposal.songTitle.isNullOrBlank()) {
            val q = proposal.songTitle.trim().lowercase()
            if (hay.contains(q)) {
                score += 100
            } else {
                val words = q.split(Regex("\\s+")).filter { it.length >= 3 }
                score += words.count { hay.contains(it) } * 20
            }
        }
        if (!proposal.artist.isNullOrBlank()) {
            if (hay.contains(proposal.artist.trim().lowercase())) score += 80
        }
        if (proposal.devotional || proposal.category == "devotional") {
            if (devotionalKeywords.any { hay.contains(it) }) score += 50
        }
        if (!proposal.language.isNullOrBlank()) {
            val langWord = when (proposal.language) {
                "kn-IN" -> "kannada"
                "hi-IN" -> "hindi"
                "en-IN" -> "english"
                else -> ""
            }
            if (langWord.isNotEmpty() && hay.contains(langWord)) score += 25
        }
        return score
    }
}

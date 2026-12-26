package com.sakhie.mother.music

import android.content.ContentUris
import android.content.Context
import android.provider.MediaStore

/**
 * Queries real audio files stored locally on the mother's Android device via MediaStore.
 * Never invents demo songs or scrapes restricted streaming services.
 */
class MediaStoreMusicSource(private val context: Context) : MusicSourceAdapter {

    override fun listAll(): List<MusicTrack> {
        val tracks = mutableListOf<MusicTrack>()
        val projection = arrayOf(
            MediaStore.Audio.Media._ID,
            MediaStore.Audio.Media.TITLE,
            MediaStore.Audio.Media.ARTIST,
            MediaStore.Audio.Media.ALBUM,
            MediaStore.Audio.Media.DURATION
        )
        val selection = "${MediaStore.Audio.Media.IS_MUSIC} != 0"
        val sortOrder = "${MediaStore.Audio.Media.TITLE} ASC"

        context.contentResolver.query(
            MediaStore.Audio.Media.EXTERNAL_CONTENT_URI,
            projection,
            selection,
            null,
            sortOrder
        )?.use { cursor ->
            val idCol = cursor.getColumnIndexOrThrow(MediaStore.Audio.Media._ID)
            val titleCol = cursor.getColumnIndexOrThrow(MediaStore.Audio.Media.TITLE)
            val artistCol = cursor.getColumnIndexOrThrow(MediaStore.Audio.Media.ARTIST)
            val albumCol = cursor.getColumnIndexOrThrow(MediaStore.Audio.Media.ALBUM)
            val durCol = cursor.getColumnIndexOrThrow(MediaStore.Audio.Media.DURATION)

            while (cursor.moveToNext()) {
                val id = cursor.getLong(idCol)
                val title = cursor.getString(titleCol)?.takeIf { it.isNotBlank() } ?: continue
                val artist = cursor.getString(artistCol)?.takeIf { it.isNotBlank() && it != "<unknown>" }
                val album = cursor.getString(albumCol)?.takeIf { it.isNotBlank() && it != "<unknown>" }
                val duration = cursor.getLong(durCol)
                val uri = ContentUris.withAppendedId(MediaStore.Audio.Media.EXTERNAL_CONTENT_URI, id)
                tracks.add(
                    MusicTrack(
                        id = id.toString(),
                        title = title,
                        artist = artist,
                        album = album,
                        uri = uri,
                        durationMs = duration
                    )
                )
            }
        }
        return tracks
    }

    override fun search(proposal: MusicActionProposal): List<MusicTrack> {
        val all = listAll()
        if (all.isEmpty()) return emptyList()

        val scored = all.map { track ->
            track to MusicTrackMatcher.score(track.title, track.artist, track.album, proposal)
        }.sortedByDescending { it.second }

        val positive = scored.filter { it.second > 0 }.map { it.first }
        if (positive.isNotEmpty()) return positive

        // For generic category requests with no keyword matches, only fall back to the
        // device library when the user didn't ask for a specific named song.
        return if (proposal.intent == "PLAY_MUSIC_CATEGORY" && proposal.songTitle.isNullOrBlank()) {
            all
        } else {
            emptyList()
        }
    }
}

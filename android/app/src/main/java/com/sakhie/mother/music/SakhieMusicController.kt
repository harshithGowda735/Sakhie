package com.sakhie.mother.music

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioManager
import android.os.Build
import androidx.core.content.ContextCompat
import androidx.media3.common.MediaItem
import androidx.media3.common.PlaybackException
import androidx.media3.common.Player
import androidx.media3.exoplayer.ExoPlayer
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

/**
 * Lifecycle-safe Media3/ExoPlayer controller for real on-device music playback.
 * Coordinates audio focus cleanly and guards against duplicate action execution.
 */
class SakhieMusicController(
    private val context: Context,
    private val sourceAdapter: MusicSourceAdapter = MediaStoreMusicSource(context)
) {
    private val audioManager = context.getSystemService(Context.AUDIO_SERVICE) as AudioManager
    private var exoPlayer: ExoPlayer? = null
    private var focusRequest: AudioFocusRequest? = null
    private var queue: List<MusicTrack> = emptyList()
    private var currentIndex: Int = -1
    private val executedActionIds = LinkedHashSet<String>()

    private val _state = MutableStateFlow(MusicPlaybackState())
    val state: StateFlow<MusicPlaybackState> = _state.asStateFlow()

    private val focusListener = AudioManager.OnAudioFocusChangeListener { change ->
        when (change) {
            AudioManager.AUDIOFOCUS_LOSS -> pause()
            AudioManager.AUDIOFOCUS_LOSS_TRANSIENT -> pause()
            AudioManager.AUDIOFOCUS_LOSS_TRANSIENT_CAN_DUCK -> exoPlayer?.volume = 0.25f
            AudioManager.AUDIOFOCUS_GAIN -> exoPlayer?.volume = 1.0f
        }
    }

    private fun hasAudioPermission(): Boolean {
        val perm = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            Manifest.permission.READ_MEDIA_AUDIO
        } else {
            Manifest.permission.READ_EXTERNAL_STORAGE
        }
        return ContextCompat.checkSelfPermission(context, perm) == PackageManager.PERMISSION_GRANTED
    }

    private fun ensurePlayer(): ExoPlayer {
        val existing = exoPlayer
        if (existing != null) return existing
        val player = ExoPlayer.Builder(context).build().apply {
            addListener(object : Player.Listener {
                override fun onIsPlayingChanged(isPlaying: Boolean) {
                    updateState(isPlaying = isPlaying)
                }

                override fun onPlaybackStateChanged(playbackState: Int) {
                    if (playbackState == Player.STATE_ENDED && currentIndex + 1 < queue.size) {
                        playAtIndex(currentIndex + 1)
                    }
                }

                override fun onPlayerError(error: PlaybackException) {
                    _state.value = _state.value.copy(
                        isPlaying = false,
                        errorMessage = error.localizedMessage ?: "Playback failed"
                    )
                }
            })
        }
        exoPlayer = player
        return player
    }

    private fun requestFocus(): Boolean {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val req = AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN)
                .setAudioAttributes(
                    AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_MEDIA)
                        .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
                        .build()
                )
                .setOnAudioFocusChangeListener(focusListener)
                .build()
            focusRequest = req
            audioManager.requestAudioFocus(req) == AudioManager.AUDIOFOCUS_REQUEST_GRANTED
        } else {
            @Suppress("DEPRECATION")
            audioManager.requestAudioFocus(
                focusListener,
                AudioManager.STREAM_MUSIC,
                AudioManager.AUDIOFOCUS_GAIN
            ) == AudioManager.AUDIOFOCUS_REQUEST_GRANTED
        }
    }

    private fun abandonFocus() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            focusRequest?.let { audioManager.abandonAudioFocusRequest(it) }
            focusRequest = null
        } else {
            @Suppress("DEPRECATION")
            audioManager.abandonAudioFocus(focusListener)
        }
    }

    private fun playAtIndex(index: Int): MusicTrack? {
        if (index < 0 || index >= queue.size) return null
        val track = queue[index]
        currentIndex = index
        if (!requestFocus()) {
            _state.value = _state.value.copy(isPlaying = false, errorMessage = "Audio focus denied")
            return null
        }
        val player = ensurePlayer()
        player.setMediaItem(MediaItem.fromUri(track.uri))
        player.prepare()
        player.play()
        updateState(isPlaying = true)
        return track
    }

    private fun updateState(isPlaying: Boolean) {
        val current = queue.getOrNull(currentIndex)
        _state.value = MusicPlaybackState(
            hasTrack = current != null,
            trackTitle = current?.title,
            artist = current?.artist,
            isPlaying = isPlaying,
            queueSize = queue.size,
            errorMessage = null
        )
    }

    fun executeAction(proposal: MusicActionProposal): MusicActionResult {
        if (executedActionIds.contains(proposal.id)) {
            val current = queue.getOrNull(currentIndex)
            return MusicActionResult(
                actionId = proposal.id,
                status = "completed",
                selectedTrackTitle = current?.title,
                selectedTrackArtist = current?.artist
            )
        }

        return when (proposal.intent) {
            "PLAY_SONG", "PLAY_MUSIC_CATEGORY", "PLAY_ARTIST" -> {
                if (!hasAudioPermission()) {
                    MusicActionResult(
                        actionId = proposal.id,
                        status = "failed",
                        errorCode = "missing_permission",
                        errorMessage = "Audio library permission is required."
                    )
                } else {
                    val matches = sourceAdapter.search(proposal)
                    if (matches.isEmpty()) {
                        MusicActionResult(
                            actionId = proposal.id,
                            status = "failed",
                            errorCode = "no_matching_track",
                            errorMessage = "No matching song found on this device."
                        )
                    } else {
                        queue = matches
                        val played = playAtIndex(0)
                        if (played != null) {
                            executedActionIds.add(proposal.id)
                            MusicActionResult(
                                actionId = proposal.id,
                                status = "completed",
                                selectedTrackTitle = played.title,
                                selectedTrackArtist = played.artist
                            )
                        } else {
                            MusicActionResult(
                                actionId = proposal.id,
                                status = "failed",
                                errorCode = "audio_focus_failed",
                                errorMessage = "Could not start playback."
                            )
                        }
                    }
                }
            }
            "PAUSE_MUSIC" -> {
                pause()
                executedActionIds.add(proposal.id)
                MusicActionResult(proposal.id, "completed", queue.getOrNull(currentIndex)?.title)
            }
            "RESUME_MUSIC" -> {
                resume()
                executedActionIds.add(proposal.id)
                MusicActionResult(proposal.id, "completed", queue.getOrNull(currentIndex)?.title)
            }
            "STOP_MUSIC" -> {
                stop()
                executedActionIds.add(proposal.id)
                MusicActionResult(proposal.id, "completed")
            }
            "NEXT_TRACK" -> {
                val track = next()
                if (track != null) {
                    executedActionIds.add(proposal.id)
                    MusicActionResult(proposal.id, "completed", track.title, track.artist)
                } else {
                    MusicActionResult(proposal.id, "failed", errorCode = "no_next_track", errorMessage = "No next song.")
                }
            }
            "PREVIOUS_TRACK" -> {
                val track = previous()
                if (track != null) {
                    executedActionIds.add(proposal.id)
                    MusicActionResult(proposal.id, "completed", track.title, track.artist)
                } else {
                    MusicActionResult(proposal.id, "failed", errorCode = "no_previous_track", errorMessage = "No previous song.")
                }
            }
            "ADJUST_VOLUME" -> {
                val dir = if (proposal.volumeDirection == "down") {
                    AudioManager.ADJUST_LOWER
                } else {
                    AudioManager.ADJUST_RAISE
                }
                audioManager.adjustStreamVolume(AudioManager.STREAM_MUSIC, dir, 0)
                executedActionIds.add(proposal.id)
                MusicActionResult(proposal.id, "completed")
            }
            else -> MusicActionResult(
                actionId = proposal.id,
                status = "awaiting_clarification",
                errorCode = "unknown_music_request",
                errorMessage = "Please clarify which song to play."
            )
        }
    }

    fun togglePlayPause() {
        val player = exoPlayer ?: return
        if (player.isPlaying) pause() else resume()
    }

    fun pause() {
        exoPlayer?.pause()
        updateState(isPlaying = false)
    }

    fun resume() {
        if (queue.isEmpty()) return
        if (requestFocus()) {
            exoPlayer?.play()
            updateState(isPlaying = true)
        }
    }

    fun stop() {
        exoPlayer?.stop()
        abandonFocus()
        updateState(isPlaying = false)
    }

    fun next(): MusicTrack? {
        if (queue.isEmpty()) return null
        val target = (currentIndex + 1).coerceAtMost(queue.size - 1)
        return if (target != currentIndex) playAtIndex(target) else null
    }

    fun previous(): MusicTrack? {
        if (queue.isEmpty()) return null
        val target = (currentIndex - 1).coerceAtLeast(0)
        return if (target != currentIndex) playAtIndex(target) else null
    }

    fun release() {
        abandonFocus()
        exoPlayer?.release()
        exoPlayer = null
    }
}

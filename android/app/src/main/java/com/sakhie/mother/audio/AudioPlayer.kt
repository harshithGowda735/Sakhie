package com.sakhie.mother.audio

import android.content.Context
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioManager
import android.media.MediaPlayer
import android.os.Build
import com.sakhie.mother.data.model.SakhieError
import java.io.File
import java.util.concurrent.atomic.AtomicBoolean

class AudioPlayer(private val context: Context) : VoicePlayer {
    private val audioManager = context.getSystemService(Context.AUDIO_SERVICE) as AudioManager
    private val lock = Any()
    private var player: MediaPlayer? = null
    private var tempFile: File? = null
    private var focusRequest: AudioFocusRequest? = null
    private var activeCallbackFired = AtomicBoolean(false)
    private var activeOnInterrupted: (() -> Unit)? = null

    private val focusChangeListener = AudioManager.OnAudioFocusChangeListener { change ->
        when (change) {
            AudioManager.AUDIOFOCUS_LOSS,
            AudioManager.AUDIOFOCUS_LOSS_TRANSIENT,
            AudioManager.AUDIOFOCUS_LOSS_TRANSIENT_CAN_DUCK -> {
                val notifyInterrupted = activeOnInterrupted
                val shouldNotify = activeCallbackFired.compareAndSet(false, true)
                stop()
                if (shouldNotify) {
                    notifyInterrupted?.invoke()
                }
            }
        }
    }

    override fun playBytes(
        audioBytes: ByteArray,
        extension: String,
        onCompleted: () -> Unit,
        onInterrupted: () -> Unit,
        onError: (SakhieError) -> Unit
    ) {
        stop()
        if (audioBytes.isEmpty()) {
            onError(SakhieError(SakhieError.ErrorKind.PLAYBACK_FAILED, "Empty audio payload"))
            return
        }

        if (!requestFocus()) {
            onInterrupted()
            return
        }

        val callbackFired = AtomicBoolean(false)
        synchronized(lock) {
            activeCallbackFired = callbackFired
            activeOnInterrupted = onInterrupted
        }

        val outFile = try {
            File.createTempFile("sakhie_play_", ".$extension", context.cacheDir).apply {
                writeBytes(audioBytes)
            }
        } catch (_: Exception) {
            abandonFocus()
            if (callbackFired.compareAndSet(false, true)) {
                onError(SakhieError(SakhieError.ErrorKind.PLAYBACK_FAILED, "Could not cache audio"))
            }
            return
        }

        synchronized(lock) {
            tempFile = outFile
        }

        try {
            val mp = MediaPlayer().apply {
                setAudioAttributes(
                    AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_MEDIA)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                        .build()
                )
                setDataSource(outFile.absolutePath)
                setOnCompletionListener {
                    val shouldNotify = callbackFired.compareAndSet(false, true)
                    stop()
                    if (shouldNotify) onCompleted()
                }
                setOnErrorListener { _, _, _ ->
                    val shouldNotify = callbackFired.compareAndSet(false, true)
                    stop()
                    if (shouldNotify) {
                        onError(
                            SakhieError(SakhieError.ErrorKind.PLAYBACK_FAILED, "MediaPlayer error")
                        )
                    }
                    true
                }
                setOnPreparedListener { start() }
                prepareAsync()
            }
            synchronized(lock) {
                player = mp
            }
        } catch (_: Exception) {
            stop()
            if (callbackFired.compareAndSet(false, true)) {
                onError(SakhieError(SakhieError.ErrorKind.PLAYBACK_FAILED, "Playback failed"))
            }
        }
    }

    override fun stop() {
        val mpToRelease: MediaPlayer?
        val fileToDelete: File?
        synchronized(lock) {
            activeCallbackFired.set(true)
            activeOnInterrupted = null
            mpToRelease = player
            player = null
            fileToDelete = tempFile
            tempFile = null
        }

        try {
            if (mpToRelease?.isPlaying == true) mpToRelease.stop()
        } catch (_: Exception) {
        } finally {
            mpToRelease?.release()
        }

        fileToDelete?.let {
            if (it.exists()) it.delete()
        }
        abandonFocus()
    }

    private fun requestFocus(): Boolean {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val req = AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT)
                .setAudioAttributes(
                    AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_MEDIA)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                        .build()
                )
                .setOnAudioFocusChangeListener(focusChangeListener)
                .build()
            focusRequest = req
            audioManager.requestAudioFocus(req) == AudioManager.AUDIOFOCUS_REQUEST_GRANTED
        } else {
            @Suppress("DEPRECATION")
            audioManager.requestAudioFocus(
                focusChangeListener,
                AudioManager.STREAM_MUSIC,
                AudioManager.AUDIOFOCUS_GAIN_TRANSIENT
            ) == AudioManager.AUDIOFOCUS_REQUEST_GRANTED
        }
    }

    private fun abandonFocus() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            focusRequest?.let { audioManager.abandonAudioFocusRequest(it) }
            focusRequest = null
        } else {
            @Suppress("DEPRECATION")
            audioManager.abandonAudioFocus(focusChangeListener)
        }
    }
}

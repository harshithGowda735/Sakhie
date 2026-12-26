package com.sakhie.mother.audio

import android.content.Context
import android.media.AudioAttributes
import android.media.MediaPlayer
import com.sakhie.mother.data.model.SakhieError
import java.io.File

class AudioPlayer(private val context: Context) {
    private var player: MediaPlayer? = null
    private var tempFile: File? = null

    fun playBytes(
        audioBytes: ByteArray,
        extension: String = "wav",
        onCompleted: () -> Unit,
        onError: (SakhieError) -> Unit
    ) {
        stop()
        if (audioBytes.isEmpty()) {
            onError(SakhieError(SakhieError.ErrorKind.PLAYBACK_FAILED, "Empty audio payload"))
            return
        }

        val outFile = try {
            File.createTempFile("sakhie_play_", ".$extension", context.cacheDir).apply {
                writeBytes(audioBytes)
            }
        } catch (e: Exception) {
            onError(SakhieError(SakhieError.ErrorKind.PLAYBACK_FAILED, "Could not cache audio"))
            return
        }
        tempFile = outFile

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
                    stop()
                    onCompleted()
                }
                setOnErrorListener { _, _, _ ->
                    stop()
                    onError(
                        SakhieError(SakhieError.ErrorKind.PLAYBACK_FAILED, "MediaPlayer error")
                    )
                    true
                }
                prepareAsync()
                setOnPreparedListener { start() }
            }
            player = mp
        } catch (e: Exception) {
            stop()
            onError(SakhieError(SakhieError.ErrorKind.PLAYBACK_FAILED, "Playback failed"))
        }
    }

    fun stop() {
        val mp = player
        player = null
        try {
            if (mp?.isPlaying == true) mp.stop()
        } catch (_: Exception) {
        } finally {
            mp?.release()
        }
        tempFile?.let {
            if (it.exists()) it.delete()
        }
        tempFile = null
    }
}

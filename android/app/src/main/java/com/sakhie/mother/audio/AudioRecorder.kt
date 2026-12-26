package com.sakhie.mother.audio

import android.annotation.SuppressLint
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import com.sakhie.mother.data.model.SakhieError
import java.io.ByteArrayOutputStream
import java.util.concurrent.atomic.AtomicBoolean

class AudioRecorder {
    private val isRecording = AtomicBoolean(false)
    private var recorder: AudioRecord? = null
    private var workerThread: Thread? = null
    private val bufferStream = ByteArrayOutputStream()

    @SuppressLint("MissingPermission")
    fun start(onMaxDurationReached: () -> Unit = {}) {
        if (isRecording.get()) return

        val sampleRate = WavEncoder.SAMPLE_RATE
        val minBuf = AudioRecord.getMinBufferSize(
            sampleRate,
            AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT
        )
        if (minBuf <= 0) {
            throw SakhieError(
                SakhieError.ErrorKind.RECORDING_FAILED,
                "AudioRecord buffer unavailable"
            )
        }

        val ar = try {
            AudioRecord(
                MediaRecorder.AudioSource.MIC,
                sampleRate,
                AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_16BIT,
                minBuf * 2
            )
        } catch (e: SecurityException) {
            throw SakhieError(
                SakhieError.ErrorKind.MIC_PERMISSION,
                "Microphone permission denied"
            )
        }

        if (ar.state != AudioRecord.STATE_INITIALIZED) {
            ar.release()
            throw SakhieError(
                SakhieError.ErrorKind.RECORDING_FAILED,
                "AudioRecord failed to initialize"
            )
        }

        synchronized(bufferStream) { bufferStream.reset() }
        recorder = ar
        isRecording.set(true)
        ar.startRecording()

        val maxBytes = sampleRate * 2 * MAX_SECONDS
        workerThread = Thread {
            val chunk = ByteArray(minBuf)
            var total = 0
            while (isRecording.get()) {
                val read = ar.read(chunk, 0, chunk.size)
                if (read > 0) {
                    synchronized(bufferStream) {
                        bufferStream.write(chunk, 0, read)
                    }
                    total += read
                    if (total >= maxBytes) {
                        isRecording.set(false)
                        onMaxDurationReached()
                        break
                    }
                }
            }
        }.apply {
            name = "sakhie-audio-recorder"
            start()
        }
    }

    fun stop(): ByteArray {
        if (!isRecording.getAndSet(false) && recorder == null) {
            return ByteArray(0)
        }
        try {
            workerThread?.join(1000)
        } catch (_: InterruptedException) {
        }
        workerThread = null

        val ar = recorder
        recorder = null
        try {
            ar?.stop()
        } catch (_: Exception) {
        } finally {
            ar?.release()
        }

        val pcm = synchronized(bufferStream) {
            val bytes = bufferStream.toByteArray()
            bufferStream.reset()
            bytes
        }
        if (pcm.isEmpty()) {
            throw SakhieError(
                SakhieError.ErrorKind.INVALID_AUDIO,
                "Empty audio recording"
            )
        }
        return WavEncoder.pcm16ToWav(pcm)
    }

    fun cancel() {
        isRecording.set(false)
        try {
            workerThread?.join(500)
        } catch (_: InterruptedException) {
        }
        workerThread = null
        val ar = recorder
        recorder = null
        try {
            ar?.stop()
        } catch (_: Exception) {
        } finally {
            ar?.release()
        }
        synchronized(bufferStream) { bufferStream.reset() }
    }

    companion object {
        // Stay safely below Sarvam's 30-second REST duration limit.
        const val MAX_SECONDS = 28
    }
}

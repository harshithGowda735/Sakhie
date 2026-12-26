package com.sakhie.mother.audio

import android.annotation.SuppressLint
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import com.sakhie.mother.data.model.SakhieError
import java.io.ByteArrayOutputStream
import java.util.concurrent.atomic.AtomicBoolean

class AudioRecorder : VoiceRecorder {
    private val isRecording = AtomicBoolean(false)
    private val lock = Any()
    private var recorder: AudioRecord? = null
    private var workerThread: Thread? = null
    private val bufferStream = ByteArrayOutputStream()

    @SuppressLint("MissingPermission")
    override fun start(onMaxDurationReached: () -> Unit) {
        synchronized(lock) {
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
            } catch (_: SecurityException) {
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
            try {
                ar.startRecording()
            } catch (e: IllegalStateException) {
                isRecording.set(false)
                recorder = null
                ar.release()
                throw SakhieError(
                    SakhieError.ErrorKind.RECORDING_FAILED,
                    e.message ?: "Failed to start recording"
                )
            }

            val maxBytes = sampleRate * 2 * MAX_SECONDS
            val maxFired = AtomicBoolean(false)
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
                            if (isRecording.compareAndSet(true, false) && maxFired.compareAndSet(false, true)) {
                                onMaxDurationReached()
                            }
                            break
                        }
                    } else if (read < 0) {
                        // Hardware error or interrupted by incoming call.
                        isRecording.set(false)
                        break
                    }
                }
            }.apply {
                name = "sakhie-audio-recorder"
                start()
            }
        }
    }

    override fun stop(): ByteArray {
        val threadToJoin: Thread?
        val arToRelease: AudioRecord?
        synchronized(lock) {
            isRecording.set(false)
            threadToJoin = workerThread
            workerThread = null
            arToRelease = recorder
            recorder = null
        }

        try {
            threadToJoin?.join(1000)
        } catch (_: InterruptedException) {
        }

        try {
            arToRelease?.stop()
        } catch (_: Exception) {
        } finally {
            arToRelease?.release()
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
        val duration = WavEncoder.durationSeconds(pcm.size)
        if (duration < MIN_DURATION_SECONDS) {
            throw SakhieError(
                SakhieError.ErrorKind.INVALID_AUDIO,
                "Recording too short (${"%.2f".format(duration)}s)"
            )
        }
        return WavEncoder.pcm16ToWav(pcm)
    }

    override fun cancel() {
        val threadToJoin: Thread?
        val arToRelease: AudioRecord?
        synchronized(lock) {
            isRecording.set(false)
            threadToJoin = workerThread
            workerThread = null
            arToRelease = recorder
            recorder = null
        }
        try {
            threadToJoin?.join(500)
        } catch (_: InterruptedException) {
        }
        try {
            arToRelease?.stop()
        } catch (_: Exception) {
        } finally {
            arToRelease?.release()
        }
        synchronized(bufferStream) { bufferStream.reset() }
    }

    companion object {
        // Stay safely below Sarvam's 30-second REST duration limit.
        const val MAX_SECONDS = 28
        const val MIN_DURATION_SECONDS = 0.35
    }
}

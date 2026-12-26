package com.sakhie.mother.audio

import com.sakhie.mother.data.model.SakhieError

interface VoiceRecorder {
    fun start(onMaxDurationReached: () -> Unit = {})
    fun stop(): ByteArray
    fun cancel()
}

interface VoicePlayer {
    fun playBytes(
        audioBytes: ByteArray,
        extension: String = "wav",
        onCompleted: () -> Unit,
        onInterrupted: () -> Unit = {},
        onError: (SakhieError) -> Unit
    )
    fun stop()
}

package com.sakhie.mother

import com.sakhie.mother.audio.WavEncoder
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.nio.ByteBuffer
import java.nio.ByteOrder

class WavEncoderTest {
    @Test
    fun `pcm16ToWav writes valid RIFF WAVE header and preserves payload`() {
        val pcm = ByteArray(32000) { (it % 127).toByte() } // 1s @ 16kHz mono 16-bit
        val wav = WavEncoder.pcm16ToWav(pcm, sampleRate = 16000)

        assertEquals(44 + pcm.size, wav.size)
        assertEquals("RIFF", String(wav, 0, 4, Charsets.US_ASCII))
        assertEquals("WAVE", String(wav, 8, 4, Charsets.US_ASCII))
        assertEquals("fmt ", String(wav, 12, 4, Charsets.US_ASCII))
        assertEquals("data", String(wav, 36, 4, Charsets.US_ASCII))

        val buf = ByteBuffer.wrap(wav).order(ByteOrder.LITTLE_ENDIAN)
        assertEquals(36 + pcm.size, buf.getInt(4))
        assertEquals(16000, buf.getInt(24))
        assertEquals(pcm.size, buf.getInt(40))
        assertTrue(wav.copyOfRange(44, wav.size).contentEquals(pcm))
    }

    @Test
    fun `durationSeconds calculates accurately`() {
        assertEquals(1.0, WavEncoder.durationSeconds(32000, 16000), 0.001)
        assertEquals(2.5, WavEncoder.durationSeconds(80000, 16000), 0.001)
    }
}

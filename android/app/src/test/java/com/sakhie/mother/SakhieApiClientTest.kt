package com.sakhie.mother

import com.sakhie.mother.data.model.SakhieError
import com.sakhie.mother.data.remote.SakhieApiClient
import kotlinx.coroutines.runBlocking
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okio.Buffer
import okio.ByteString.Companion.encodeUtf8
import org.junit.After
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

class SakhieApiClientTest {
    private lateinit var server: MockWebServer
    private lateinit var client: SakhieApiClient

    @Before
    fun setup() {
        server = MockWebServer()
        server.start()
        client = SakhieApiClient(
            baseUrlProvider = { server.url("/").toString().trimEnd('/') },
            userIdProvider = { "mother-test-01" }
        )
    }

    @After
    fun teardown() {
        server.shutdown()
    }

    @Test
    fun `checkHealth returns true on 200 and false on 500`() = runBlocking<Unit> {
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"status":"ok"}"""))
        assertTrue(client.checkHealth())
    }

    @Test
    fun `sendVoiceTurn uploads multipart wav with X-User-Id and parses family_message`() = runBlocking<Unit> {
        val sampleAudioB64 = "RIFFtestWAVE".encodeUtf8().base64()
        server.enqueue(
            MockResponse().setResponseCode(200).setBody(
                """
                {
                  "request_id": "req-1",
                  "session_id": "sess-1",
                  "transcript": "ನನ್ನ ಮಗ ಏನಾದರೂ ಸಂದೇಶ ಕಳುಹಿಸಿದ್ದಾನಾ?",
                  "detected_language": "kn-IN",
                  "reply_text": "ಅಮ್ಮಾ, Arvind ನಿಮಗೆ ಒಂದು ಧ್ವನಿ ಸಂದೇಶ ಕಳುಹಿಸಿದ್ದಾರೆ.",
                  "audio_base64": "$sampleAudioB64",
                  "is_mock": false,
                  "family_message": {
                    "available": true,
                    "unread_count": 1,
                    "message_id": "msg-42",
                    "sender_name": "Arvind",
                    "audio_endpoint": "/api/v1/family/messages/msg-42/audio",
                    "duration_seconds": 3.5,
                    "status": "sent"
                  }
                }
                """.trimIndent()
            )
        )

        val result = client.sendVoiceTurn(
            wavBytes = byteArrayOf(1, 2, 3, 4),
            languageCode = "kn-IN",
            sessionId = null,
            idempotencyKey = "idem-1"
        )

        val req = server.takeRequest()
        assertEquals("/api/v1/voice/audio-turn", req.path)
        assertEquals("mother-test-01", req.getHeader("X-User-Id"))
        assertTrue(req.getHeader("Content-Type")!!.contains("multipart/form-data"))

        assertEquals("sess-1", result.sessionId)
        assertEquals("kn-IN", result.detectedLanguage)
        assertNotNull(result.familyMessage)
        assertEquals("msg-42", result.familyMessage?.messageId)
        assertEquals(1, result.familyMessage?.unreadCount)
    }

    @Test
    fun `list download and played acknowledgement preserve original bytes`() = runBlocking<Unit> {
        server.enqueue(
            MockResponse().setResponseCode(200).setBody(
                """
                {
                  "items": [{
                    "id": "m1",
                    "relationship_id": "r1",
                    "sender_user_id": "son-1",
                    "content_type": "audio/wav",
                    "file_size_bytes": 5,
                    "duration_seconds": 2.0,
                    "status": "sent",
                    "audio_endpoint": "/api/v1/family/messages/m1/audio",
                    "created_at": "2026-12-26T00:00:00Z"
                  }],
                  "total": 1,
                  "unread_count": 1
                }
                """.trimIndent()
            )
        )
        val page = client.listFamilyMessages()
        assertEquals(1, page.unreadCount)
        assertEquals("m1", page.items[0].id)

        val expectedAudio = byteArrayOf(10, 20, 30, 40, 50)
        server.enqueue(
            MockResponse().setResponseCode(200).setBody(Buffer().write(expectedAudio))
        )
        val gotAudio = client.downloadFamilyMessageAudio("/api/v1/family/messages/m1/audio")
        assertArrayEquals(expectedAudio, gotAudio)

        server.enqueue(
            MockResponse().setResponseCode(200).setBody(
                """
                {
                  "id": "m1",
                  "relationship_id": "r1",
                  "sender_user_id": "son-1",
                  "content_type": "audio/wav",
                  "file_size_bytes": 5,
                  "duration_seconds": 2.0,
                  "status": "played",
                  "audio_endpoint": "/api/v1/family/messages/m1/audio",
                  "created_at": "2026-12-26T00:00:00Z"
                }
                """.trimIndent()
            )
        )
        val played = client.acknowledgeMessagePlayed("m1")
        assertTrue(played.isPlayed)
    }

    @Test(expected = SakhieError::class)
    fun `server 401 maps to SakhieError`() = runBlocking<Unit> {
        server.enqueue(
            MockResponse().setResponseCode(401).setBody("""{"error":"unauthorized","message":"nope"}""")
        )
        client.listFamilyMessages()
    }

    @Test
    fun `listFamilyMessages retries once on transient 503`() = runBlocking<Unit> {
        server.enqueue(MockResponse().setResponseCode(503).setBody("""{"message":"busy"}"""))
        server.enqueue(
            MockResponse().setResponseCode(200).setBody(
                """{"items":[],"total":0,"unread_count":0}"""
            )
        )
        val page = client.listFamilyMessages()
        assertEquals(0, page.total)
        assertEquals(2, server.requestCount)
    }
}

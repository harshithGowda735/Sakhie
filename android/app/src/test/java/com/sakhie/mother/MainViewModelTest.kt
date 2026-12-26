package com.sakhie.mother

import com.sakhie.mother.audio.VoicePlayer
import com.sakhie.mother.audio.VoiceRecorder
import com.sakhie.mother.data.local.LanguagePreferences
import com.sakhie.mother.data.model.FamilyMessageItem
import com.sakhie.mother.data.model.SakhieError
import com.sakhie.mother.data.model.SupportedLanguage
import com.sakhie.mother.data.model.VoiceStatus
import com.sakhie.mother.data.remote.SakhieApiClient
import com.sakhie.mother.data.repository.SakhieRepository
import com.sakhie.mother.ui.viewmodel.MainViewModel
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okio.Buffer
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Before
import org.junit.Test

@OptIn(ExperimentalCoroutinesApi::class)
class MainViewModelTest {
    private val dispatcher = StandardTestDispatcher()
    private lateinit var server: MockWebServer
    private lateinit var fakePrefs: FakePrefs
    private lateinit var fakeRecorder: FakeRecorder
    private lateinit var fakePlayer: FakePlayer

    @Before
    fun setup() {
        Dispatchers.setMain(dispatcher)
        server = MockWebServer()
        server.start()
        fakePrefs = FakePrefs()
        fakeRecorder = FakeRecorder()
        fakePlayer = FakePlayer()
    }

    @After
    fun teardown() {
        server.shutdown()
        Dispatchers.resetMain()
    }

    private fun createVm(): MainViewModel {
        val api = SakhieApiClient(
            baseUrlProvider = { server.url("/").toString().trimEnd('/') },
            userIdProvider = { "mother-vm-1" }
        )
        return MainViewModel(SakhieRepository(api), fakePrefs, fakeRecorder, fakePlayer)
    }

    private fun enqueueEmptyMessages() {
        server.enqueue(
            MockResponse().setResponseCode(200).setBody("""{"items":[],"total":0,"unread_count":0}""")
        )
    }

    private fun sampleItem() = FamilyMessageItem(
        id = "msg-1",
        relationshipId = "rel-1",
        senderUserId = "son-1",
        contentType = "audio/wav",
        fileSizeBytes = 10,
        durationSeconds = 2.0,
        status = "delivered",
        audioEndpoint = "/api/v1/family/messages/msg-1/audio",
        createdAt = "2026-12-26T00:00:00Z"
    )

    @Test
    fun `rapid double tap debounces and prevents duplicate recording`() = runTest {
        enqueueEmptyMessages()
        val vm = createVm()
        advanceUntilIdle()

        vm.onTalkButtonTapped(nowMs = 1000L)
        vm.onTalkButtonTapped(nowMs = 1100L) // debounced
        assertEquals(VoiceStatus.RECORDING, vm.uiState.value.voiceStatus)
        assertEquals(1, fakeRecorder.startCount)
    }

    @Test
    fun `backgrounding while recording cancels recorder and shows INTERRUPTED`() = runTest {
        enqueueEmptyMessages()
        val vm = createVm()
        advanceUntilIdle()

        vm.onTalkButtonTapped(nowMs = 1000L)
        assertEquals(VoiceStatus.RECORDING, vm.uiState.value.voiceStatus)

        vm.onAppBackgrounded()
        assertEquals(VoiceStatus.INTERRUPTED, vm.uiState.value.voiceStatus)
        assertEquals(1, fakeRecorder.cancelCount)
        assertEquals(2, fakePlayer.stopCount) // once on startRecording, once on background
    }

    @Test
    fun `interrupted or failed message playback does NOT mark message played`() = runTest {
        enqueueEmptyMessages()
        val vm = createVm()
        advanceUntilIdle()

        // Download audio bytes (runs on Dispatchers.IO via MockWebServer)
        server.enqueue(MockResponse().setResponseCode(200).setBody(Buffer().write(byteArrayOf(1, 2, 3))))
        vm.onPlayMessageClicked(sampleItem())
        val deadline = System.currentTimeMillis() + 3000L
        while (vm.uiState.value.playingMessageId == null && System.currentTimeMillis() < deadline) {
            Thread.sleep(20)
            advanceUntilIdle()
        }
        assertEquals("msg-1", vm.uiState.value.playingMessageId)
        assertEquals(2, server.requestCount) // init list + audio download

        val requestsBeforeInterrupt = server.requestCount
        fakePlayer.triggerInterrupted()
        advanceUntilIdle()

        assertEquals(VoiceStatus.INTERRUPTED, vm.uiState.value.voiceStatus)
        assertNull(vm.uiState.value.playingMessageId)
        // Crucial: NO /played POST request was sent on interruption
        assertEquals(requestsBeforeInterrupt, server.requestCount)
    }

    @Test
    fun `language selection persists in preferences`() = runTest {
        enqueueEmptyMessages()
        val vm = createVm()
        advanceUntilIdle()

        vm.selectLanguage(SupportedLanguage.HINDI)
        assertEquals(SupportedLanguage.HINDI, fakePrefs.selectedLanguage)
        assertEquals(SupportedLanguage.HINDI, vm.uiState.value.selectedLanguage)
    }

    private class FakePrefs : LanguagePreferences {
        override var selectedLanguage: SupportedLanguage = SupportedLanguage.KANNADA
    }

    private class FakeRecorder : VoiceRecorder {
        var startCount = 0
        var cancelCount = 0
        override fun start(onMaxDurationReached: () -> Unit) {
            startCount++
        }
        override fun stop(): ByteArray = ByteArray(16000)
        override fun cancel() {
            cancelCount++
        }
    }

    private class FakePlayer : VoicePlayer {
        var stopCount = 0
        private var lastInterrupted: (() -> Unit)? = null
        override fun playBytes(
            audioBytes: ByteArray,
            extension: String,
            onCompleted: () -> Unit,
            onInterrupted: () -> Unit,
            onError: (SakhieError) -> Unit
        ) {
            lastInterrupted = onInterrupted
        }
        override fun stop() {
            stopCount++
        }
        fun triggerInterrupted() {
            lastInterrupted?.invoke()
        }
    }
}

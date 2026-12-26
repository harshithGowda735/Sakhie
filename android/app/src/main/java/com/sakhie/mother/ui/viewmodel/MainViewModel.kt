package com.sakhie.mother.ui.viewmodel

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.sakhie.mother.audio.VoicePlayer
import com.sakhie.mother.audio.VoiceRecorder
import com.sakhie.mother.core.AppStrings
import com.sakhie.mother.data.local.LanguagePreferences
import com.sakhie.mother.data.local.PreferencesStore
import com.sakhie.mother.data.model.FamilyMessageItem
import com.sakhie.mother.data.model.SakhieError
import com.sakhie.mother.data.model.SupportedLanguage
import com.sakhie.mother.data.model.VoiceStatus
import com.sakhie.mother.data.repository.SakhieRepository
import com.sakhie.mother.music.MusicActionProposal
import com.sakhie.mother.music.MusicActionResult
import com.sakhie.mother.ui.navigation.Screen
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class MainUiState(
    val currentScreen: Screen = Screen.HOME,
    val selectedLanguage: SupportedLanguage = SupportedLanguage.KANNADA,
    val voiceStatus: VoiceStatus = VoiceStatus.IDLE,
    val lastTranscript: String? = null,
    val lastReply: String? = null,
    val isMockResponse: Boolean = false,
    val errorMessage: String? = null,
    val needsMicPermission: Boolean = false,
    val messages: List<FamilyMessageItem> = emptyList(),
    val unreadCount: Int = 0,
    val isLoadingMessages: Boolean = false,
    val messagesError: String? = null,
    val downloadingMessageId: String? = null,
    val playingMessageId: String? = null,
    val pendingMusicAction: MusicActionProposal? = null
)

class MainViewModel(
    private val repository: SakhieRepository,
    private val preferencesStore: LanguagePreferences,
    private val audioRecorder: VoiceRecorder,
    private val audioPlayer: VoicePlayer
) : ViewModel() {

    private val _uiState = MutableStateFlow(
        MainUiState(selectedLanguage = preferencesStore.selectedLanguage)
    )
    val uiState: StateFlow<MainUiState> = _uiState.asStateFlow()

    private var activeSessionId: String? = null
    private var lastTapMs: Long = 0L
    private var requestGeneration: Long = 0L
    private var activeTurnJob: Job? = null
    private var activeDownloadJob: Job? = null

    init {
        refreshMessages()
    }

    fun navigateTo(screen: Screen) {
        if (screen != Screen.HOME && _uiState.value.voiceStatus == VoiceStatus.RECORDING) {
            cancelRecording()
        }
        _uiState.update { it.copy(currentScreen = screen, errorMessage = null) }
        if (screen == Screen.MESSAGES) {
            refreshMessages()
        }
    }

    fun selectLanguage(language: SupportedLanguage) {
        preferencesStore.selectedLanguage = language
        _uiState.update { it.copy(selectedLanguage = language, errorMessage = null) }
    }

    fun onMusicActionHandled(result: MusicActionResult) {
        _uiState.update { it.copy(pendingMusicAction = null) }
        viewModelScope.launch {
            repository.ackMusicAction(result)
        }
    }

    fun onPermissionDenied() {
        _uiState.update {
            it.copy(
                needsMicPermission = true,
                voiceStatus = VoiceStatus.ERROR,
                errorMessage = AppStrings.forLanguage(it.selectedLanguage).permissionBody
            )
        }
    }

    fun clearPermissionBanner() {
        _uiState.update {
            it.copy(
                needsMicPermission = false,
                voiceStatus = if (it.voiceStatus == VoiceStatus.ERROR) VoiceStatus.IDLE else it.voiceStatus,
                errorMessage = null
            )
        }
    }

    fun onTalkButtonTapped(nowMs: Long = System.currentTimeMillis()) {
        // Debounce accidental rapid taps by elderly users.
        if (nowMs - lastTapMs < 450L) return
        lastTapMs = nowMs

        when (_uiState.value.voiceStatus) {
            VoiceStatus.IDLE, VoiceStatus.INTERRUPTED, VoiceStatus.ERROR -> startRecording()
            VoiceStatus.RECORDING -> stopRecordingAndSend()
            VoiceStatus.PLAYING -> stopAllPlayback()
            VoiceStatus.PROCESSING -> Unit
        }
    }

    private fun startRecording() {
        invalidateInFlightWork()
        audioPlayer.stop()
        _uiState.update {
            it.copy(
                playingMessageId = null,
                downloadingMessageId = null,
                errorMessage = null,
                needsMicPermission = false
            )
        }
        try {
            audioRecorder.start(
                onMaxDurationReached = {
                    viewModelScope.launch {
                        if (_uiState.value.voiceStatus == VoiceStatus.RECORDING) {
                            stopRecordingAndSend()
                        }
                    }
                }
            )
            _uiState.update { it.copy(voiceStatus = VoiceStatus.RECORDING) }
        } catch (e: SakhieError) {
            val lang = _uiState.value.selectedLanguage
            _uiState.update {
                it.copy(
                    voiceStatus = VoiceStatus.ERROR,
                    needsMicPermission = e.kind == SakhieError.ErrorKind.MIC_PERMISSION,
                    errorMessage = AppStrings.messageForError(e.kind, lang)
                )
            }
        }
    }

    private fun stopRecordingAndSend() {
        val wavBytes = try {
            audioRecorder.stop()
        } catch (e: SakhieError) {
            val lang = _uiState.value.selectedLanguage
            _uiState.update {
                it.copy(
                    voiceStatus = VoiceStatus.ERROR,
                    errorMessage = AppStrings.messageForError(e.kind, lang)
                )
            }
            return
        }

        val myGen = ++requestGeneration
        _uiState.update { it.copy(voiceStatus = VoiceStatus.PROCESSING, errorMessage = null) }
        val lang = _uiState.value.selectedLanguage

        activeTurnJob = viewModelScope.launch {
            try {
                val result = repository.sendVoiceTurn(
                    wavBytes = wavBytes,
                    language = lang,
                    sessionId = activeSessionId
                )
                // Suppress stale responses if user cancelled/backgrounded/started a new turn.
                if (myGen != requestGeneration) return@launch

                activeSessionId = result.sessionId
                _uiState.update {
                    it.copy(
                        lastTranscript = result.transcript,
                        lastReply = result.replyText,
                        isMockResponse = result.isMock,
                        unreadCount = result.familyMessage?.unreadCount ?: it.unreadCount,
                        voiceStatus = VoiceStatus.PLAYING
                    )
                }

                val pendingSonMsg = result.familyMessage?.takeIf {
                    it.available && !it.messageId.isNullOrBlank() && !it.audioEndpoint.isNullOrBlank()
                }

                audioPlayer.playBytes(
                    audioBytes = result.audioBytes,
                    extension = "wav",
                    onCompleted = {
                        viewModelScope.launch {
                            if (myGen != requestGeneration) return@launch
                            if (pendingSonMsg != null && pendingSonMsg.messageId != null && pendingSonMsg.audioEndpoint != null) {
                                playFamilyMessageByEndpoint(
                                    messageId = pendingSonMsg.messageId,
                                    audioEndpoint = pendingSonMsg.audioEndpoint,
                                    generation = myGen
                                )
                            } else if (result.musicAction != null) {
                                _uiState.update {
                                    it.copy(
                                        voiceStatus = VoiceStatus.IDLE,
                                        pendingMusicAction = result.musicAction
                                    )
                                }
                            } else {
                                _uiState.update { it.copy(voiceStatus = VoiceStatus.IDLE) }
                            }
                        }
                    },
                    onInterrupted = {
                        viewModelScope.launch {
                            if (myGen != requestGeneration) return@launch
                            _uiState.update { it.copy(voiceStatus = VoiceStatus.INTERRUPTED) }
                        }
                    },
                    onError = { err ->
                        viewModelScope.launch {
                            if (myGen != requestGeneration) return@launch
                            _uiState.update {
                                it.copy(
                                    voiceStatus = VoiceStatus.ERROR,
                                    errorMessage = AppStrings.messageForError(err.kind, lang)
                                )
                            }
                        }
                    }
                )
            } catch (e: SakhieError) {
                if (myGen != requestGeneration) return@launch
                _uiState.update {
                    it.copy(
                        voiceStatus = VoiceStatus.ERROR,
                        errorMessage = AppStrings.messageForError(e.kind, lang)
                    )
                }
            } catch (_: Exception) {
                if (myGen != requestGeneration) return@launch
                _uiState.update {
                    it.copy(
                        voiceStatus = VoiceStatus.ERROR,
                        errorMessage = AppStrings.forLanguage(lang).errorGeneric
                    )
                }
            }
        }
    }

    fun refreshMessages() {
        val lang = _uiState.value.selectedLanguage
        _uiState.update { it.copy(isLoadingMessages = true, messagesError = null) }
        viewModelScope.launch {
            try {
                val page = repository.fetchFamilyMessages(unreadOnly = false)
                _uiState.update {
                    it.copy(
                        messages = page.items,
                        unreadCount = page.unreadCount,
                        isLoadingMessages = false,
                        messagesError = null
                    )
                }
            } catch (e: SakhieError) {
                _uiState.update {
                    it.copy(
                        isLoadingMessages = false,
                        messagesError = AppStrings.messageForError(e.kind, lang)
                    )
                }
            } catch (_: Exception) {
                _uiState.update {
                    it.copy(
                        isLoadingMessages = false,
                        messagesError = AppStrings.forLanguage(lang).errorGeneric
                    )
                }
            }
        }
    }

    fun onPlayMessageClicked(item: FamilyMessageItem) {
        // Prevent duplicate downloads while already fetching this message.
        if (_uiState.value.downloadingMessageId == item.id) return
        if (_uiState.value.playingMessageId == item.id) {
            stopAllPlayback()
            return
        }
        invalidateInFlightWork()
        val myGen = ++requestGeneration
        activeDownloadJob = viewModelScope.launch {
            playFamilyMessageByEndpoint(
                messageId = item.id,
                audioEndpoint = item.audioEndpoint,
                contentType = item.contentType,
                generation = myGen
            )
        }
    }

    private suspend fun playFamilyMessageByEndpoint(
        messageId: String,
        audioEndpoint: String,
        contentType: String = "audio/wav",
        generation: Long
    ) {
        val lang = _uiState.value.selectedLanguage
        cancelRecording()
        audioPlayer.stop()
        _uiState.update {
            it.copy(
                downloadingMessageId = messageId,
                playingMessageId = null,
                voiceStatus = VoiceStatus.PROCESSING,
                errorMessage = null,
                messagesError = null
            )
        }
        try {
            val bytes = repository.fetchFamilyMessageAudio(audioEndpoint)
            if (generation != requestGeneration) return

            _uiState.update {
                it.copy(
                    downloadingMessageId = null,
                    playingMessageId = messageId,
                    voiceStatus = VoiceStatus.PLAYING
                )
            }
            val ext = extensionForContentType(contentType)
            audioPlayer.playBytes(
                audioBytes = bytes,
                extension = ext,
                onCompleted = {
                    viewModelScope.launch {
                        if (generation != requestGeneration) return@launch
                        // Acknowledge played ONLY after genuine completion of playback.
                        try {
                            repository.markMessagePlayed(messageId)
                        } catch (_: Exception) {
                        }
                        _uiState.update {
                            it.copy(
                                playingMessageId = null,
                                downloadingMessageId = null,
                                voiceStatus = VoiceStatus.IDLE
                            )
                        }
                        refreshMessages()
                    }
                },
                onInterrupted = {
                    viewModelScope.launch {
                        if (generation != requestGeneration) return@launch
                        // Interrupted playback MUST NOT mark the message as played.
                        _uiState.update {
                            it.copy(
                                playingMessageId = null,
                                downloadingMessageId = null,
                                voiceStatus = VoiceStatus.INTERRUPTED
                            )
                        }
                    }
                },
                onError = { err ->
                    viewModelScope.launch {
                        if (generation != requestGeneration) return@launch
                        // Failed playback MUST NOT mark the message as played.
                        _uiState.update {
                            it.copy(
                                playingMessageId = null,
                                downloadingMessageId = null,
                                voiceStatus = VoiceStatus.ERROR,
                                messagesError = AppStrings.messageForError(err.kind, lang),
                                errorMessage = AppStrings.messageForError(err.kind, lang)
                            )
                        }
                    }
                }
            )
        } catch (e: SakhieError) {
            if (generation != requestGeneration) return
            _uiState.update {
                it.copy(
                    playingMessageId = null,
                    downloadingMessageId = null,
                    voiceStatus = VoiceStatus.ERROR,
                    messagesError = AppStrings.messageForError(e.kind, lang),
                    errorMessage = AppStrings.messageForError(e.kind, lang)
                )
            }
        }
    }

    fun stopAllPlayback() {
        invalidateInFlightWork()
        audioPlayer.stop()
        _uiState.update {
            it.copy(
                playingMessageId = null,
                downloadingMessageId = null,
                voiceStatus = if (it.voiceStatus == VoiceStatus.PLAYING || it.voiceStatus == VoiceStatus.PROCESSING) {
                    VoiceStatus.IDLE
                } else {
                    it.voiceStatus
                }
            )
        }
    }

    fun onAppBackgrounded() {
        val wasActive = _uiState.value.voiceStatus in setOf(
            VoiceStatus.RECORDING,
            VoiceStatus.PROCESSING,
            VoiceStatus.PLAYING
        )
        invalidateInFlightWork()
        cancelRecording()
        audioPlayer.stop()
        _uiState.update {
            it.copy(
                playingMessageId = null,
                downloadingMessageId = null,
                voiceStatus = if (wasActive) VoiceStatus.INTERRUPTED else it.voiceStatus
            )
        }
    }

    private fun invalidateInFlightWork() {
        requestGeneration++
        activeTurnJob?.cancel()
        activeTurnJob = null
        activeDownloadJob?.cancel()
        activeDownloadJob = null
    }

    private fun cancelRecording() {
        audioRecorder.cancel()
        if (_uiState.value.voiceStatus == VoiceStatus.RECORDING) {
            _uiState.update { it.copy(voiceStatus = VoiceStatus.IDLE) }
        }
    }

    private fun extensionForContentType(contentType: String): String = when {
        contentType.contains("mpeg") || contentType.contains("mp3") -> "mp3"
        contentType.contains("ogg") -> "ogg"
        contentType.contains("flac") -> "flac"
        contentType.contains("mp4") || contentType.contains("m4a") -> "m4a"
        contentType.contains("webm") -> "webm"
        else -> "wav"
    }

    override fun onCleared() {
        invalidateInFlightWork()
        audioRecorder.cancel()
        audioPlayer.stop()
        super.onCleared()
    }

    class Factory(
        private val repository: SakhieRepository,
        private val preferencesStore: PreferencesStore,
        private val audioRecorder: VoiceRecorder,
        private val audioPlayer: VoicePlayer
    ) : ViewModelProvider.Factory {
        @Suppress("UNCHECKED_CAST")
        override fun <T : ViewModel> create(modelClass: Class<T>): T {
            return MainViewModel(repository, preferencesStore, audioRecorder, audioPlayer) as T
        }
    }
}

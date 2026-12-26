package com.sakhie.mother.ui.viewmodel

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.sakhie.mother.audio.AudioPlayer
import com.sakhie.mother.audio.AudioRecorder
import com.sakhie.mother.core.AppStrings
import com.sakhie.mother.data.local.PreferencesStore
import com.sakhie.mother.data.model.FamilyMessageItem
import com.sakhie.mother.data.model.SakhieError
import com.sakhie.mother.data.model.SupportedLanguage
import com.sakhie.mother.data.model.VoiceStatus
import com.sakhie.mother.data.repository.SakhieRepository
import com.sakhie.mother.ui.navigation.Screen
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
    val playingMessageId: String? = null
)

class MainViewModel(
    private val repository: SakhieRepository,
    private val preferencesStore: PreferencesStore,
    private val audioRecorder: AudioRecorder,
    private val audioPlayer: AudioPlayer
) : ViewModel() {

    private val _uiState = MutableStateFlow(
        MainUiState(selectedLanguage = preferencesStore.selectedLanguage)
    )
    val uiState: StateFlow<MainUiState> = _uiState.asStateFlow()

    private var activeSessionId: String? = null
    private var lastTapMs: Long = 0L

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

    fun onTalkButtonTapped() {
        val now = System.currentTimeMillis()
        // Debounce accidental rapid taps by elderly users.
        if (now - lastTapMs < 450L) return
        lastTapMs = now

        when (_uiState.value.voiceStatus) {
            VoiceStatus.IDLE, VoiceStatus.ERROR -> startRecording()
            VoiceStatus.RECORDING -> stopRecordingAndSend()
            VoiceStatus.PLAYING -> stopAllPlayback()
            VoiceStatus.PROCESSING -> Unit
        }
    }

    private fun startRecording() {
        audioPlayer.stop()
        _uiState.update {
            it.copy(
                playingMessageId = null,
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

        _uiState.update { it.copy(voiceStatus = VoiceStatus.PROCESSING, errorMessage = null) }
        val lang = _uiState.value.selectedLanguage

        viewModelScope.launch {
            try {
                val result = repository.sendVoiceTurn(
                    wavBytes = wavBytes,
                    language = lang,
                    sessionId = activeSessionId
                )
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

                // Play Sakhie's TTS response first. If a genuine son message is available,
                // keep it strictly separate: automatically play the original recording after.
                val pendingSonMsg = result.familyMessage?.takeIf {
                    it.available && !it.messageId.isNullOrBlank() && !it.audioEndpoint.isNullOrBlank()
                }

                audioPlayer.playBytes(
                    audioBytes = result.audioBytes,
                    extension = "wav",
                    onCompleted = {
                        viewModelScope.launch {
                            if (pendingSonMsg != null && pendingSonMsg.messageId != null && pendingSonMsg.audioEndpoint != null) {
                                playFamilyMessageByEndpoint(
                                    messageId = pendingSonMsg.messageId,
                                    audioEndpoint = pendingSonMsg.audioEndpoint
                                )
                            } else {
                                _uiState.update { it.copy(voiceStatus = VoiceStatus.IDLE) }
                            }
                        }
                    },
                    onError = { err ->
                        viewModelScope.launch {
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
                _uiState.update {
                    it.copy(
                        voiceStatus = VoiceStatus.ERROR,
                        errorMessage = AppStrings.messageForError(e.kind, lang)
                    )
                }
            } catch (_: Exception) {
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
        if (_uiState.value.playingMessageId == item.id) {
            stopAllPlayback()
            return
        }
        viewModelScope.launch {
            playFamilyMessageByEndpoint(item.id, item.audioEndpoint, item.contentType)
        }
    }

    private suspend fun playFamilyMessageByEndpoint(
        messageId: String,
        audioEndpoint: String,
        contentType: String = "audio/wav"
    ) {
        val lang = _uiState.value.selectedLanguage
        cancelRecording()
        audioPlayer.stop()
        _uiState.update {
            it.copy(
                playingMessageId = messageId,
                voiceStatus = VoiceStatus.PLAYING,
                errorMessage = null,
                messagesError = null
            )
        }
        try {
            val bytes = repository.fetchFamilyMessageAudio(audioEndpoint)
            val ext = extensionForContentType(contentType)
            audioPlayer.playBytes(
                audioBytes = bytes,
                extension = ext,
                onCompleted = {
                    viewModelScope.launch {
                        // Acknowledge played ONLY after genuine completion of playback.
                        try {
                            repository.markMessagePlayed(messageId)
                        } catch (_: Exception) {
                            // Keep UI responsive; next refresh reconciles state.
                        }
                        _uiState.update {
                            it.copy(
                                playingMessageId = null,
                                voiceStatus = VoiceStatus.IDLE
                            )
                        }
                        refreshMessages()
                    }
                },
                onError = { err ->
                    viewModelScope.launch {
                        _uiState.update {
                            it.copy(
                                playingMessageId = null,
                                voiceStatus = VoiceStatus.ERROR,
                                messagesError = AppStrings.messageForError(err.kind, lang),
                                errorMessage = AppStrings.messageForError(err.kind, lang)
                            )
                        }
                    }
                }
            )
        } catch (e: SakhieError) {
            _uiState.update {
                it.copy(
                    playingMessageId = null,
                    voiceStatus = VoiceStatus.ERROR,
                    messagesError = AppStrings.messageForError(e.kind, lang),
                    errorMessage = AppStrings.messageForError(e.kind, lang)
                )
            }
        }
    }

    fun stopAllPlayback() {
        audioPlayer.stop()
        _uiState.update {
            it.copy(
                playingMessageId = null,
                voiceStatus = if (it.voiceStatus == VoiceStatus.PLAYING) VoiceStatus.IDLE else it.voiceStatus
            )
        }
    }

    fun onAppBackgrounded() {
        cancelRecording()
        stopAllPlayback()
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
        audioRecorder.cancel()
        audioPlayer.stop()
        super.onCleared()
    }

    class Factory(
        private val repository: SakhieRepository,
        private val preferencesStore: PreferencesStore,
        private val audioRecorder: AudioRecorder,
        private val audioPlayer: AudioPlayer
    ) : ViewModelProvider.Factory {
        @Suppress("UNCHECKED_CAST")
        override fun <T : ViewModel> create(modelClass: Class<T>): T {
            return MainViewModel(repository, preferencesStore, audioRecorder, audioPlayer) as T
        }
    }
}

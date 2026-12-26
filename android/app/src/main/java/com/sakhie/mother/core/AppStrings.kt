package com.sakhie.mother.core

import com.sakhie.mother.data.model.SakhieError
import com.sakhie.mother.data.model.SupportedLanguage

data class LocalizedStrings(
    val appTitle: String,
    val greeting: String,
    val tapToTalk: String,
    val listening: String,
    val tapToStop: String,
    val thinking: String,
    val speaking: String,
    val interrupted: String,
    val stopPlayback: String,
    val downloadingAudio: String,
    val secondsUnit: String,
    val navTalk: String,
    val navMessages: String,
    val navLanguage: String,
    val newMessageBannerTitle: (Int) -> String,
    val newMessageBannerAction: String,
    val messagesTitle: String,
    val messagesEmpty: String,
    val messagesRefresh: String,
    val statusNew: String,
    val statusPlayed: String,
    val actionPlay: String,
    val actionReplay: String,
    val actionStop: String,
    val loadingMessages: String,
    val languageTitle: String,
    val languageSubtitle: String,
    val selectedBadge: String,
    val youSaid: String,
    val sakhieReply: String,
    val permissionTitle: String,
    val permissionBody: String,
    val permissionButton: String,
    val mockNotice: String,
    val errorNoInternet: String,
    val errorTimeout: String,
    val errorServer: String,
    val errorRecording: String,
    val errorPlayback: String,
    val errorInvalidAudio: String,
    val errorGeneric: String,
    val retry: String
)

object AppStrings {
    fun forLanguage(language: SupportedLanguage): LocalizedStrings = when (language) {
        SupportedLanguage.KANNADA -> kannada
        SupportedLanguage.HINDI -> hindi
        SupportedLanguage.ENGLISH -> english
    }

    private val kannada = LocalizedStrings(
        appTitle = "ಸಖಿ",
        greeting = "ನಮಸ್ಕಾರ ಅಮ್ಮಾ",
        tapToTalk = "ಮಾತನಾಡಲು ಒತ್ತಿ",
        listening = "ಕೇಳುತ್ತಿದ್ದೇನೆ…",
        tapToStop = "ನಿಲ್ಲಿಸಲು ಒತ್ತಿ",
        thinking = "ಯೋಚಿಸುತ್ತಿದ್ದೇನೆ…",
        speaking = "ಹೇಳುತ್ತಿದ್ದೇನೆ…",
        interrupted = "ನಿಲ್ಲಿಸಲಾಗಿದೆ. ಮತ್ತೆ ಮಾತನಾಡಲು ಒತ್ತಿ.",
        stopPlayback = "ನಿಲ್ಲಿಸಿ",
        downloadingAudio = "ಧ್ವನಿ ತರುತ್ತಿದ್ದೇನೆ…",
        secondsUnit = "ಸೆ.",
        navTalk = "ಮಾತು",
        navMessages = "ಸಂದೇಶಗಳು",
        navLanguage = "ಭಾಷೆ",
        newMessageBannerTitle = { n ->
            if (n == 1) "ನಿಮ್ಮ ಮಗನಿಂದ 1 ಹೊಸ ಧ್ವನಿ ಸಂದೇಶ"
            else "ನಿಮ್ಮ ಮಗನಿಂದ $n ಹೊಸ ಧ್ವನಿ ಸಂದೇಶಗಳು"
        },
        newMessageBannerAction = "ಕೇಳಲು ಒತ್ತಿ",
        messagesTitle = "ಮಗನ ಧ್ವನಿ ಸಂದೇಶಗಳು",
        messagesEmpty = "ಈಗ ಯಾವುದೇ ಹೊಸ ಧ್ವನಿ ಸಂದೇಶಗಳಿಲ್ಲ.",
        messagesRefresh = "ಮತ್ತೆ ನೋಡಿ",
        statusNew = "ಹೊಸದು",
        statusPlayed = "ಕೇಳಾಗಿದೆ",
        actionPlay = "ಕೇಳಿ",
        actionReplay = "ಮತ್ತೆ ಕೇಳಿ",
        actionStop = "ನಿಲ್ಲಿಸಿ",
        loadingMessages = "ಸಂದೇಶಗಳನ್ನು ತರುತ್ತಿದ್ದೇನೆ…",
        languageTitle = "ನಿಮ್ಮ ಭಾಷೆಯನ್ನು ಆಯ್ಕೆ ಮಾಡಿ",
        languageSubtitle = "ಸಖಿ ಇದೇ ಭಾಷೆಯಲ್ಲಿ ಮಾತನಾಡುತ್ತಾಳೆ.",
        selectedBadge = "ಆಯ್ಕೆಯಾಗಿದೆ",
        youSaid = "ನೀವು ಹೇಳಿದ್ದು",
        sakhieReply = "ಸಖಿ",
        permissionTitle = "ಮೈಕ್ರೊಫೋನ್ ಅನುಮತಿ ಬೇಕು",
        permissionBody = "ನಿಮ್ಮ ಧ್ವನಿಯನ್ನು ಕೇಳಲು ದಯವಿಟ್ಟು ಮೈಕ್ರೊಫೋನ್ ಅನುಮತಿ ನೀಡಿ.",
        permissionButton = "ಅನುಮತಿ ನೀಡಿ",
        mockNotice = "ಡೆಮೋ ಮೋಡ್",
        errorNoInternet = "ಇಂಟರ್ನೆಟ್ ಸಂಪರ್ಕವಿಲ್ಲ. ದಯವಿಟ್ಟು ಪರಿಶೀಲಿಸಿ.",
        errorTimeout = "ಉತ್ತರ ಬರಲು ತಡವಾಯಿತು. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
        errorServer = "ಸಖಿಗೆ ಈಗ ಸಂಪರ್ಕಿಸಲು ಆಗಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
        errorRecording = "ಧ್ವನಿ ರೆಕಾರ್ಡ್ ಆಗಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
        errorPlayback = "ಧ್ವನಿ ಕೇಳಿಸಲು ಆಗಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
        errorInvalidAudio = "ಧ್ವನಿ ಸ್ಪಷ್ಟವಾಗಿಲ್ಲ. ಮತ್ತೆ ಮಾತನಾಡಿ.",
        errorGeneric = "ಏನೋ ತೊಂದರೆಯಾಯಿತು. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
        retry = "ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ"
    )

    private val hindi = LocalizedStrings(
        appTitle = "सखी",
        greeting = "नमस्ते अम्मा",
        tapToTalk = "बोलने के लिए दबाएँ",
        listening = "सुन रही हूँ…",
        tapToStop = "रोकने के लिए दबाएँ",
        thinking = "सोच रही हूँ…",
        speaking = "बोल रही हूँ…",
        interrupted = "रुक गया। फिर बोलने के लिए दबाएँ।",
        stopPlayback = "रोकें",
        downloadingAudio = "आवाज़ ला रही हूँ…",
        secondsUnit = "से.",
        navTalk = "बात करें",
        navMessages = "संदेश",
        navLanguage = "भाषा",
        newMessageBannerTitle = { n ->
            if (n == 1) "आपके बेटे का 1 नया वॉइस मैसेज"
            else "आपके बेटे के $n नए वॉइस मैसेज"
        },
        newMessageBannerAction = "सुनने के लिए दबाएँ",
        messagesTitle = "बेटे के वॉइस मैसेज",
        messagesEmpty = "अभी कोई नया वॉइस मैसेज नहीं है।",
        messagesRefresh = "फिर से देखें",
        statusNew = "नया",
        statusPlayed = "सुना हुआ",
        actionPlay = "सुनें",
        actionReplay = "फिर सुनें",
        actionStop = "रोकें",
        loadingMessages = "संदेश ला रही हूँ…",
        languageTitle = "अपनी भाषा चुनें",
        languageSubtitle = "सखी इसी भाषा में बात करेगी।",
        selectedBadge = "चुनी हुई",
        youSaid = "आपने कहा",
        sakhieReply = "सखी",
        permissionTitle = "माइक्रोफ़ोन की अनुमति चाहिए",
        permissionBody = "आपकी आवाज़ सुनने के लिए कृपया माइक्रोफ़ोन की अनुमति दें।",
        permissionButton = "अनुमति दें",
        mockNotice = "डेमो मोड",
        errorNoInternet = "इंटरनेट नहीं है। कृपया जाँच करें।",
        errorTimeout = "जवाब आने में देर हुई। फिर कोशिश करें।",
        errorServer = "सखी से अभी बात नहीं हो सकी। फिर कोशिश करें।",
        errorRecording = "आवाज़ रिकॉर्ड नहीं हुई। फिर कोशिश करें।",
        errorPlayback = "आवाज़ नहीं चल सकी। फिर कोशिश करें।",
        errorInvalidAudio = "आवाज़ साफ़ नहीं थी। फिर से बोलें।",
        errorGeneric = "कुछ समस्या आई। कृपया फिर कोशिश करें।",
        retry = "फिर कोशिश करें"
    )

    private val english = LocalizedStrings(
        appTitle = "Sakhie",
        greeting = "Hello Amma",
        tapToTalk = "Tap to Talk",
        listening = "Listening…",
        tapToStop = "Tap to Stop",
        thinking = "Thinking…",
        speaking = "Speaking…",
        interrupted = "Paused. Tap to talk again.",
        stopPlayback = "Stop",
        downloadingAudio = "Loading audio…",
        secondsUnit = "s",
        navTalk = "Talk",
        navMessages = "Messages",
        navLanguage = "Language",
        newMessageBannerTitle = { n ->
            if (n == 1) "1 new voice message from your son"
            else "$n new voice messages from your son"
        },
        newMessageBannerAction = "Tap to listen",
        messagesTitle = "Son's Voice Messages",
        messagesEmpty = "No voice messages from your son yet.",
        messagesRefresh = "Refresh",
        statusNew = "New",
        statusPlayed = "Played",
        actionPlay = "Play",
        actionReplay = "Replay",
        actionStop = "Stop",
        loadingMessages = "Loading messages…",
        languageTitle = "Choose Your Language",
        languageSubtitle = "Sakhie will speak with you in this language.",
        selectedBadge = "Selected",
        youSaid = "You said",
        sakhieReply = "Sakhie",
        permissionTitle = "Microphone Permission Needed",
        permissionBody = "Please allow the microphone so Sakhie can hear you.",
        permissionButton = "Allow Microphone",
        mockNotice = "Mock Mode",
        errorNoInternet = "No internet connection. Please check your network.",
        errorTimeout = "The reply took too long. Please try again.",
        errorServer = "Could not reach Sakhie right now. Please try again.",
        errorRecording = "Could not record your voice. Please try again.",
        errorPlayback = "Could not play the audio. Please try again.",
        errorInvalidAudio = "The recording was unclear. Please speak again.",
        errorGeneric = "Something went wrong. Please try again.",
        retry = "Try Again"
    )

    fun messageForError(kind: SakhieError.ErrorKind, language: SupportedLanguage): String {
        val s = forLanguage(language)
        return when (kind) {
            SakhieError.ErrorKind.NO_INTERNET -> s.errorNoInternet
            SakhieError.ErrorKind.TIMEOUT -> s.errorTimeout
            SakhieError.ErrorKind.MIC_PERMISSION -> s.permissionBody
            SakhieError.ErrorKind.RECORDING_FAILED -> s.errorRecording
            SakhieError.ErrorKind.PLAYBACK_FAILED -> s.errorPlayback
            SakhieError.ErrorKind.INVALID_AUDIO -> s.errorInvalidAudio
            SakhieError.ErrorKind.SERVER_ERROR,
            SakhieError.ErrorKind.UNAUTHORIZED,
            SakhieError.ErrorKind.EMPTY_MESSAGE -> s.errorServer
            SakhieError.ErrorKind.UNKNOWN -> s.errorGeneric
        }
    }
}

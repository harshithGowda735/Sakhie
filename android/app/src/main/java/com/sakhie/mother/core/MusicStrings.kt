package com.sakhie.mother.core

import com.sakhie.mother.data.model.SupportedLanguage

data class MusicStrings(
    val nowPlaying: String,
    val paused: String,
    val play: String,
    val pause: String,
    val stop: String,
    val next: String,
    val previous: String,
    val unknownArtist: String,
    val permissionNeeded: String,
    val noTrackFound: String,
    val playbackFailed: String
) {
    companion object {
        fun forLanguage(language: SupportedLanguage): MusicStrings = when (language) {
            SupportedLanguage.KANNADA -> MusicStrings(
                nowPlaying = "ಈಗ ಪ್ಲೇ ಆಗುತ್ತಿದೆ",
                paused = "ನಿಲ್ಲಿಸಲಾಗಿದೆ",
                play = "ಪ್ಲೇ ಮಾಡಿ",
                pause = "ನಿಲ್ಲಿಸಿ",
                stop = "ಬಂದ್",
                next = "ಮುಂದಿನದು",
                previous = "ಹಿಂದಿನದು",
                unknownArtist = "ಅಜ್ಞಾತ ಕಲಾವಿದ",
                permissionNeeded = "ಫೋನ್‌ನಲ್ಲಿರುವ ಹಾಡುಗಳನ್ನು ಪ್ಲೇ ಮಾಡಲು ಅನುಮತಿ ಬೇಕು.",
                noTrackFound = "ಅಮ್ಮಾ, ಆ ಹಾಡು ನಿಮ್ಮ ಫೋನ್‌ನಲ್ಲಿ ಸಿಗಲಿಲ್ಲ.",
                playbackFailed = "ಅಮ್ಮಾ, ಹಾಡನ್ನು ಪ್ಲೇ ಮಾಡಲು ಆಗಲಿಲ್ಲ."
            )
            SupportedLanguage.HINDI -> MusicStrings(
                nowPlaying = "अभी चल रहा है",
                paused = "रुका हुआ है",
                play = "चलाएँ",
                pause = "रोकें",
                stop = "बंद करें",
                next = "अगला",
                previous = "पिछला",
                unknownArtist = "अज्ञात कलाकार",
                permissionNeeded = "फ़ोन में मौजूद गाने चलाने के लिए अनुमति चाहिए।",
                noTrackFound = "अम्मा, वह गाना आपके फ़ोन में नहीं मिला।",
                playbackFailed = "अम्मा, गाना चलाने में समस्या हुई।"
            )
            SupportedLanguage.ENGLISH -> MusicStrings(
                nowPlaying = "Now playing",
                paused = "Paused",
                play = "Play",
                pause = "Pause",
                stop = "Stop",
                next = "Next",
                previous = "Previous",
                unknownArtist = "Unknown artist",
                permissionNeeded = "Permission is needed to play songs stored on this phone.",
                noTrackFound = "Amma, I could not find that song on your phone.",
                playbackFailed = "Amma, I could not play that song."
            )
        }
    }
}

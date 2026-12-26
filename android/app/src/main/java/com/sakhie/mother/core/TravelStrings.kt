package com.sakhie.mother.core

import com.sakhie.mother.data.model.SupportedLanguage

data class TravelStrings(
    val title: String,
    val pickupLabel: String,
    val destinationLabel: String,
    val estimateLabel: String,
    val confirmButton: String,
    val rejectButton: String,
    val cancelButton: String,
    val locationPermissionNeeded: String,
    val bookingUnavailable: String
) {
    companion object {
        fun forLanguage(language: SupportedLanguage): TravelStrings = when (language) {
            SupportedLanguage.KANNADA -> TravelStrings(
                title = "ಪ್ರಯಾಣ ಸಹಾಯ",
                pickupLabel = "ಪಿಕಪ್",
                destinationLabel = "ಗಮ್ಯಸ್ಥಾನ",
                estimateLabel = "ಅಂದಾಜು ದರ",
                confirmButton = "ಬುಕ್ ಮಾಡಿ",
                rejectButton = "ಬೇಡ",
                cancelButton = "ರದ್ದು ಮಾಡಿ",
                locationPermissionNeeded = "ಪಿಕಪ್ ಸ್ಥಳವನ್ನು ತಿಳಿಯಲು ಲೊಕೇಶನ್ ಅನುಮತಿ ಬೇಕು.",
                bookingUnavailable = "ಈಗ ಲೈವ್ ಆಟೋ ಮತ್ತು ಕ್ಯಾಬ್ ದರಗಳು ಲಭ್ಯವಿಲ್ಲ. ಸ್ವಲ್ಪ ಸಮಯದ ನಂತರ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸೋಣ."
            )
            SupportedLanguage.HINDI -> TravelStrings(
                title = "यात्रा सहायता",
                pickupLabel = "पिकअप",
                destinationLabel = "जगह",
                estimateLabel = "अनुमानित किराया",
                confirmButton = "बुक करें",
                rejectButton = "नहीं",
                cancelButton = "रद्द करें",
                locationPermissionNeeded = "पिकअप जगह जानने के लिए लोकेशन अनुमति चाहिए।",
                bookingUnavailable = "अभी लाइव ऑटो और कैब किराया उपलब्ध नहीं है। बाद में फिर कोशिश कर सकते हैं।"
            )
            SupportedLanguage.ENGLISH -> TravelStrings(
                title = "Travel Assistance",
                pickupLabel = "Pickup",
                destinationLabel = "Destination",
                estimateLabel = "Estimated fare",
                confirmButton = "Confirm booking",
                rejectButton = "Don't book",
                cancelButton = "Cancel request",
                locationPermissionNeeded = "Location permission is needed to use your current pickup point.",
                bookingUnavailable = "Live auto and cab prices are currently unavailable. I can help you try again later."
            )
        }
    }
}

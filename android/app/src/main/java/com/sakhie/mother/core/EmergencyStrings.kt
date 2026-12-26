package com.sakhie.mother.core

data class EmergencyStrings(
    val title: String,
    val helpButton: String,
    val callSonButton: String,
    val trustedContactsLabel: String,
    val noContactsMessage: String,
    val cancelButton: String,
    val dialerNote: String,
    val statusAwaitingConfirmation: String,
    val statusContactAttempted: String,
    val statusCancelled: String
)

fun emergencyStringsFor(languageCode: String): EmergencyStrings = when (languageCode) {
    "kn-IN" -> EmergencyStrings(
        title = "ಸಹಾಯ ಮತ್ತು ಕುಟುಂಬ ಸಂಪರ್ಕ",
        helpButton = "ಸಹಾಯ ಬೇಕು",
        callSonButton = "ಮಗನಿಗೆ ಕಾಲ್ ಮಾಡಿ",
        trustedContactsLabel = "ನಂಬಿಕೆಯ ಸಂಪರ್ಕಗಳು",
        noContactsMessage = "ಇನ್ನೂ ಯಾವುದೇ ನಂಬಿಕೆಯ ಸಂಪರ್ಕಗಳನ್ನು ಸೇರಿಸಲಾಗಿಲ್ಲ.",
        cancelButton = "ರದ್ದುಮಾಡಿ",
        dialerNote = "ಇದು ನಿಮ್ಮ ಫೋನ್ ಡಯಲರ್ ತೆರೆಯುತ್ತದೆ. ಕರೆ ಮಾಡಲು ನೀವು ಒತ್ತಬೇಕು.",
        statusAwaitingConfirmation = "ಕಾಲ್ ಮಾಡಲು ದಯವಿಟ್ಟು ಖಚಿತಪಡಿಸಿ.",
        statusContactAttempted = "ಡಯಲರ್ ತೆರೆಯಲಾಗಿದೆ — ಕರೆ ಸಂಪರ್ಕವಾಗಿದೆ ಎಂದು ಖಚಿತಪಡಿಸಿಲ್ಲ.",
        statusCancelled = "ಸಹಾಯದ ವಿನಂತಿಯನ್ನು ರದ್ದುಮಾಡಲಾಗಿದೆ."
    )
    "hi-IN" -> EmergencyStrings(
        title = "मदद और परिवार संपर्क",
        helpButton = "मदद चाहिए",
        callSonButton = "बेटे को कॉल करें",
        trustedContactsLabel = "विश्वसनीय संपर्क",
        noContactsMessage = "अभी तक कोई विश्वसनीय संपर्क नहीं जोड़ा गया है।",
        cancelButton = "रद्द करें",
        dialerNote = "यह आपका फ़ोन डायलर खोलेगा। कॉल लगाने के लिए आपको दबाना होगा।",
        statusAwaitingConfirmation = "कृपया कॉल करने की पुष्टि करें।",
        statusContactAttempted = "डायलर खोला गया — कॉल कनेक्ट होने की पुष्टि नहीं है।",
        statusCancelled = "मदद का अनुरोध रद्द कर दिया गया।"
    )
    else -> EmergencyStrings(
        title = "Help & Family Contact",
        helpButton = "I need help",
        callSonButton = "Call my son",
        trustedContactsLabel = "Trusted contacts",
        noContactsMessage = "No trusted contacts have been added yet.",
        cancelButton = "Cancel",
        dialerNote = "This opens your phone dialer. You choose when to place the call.",
        statusAwaitingConfirmation = "Please confirm before opening the dialer.",
        statusContactAttempted = "Dialer opened — call connection is not confirmed.",
        statusCancelled = "Help request cancelled."
    )
}

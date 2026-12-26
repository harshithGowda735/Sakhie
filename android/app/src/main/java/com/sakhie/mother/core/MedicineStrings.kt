package com.sakhie.mother.core

import com.sakhie.mother.data.model.SupportedLanguage

data class MedicineStrings(
    val notificationTitle: String,
    val notificationBody: String,
    val actionTaken: String,
    val actionLater: String,
    val actionSkip: String,
    val channelName: String
) {
    companion object {
        fun forLanguage(language: SupportedLanguage): MedicineStrings = when (language) {
            SupportedLanguage.KANNADA -> MedicineStrings(
                notificationTitle = "ಅಮ್ಮಾ, ಮಾತ್ರೆ ನೆನಪಿಸುವಿಕೆ",
                notificationBody = "ನಿಮ್ಮ ನಿಗದಿತ ಮಾತ್ರೆಯ ಸಮಯವಾಗಿದೆ. ತೆಗೆದುಕೊಂಡಿದ್ದೀರಾ?",
                actionTaken = "ತೆಗೆದುಕೊಂಡೆ",
                actionLater = "ನಂತರ",
                actionSkip = "ಬಿಡಿ",
                channelName = "ಮಾತ್ರೆ ನೆನಪಿಸುವಿಕೆಗಳು"
            )
            SupportedLanguage.HINDI -> MedicineStrings(
                notificationTitle = "अम्मा, दवा की याद",
                notificationBody = "आपकी तय की हुई दवा का समय हो गया है। क्या आपने ले ली?",
                actionTaken = "ले ली",
                actionLater = "बाद में",
                actionSkip = "छोड़ें",
                channelName = "दवा रिमाइंडर"
            )
            SupportedLanguage.ENGLISH -> MedicineStrings(
                notificationTitle = "Amma, medicine reminder",
                notificationBody = "It's time for your scheduled reminder. Have you taken it?",
                actionTaken = "Taken",
                actionLater = "Remind Later",
                actionSkip = "Skip",
                channelName = "Medicine reminders"
            )
        }
    }
}

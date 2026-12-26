package com.sakhie.mother

import com.sakhie.mother.core.MedicineStrings
import com.sakhie.mother.data.model.SupportedLanguage
import org.junit.Assert.assertTrue
import org.junit.Test

class MedicineStringsTest {
    @Test
    fun allLanguagesHaveMedicineReminderStrings() {
        for (lang in SupportedLanguage.entries) {
            val s = MedicineStrings.forLanguage(lang)
            assertTrue(s.notificationTitle.isNotBlank())
            assertTrue(s.notificationBody.isNotBlank())
            assertTrue(s.actionTaken.isNotBlank())
            assertTrue(s.actionLater.isNotBlank())
            assertTrue(s.actionSkip.isNotBlank())
            assertTrue(s.channelName.isNotBlank())
        }
    }
}

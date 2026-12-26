package com.sakhie.mother

import com.sakhie.mother.core.FamilyStrings
import com.sakhie.mother.data.model.SupportedLanguage
import org.junit.Assert.assertTrue
import org.junit.Test

class FamilyStringsTest {
    @Test
    fun allLanguagesHaveNonEmptyStage7Strings() {
        for (lang in SupportedLanguage.entries) {
            val s = FamilyStrings.forLanguage(lang)
            assertTrue(s.navFamily.isNotBlank())
            assertTrue(s.title.isNotBlank())
            assertTrue(s.scanQrButton.isNotBlank())
            assertTrue(s.acceptButton.isNotBlank())
            assertTrue(s.rejectButton.isNotBlank())
            assertTrue(s.disconnectButton.isNotBlank())
            assertTrue(s.cameraDenied.isNotBlank())
            assertTrue(s.permTranscripts.isNotBlank())
            assertTrue(s.permActivity.isNotBlank())
            assertTrue(s.permVoiceStatus.isNotBlank())
            assertTrue(s.permPayments.isNotBlank())
        }
    }
}

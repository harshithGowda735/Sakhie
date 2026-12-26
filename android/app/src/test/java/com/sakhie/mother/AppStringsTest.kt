package com.sakhie.mother

import com.sakhie.mother.core.AppStrings
import com.sakhie.mother.data.model.SakhieError
import com.sakhie.mother.data.model.SupportedLanguage
import org.junit.Assert.assertTrue
import org.junit.Test

class AppStringsTest {
    @Test
    fun `all supported languages provide non-empty UI and error strings`() {
        for (lang in SupportedLanguage.entries) {
            val s = AppStrings.forLanguage(lang)
            assertTrue(s.greeting.isNotBlank())
            assertTrue(s.tapToTalk.isNotBlank())
            assertTrue(s.listening.isNotBlank())
            assertTrue(s.thinking.isNotBlank())
            assertTrue(s.speaking.isNotBlank())
            assertTrue(s.interrupted.isNotBlank())
            assertTrue(s.downloadingAudio.isNotBlank())
            assertTrue(s.secondsUnit.isNotBlank())
            assertTrue(s.newMessageBannerTitle(1).isNotBlank())
            assertTrue(s.newMessageBannerTitle(3).contains("3"))
            assertTrue(s.messagesEmpty.isNotBlank())
            assertTrue(s.permissionBody.isNotBlank())

            for (kind in SakhieError.ErrorKind.entries) {
                assertTrue(AppStrings.messageForError(kind, lang).isNotBlank())
            }
        }
    }
}

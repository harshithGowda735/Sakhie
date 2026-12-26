package com.sakhie.mother

import com.sakhie.mother.core.TravelStrings
import com.sakhie.mother.data.model.SupportedLanguage
import org.junit.Assert.assertTrue
import org.junit.Test

class TravelStringsTest {
    @Test
    fun englishHonestUnavailableCopyDoesNotFakePrices() {
        val s = TravelStrings.forLanguage(SupportedLanguage.ENGLISH)
        assertTrue(s.bookingUnavailable.contains("unavailable", ignoreCase = true))
        assertTrue(s.confirmButton.contains("Confirm", ignoreCase = true))
    }

    @Test
    fun kannadaAndHindiTravelStringsAreLocalized() {
        val kn = TravelStrings.forLanguage(SupportedLanguage.KANNADA)
        val hi = TravelStrings.forLanguage(SupportedLanguage.HINDI)
        assertTrue(kn.title.contains("ಪ್ರಯಾಣ"))
        assertTrue(kn.bookingUnavailable.contains("ಲಭ್ಯವಿಲ್ಲ"))
        assertTrue(hi.title.contains("यात्रा"))
        assertTrue(hi.bookingUnavailable.contains("उपलब्ध नहीं"))
    }
}

package com.sakhie.mother

import com.sakhie.mother.core.TravelStrings
import com.sakhie.mother.data.model.SupportedLanguage
import org.junit.Assert.assertTrue
import org.junit.Test

class TravelStringsTest {
    @Test
    fun allLanguagesHaveNonEmptyTravelStrings() {
        for (lang in SupportedLanguage.entries) {
            val s = TravelStrings.forLanguage(lang)
            assertTrue(s.title.isNotBlank())
            assertTrue(s.pickupLabel.isNotBlank())
            assertTrue(s.destinationLabel.isNotBlank())
            assertTrue(s.estimateLabel.isNotBlank())
            assertTrue(s.confirmButton.isNotBlank())
            assertTrue(s.rejectButton.isNotBlank())
            assertTrue(s.cancelButton.isNotBlank())
            assertTrue(s.locationPermissionNeeded.isNotBlank())
            assertTrue(s.bookingUnavailable.isNotBlank())
        }
    }
}

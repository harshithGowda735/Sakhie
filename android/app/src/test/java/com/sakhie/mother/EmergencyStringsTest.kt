package com.sakhie.mother

import com.sakhie.mother.core.emergencyStringsFor
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class EmergencyStringsTest {
    @Test
    fun kannadaStringsUseKannadaScriptAndHonestDialerNote() {
        val strings = emergencyStringsFor("kn-IN")
        assertTrue(strings.helpButton.contains("ಸಹಾಯ"))
        assertTrue(strings.callSonButton.contains("ಮಗನಿಗೆ"))
        assertTrue(strings.dialerNote.contains("ಡಯಲರ್"))
        assertFalse(strings.statusContactAttempted.isBlank())
    }

    @Test
    fun hindiStringsUseDevanagariAndHonestDialerNote() {
        val strings = emergencyStringsFor("hi-IN")
        assertTrue(strings.helpButton.contains("मदद"))
        assertTrue(strings.callSonButton.contains("बेटे"))
        assertTrue(strings.dialerNote.contains("डायलर"))
    }

    @Test
    fun englishFallbackNeverClaimsCallConnectedOnDialerOpen() {
        val strings = emergencyStringsFor("en-IN")
        assertTrue(strings.helpButton.isNotBlank())
        assertTrue(strings.statusContactAttempted.contains("not confirmed", ignoreCase = true))
        assertTrue(strings.dialerNote.contains("dialer", ignoreCase = true))
    }
}

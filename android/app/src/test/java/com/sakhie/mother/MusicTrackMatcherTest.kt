package com.sakhie.mother

import com.sakhie.mother.core.MusicStrings
import com.sakhie.mother.data.model.SupportedLanguage
import com.sakhie.mother.music.MusicActionProposal
import com.sakhie.mother.music.MusicTrackMatcher
import org.junit.Assert.assertTrue
import org.junit.Test

class MusicTrackMatcherTest {
    @Test
    fun matchesDevotionalAndSpecificTitles() {
        val devotional = MusicActionProposal(
            id = "a1",
            intent = "PLAY_MUSIC_CATEGORY",
            language = "kn-IN",
            category = "devotional",
            devotional = true
        )
        val devScore = MusicTrackMatcher.score("Kannada Bhakti Geethe", "Various", "Devotional", devotional)
        val popScore = MusicTrackMatcher.score("Party Beat", "DJ", "Dance", devotional)
        assertTrue(devScore > popScore)

        val specific = MusicActionProposal(
            id = "a2",
            intent = "PLAY_SONG",
            songTitle = "Mungaru Maleye"
        )
        val titleScore = MusicTrackMatcher.score("Mungaru Maleye", "Sonu Nigam", "Mungaru Male", specific)
        assertTrue(titleScore >= 100)
    }

    @Test
    fun allLanguagesHaveMusicStrings() {
        for (lang in SupportedLanguage.entries) {
            val s = MusicStrings.forLanguage(lang)
            assertTrue(s.nowPlaying.isNotBlank())
            assertTrue(s.play.isNotBlank())
            assertTrue(s.pause.isNotBlank())
            assertTrue(s.stop.isNotBlank())
            assertTrue(s.noTrackFound.isNotBlank())
        }
    }
}

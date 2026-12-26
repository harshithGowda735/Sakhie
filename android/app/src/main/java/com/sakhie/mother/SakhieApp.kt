package com.sakhie.mother

import android.app.Application
import com.sakhie.mother.audio.AudioPlayer
import com.sakhie.mother.audio.AudioRecorder
import com.sakhie.mother.data.local.PreferencesStore
import com.sakhie.mother.data.remote.SakhieApiClient
import com.sakhie.mother.data.repository.SakhieRepository
import com.sakhie.mother.music.SakhieMusicController

class SakhieApp : Application() {
    lateinit var preferencesStore: PreferencesStore
        private set
    lateinit var repository: SakhieRepository
        private set
    lateinit var audioRecorder: AudioRecorder
        private set
    lateinit var audioPlayer: AudioPlayer
        private set
    lateinit var musicController: SakhieMusicController
        private set

    override fun onCreate() {
        super.onCreate()
        preferencesStore = PreferencesStore(this)
        val apiClient = SakhieApiClient(
            baseUrlProvider = { preferencesStore.backendBaseUrl },
            userIdProvider = { preferencesStore.devUserId },
            accessTokenProvider = { preferencesStore.accessToken }
        )
        repository = SakhieRepository(apiClient)
        audioRecorder = AudioRecorder()
        audioPlayer = AudioPlayer(this)
        musicController = SakhieMusicController(this)
    }

    override fun onTerminate() {
        musicController.release()
        super.onTerminate()
    }
}

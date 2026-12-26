package com.sakhie.mother.data.local

import android.content.Context
import com.sakhie.mother.BuildConfig
import com.sakhie.mother.data.model.SupportedLanguage

interface LanguagePreferences {
    var selectedLanguage: SupportedLanguage
}

class PreferencesStore(context: Context) : LanguagePreferences {
    private val prefs = context.getSharedPreferences("sakhie_mother_prefs", Context.MODE_PRIVATE)

    override var selectedLanguage: SupportedLanguage
        get() = SupportedLanguage.fromCode(prefs.getString(KEY_LANGUAGE, SupportedLanguage.KANNADA.code))
        set(value) {
            prefs.edit().putString(KEY_LANGUAGE, value.code).apply()
        }

    var backendBaseUrl: String
        get() = prefs.getString(KEY_BASE_URL, null)?.takeIf { it.isNotBlank() }
            ?: BuildConfig.SAKHIE_API_BASE_URL
        set(value) {
            prefs.edit().putString(KEY_BASE_URL, value.trim().trimEnd('/')).apply()
        }

    var devUserId: String
        get() = prefs.getString(KEY_DEV_USER_ID, null)?.takeIf { it.isNotBlank() }
            ?: BuildConfig.SAKHIE_DEV_USER_ID
        set(value) {
            prefs.edit().putString(KEY_DEV_USER_ID, value.trim()).apply()
        }

    companion object {
        private const val KEY_LANGUAGE = "selected_language"
        private const val KEY_BASE_URL = "backend_base_url"
        private const val KEY_DEV_USER_ID = "dev_user_id"
    }
}

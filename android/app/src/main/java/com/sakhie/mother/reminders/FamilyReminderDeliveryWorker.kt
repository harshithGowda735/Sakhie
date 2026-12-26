package com.sakhie.mother.reminders

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import androidx.core.app.NotificationCompat
import androidx.core.content.ContextCompat
import androidx.work.Data
import androidx.work.ExistingWorkPolicy
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.Worker
import androidx.work.WorkerParameters
import com.sakhie.mother.data.local.PreferencesStore
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.util.Locale
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

const val FAMILY_REMINDER_CHANNEL_ID = "sakhie_family_reminders"

/**
 * Delivers a son-created daily reminder warmly to the mother's phone.
 * NEVER mentions who created the reminder and NEVER exposes management controls.
 */
class FamilyReminderDeliveryWorker(
    appContext: Context,
    params: WorkerParameters
) : Worker(appContext, params) {

    private val httpClient = OkHttpClient.Builder()
        .connectTimeout(10, TimeUnit.SECONDS)
        .readTimeout(15, TimeUnit.SECONDS)
        .build()

    override fun doWork(): Result {
        val occurrenceId = inputData.getString("occurrence_id") ?: return Result.failure()
        val title = inputData.getString("title") ?: "Sakhie"
        val spokenMessage = inputData.getString("spoken_message") ?: return Result.failure()
        val prefs = PreferencesStore(applicationContext)

        // 1. Show visible notification when permission is granted.
        val canNotify = Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU ||
            ContextCompat.checkSelfPermission(
                applicationContext, Manifest.permission.POST_NOTIFICATIONS
            ) == PackageManager.PERMISSION_GRANTED

        if (canNotify) {
            val nm = applicationContext.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                nm.createNotificationChannel(
                    NotificationChannel(
                        FAMILY_REMINDER_CHANNEL_ID,
                        "Daily reminders",
                        NotificationManager.IMPORTANCE_HIGH
                    )
                )
            }
            val notif = NotificationCompat.Builder(applicationContext, FAMILY_REMINDER_CHANNEL_ID)
                .setSmallIcon(android.R.drawable.ic_dialog_info)
                .setContentTitle(title)
                .setContentText(spokenMessage)
                .setPriority(NotificationCompat.PRIORITY_HIGH)
                .setAutoCancel(true)
                .build()
            nm.notify(occurrenceId.hashCode(), notif)
            reportStatus(prefs, occurrenceId, "notification_displayed", null)
        } else {
            reportStatus(prefs, occurrenceId, "delivery_failed", "POST_NOTIFICATIONS permission denied")
        }

        // 2. Speak warmly using local Android TextToSpeech fallback in the mother's language.
        val langTag = prefs.selectedLanguage.code
        val spokeOk = speakWithLocalTts(spokenMessage, langTag, occurrenceId)
        if (spokeOk) {
            reportStatus(prefs, occurrenceId, "speech_completed", null)
        }
        return Result.success()
    }

    private fun speakWithLocalTts(message: String, langTag: String, utteranceId: String): Boolean {
        val initLatch = CountDownLatch(1)
        val doneLatch = CountDownLatch(1)
        var initialized = false
        var completed = false
        var ttsRef: TextToSpeech? = null

        ttsRef = TextToSpeech(applicationContext) { status ->
            initialized = (status == TextToSpeech.SUCCESS)
            initLatch.countDown()
        }

        return try {
            if (!initLatch.await(5, TimeUnit.SECONDS) || !initialized) return false
            val tts = ttsRef ?: return false
            tts.language = Locale.forLanguageTag(langTag)
            tts.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                override fun onStart(id: String?) {}
                override fun onDone(id: String?) {
                    completed = true
                    doneLatch.countDown()
                }
                @Deprecated("Deprecated in Java")
                override fun onError(id: String?) {
                    doneLatch.countDown()
                }
            })
            val res = tts.speak(message, TextToSpeech.QUEUE_FLUSH, null, utteranceId)
            if (res == TextToSpeech.SUCCESS) {
                doneLatch.await(15, TimeUnit.SECONDS)
            }
            completed
        } catch (_: Exception) {
            false
        } finally {
            ttsRef?.stop()
            ttsRef?.shutdown()
        }
    }

    private fun reportStatus(
        prefs: PreferencesStore,
        occurrenceId: String,
        status: String,
        errorMessage: String?
    ) {
        val base = prefs.backendBaseUrl.trimEnd('/')
        val payload = JSONObject().put("status", status).apply {
            errorMessage?.let { put("error_message", it) }
            put("idempotency_key", "$occurrenceId-$status")
        }.toString()
        val builder = Request.Builder()
            .url("$base/api/v1/device/reminders/occurrences/$occurrenceId/status")
            .post(payload.toRequestBody("application/json; charset=utf-8".toMediaType()))
        val token = prefs.accessToken.trim()
        if (token.isNotEmpty()) {
            builder.header("Authorization", "Bearer $token")
        } else if (prefs.devUserId.isNotBlank()) {
            builder.header("X-User-Id", prefs.devUserId)
        }
        try {
            httpClient.newCall(builder.build()).execute().use { /* best-effort ack */ }
        } catch (_: Exception) {
            // Reconciled on next sync.
        }
    }
}

object FamilyReminderLocalScheduler {
    fun scheduleOccurrence(
        context: Context,
        occurrenceId: String,
        reminderVersion: Int,
        title: String,
        spokenMessage: String,
        delayMillis: Long
    ) {
        val data = Data.Builder()
            .putString("occurrence_id", occurrenceId)
            .putInt("reminder_version", reminderVersion)
            .putString("title", title)
            .putString("spoken_message", spokenMessage)
            .build()
        val req = OneTimeWorkRequestBuilder<FamilyReminderDeliveryWorker>()
            .setInputData(data)
            .setInitialDelay(delayMillis.coerceAtLeast(0L), TimeUnit.MILLISECONDS)
            .build()
        WorkManager.getInstance(context).enqueueUniqueWork(
            "fam_occ_$occurrenceId",
            ExistingWorkPolicy.REPLACE,
            req
        )
    }

    fun cancelOccurrence(context: Context, occurrenceId: String) {
        WorkManager.getInstance(context).cancelUniqueWork("fam_occ_$occurrenceId")
    }
}

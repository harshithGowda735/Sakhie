package com.sakhie.mother.medicine

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.content.ContextCompat
import androidx.work.Data
import androidx.work.ExistingWorkPolicy
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.Worker
import androidx.work.WorkerParameters
import com.sakhie.mother.core.MedicineStrings
import com.sakhie.mother.data.local.PreferencesStore
import java.util.concurrent.TimeUnit

const val MEDICINE_CHANNEL_ID = "sakhie_medicine_reminders"

/**
 * WorkManager worker delivering a gentle, elderly-friendly reminder notification.
 * Persists across app restarts and device reboots via WorkManager's internal DB.
 */
class MedicineReminderWorker(
    appContext: Context,
    params: WorkerParameters
) : Worker(appContext, params) {

    override fun doWork(): Result {
        val title = inputData.getString("title")
        val occurrenceId = inputData.getString("occurrence_id") ?: return Result.failure()
        val prefs = PreferencesStore(applicationContext)
        val strings = MedicineStrings.forLanguage(prefs.selectedLanguage)

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            val granted = ContextCompat.checkSelfPermission(
                applicationContext, Manifest.permission.POST_NOTIFICATIONS
            ) == PackageManager.PERMISSION_GRANTED
            if (!granted) return Result.success()
        }

        val nm = applicationContext.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                MEDICINE_CHANNEL_ID,
                strings.channelName,
                NotificationManager.IMPORTANCE_HIGH
            )
            nm.createNotificationChannel(channel)
        }

        val notification = NotificationCompat.Builder(applicationContext, MEDICINE_CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_dialog_info)
            .setContentTitle(title?.takeIf { it.isNotBlank() } ?: strings.notificationTitle)
            .setContentText(strings.notificationBody)
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setAutoCancel(true)
            .build()

        nm.notify(occurrenceId.hashCode(), notification)
        return Result.success()
    }
}

object MedicineReminderScheduler {
    fun schedule(
        context: Context,
        occurrenceId: String,
        title: String,
        delayMillis: Long
    ) {
        val data = Data.Builder()
            .putString("occurrence_id", occurrenceId)
            .putString("title", title)
            .build()
        val req = OneTimeWorkRequestBuilder<MedicineReminderWorker>()
            .setInputData(data)
            .setInitialDelay(delayMillis.coerceAtLeast(0L), TimeUnit.MILLISECONDS)
            .build()
        WorkManager.getInstance(context).enqueueUniqueWork(
            "med_occ_$occurrenceId",
            ExistingWorkPolicy.REPLACE,
            req
        )
    }

    fun cancel(context: Context, occurrenceId: String) {
        WorkManager.getInstance(context).cancelUniqueWork("med_occ_$occurrenceId")
    }
}

package com.subscnote.notification

import android.content.Context
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import com.subscnote.SubscNoteApplication
import com.subscnote.domain.logic.DateUtils
import com.subscnote.domain.logic.ReminderLogic

class ReminderWorker(
    appContext: Context,
    params: WorkerParameters,
) : CoroutineWorker(appContext, params) {

    override suspend fun doWork(): Result {
        val repository = (applicationContext as SubscNoteApplication).container.subscriptionRepository
        val today = DateUtils.today()
        return try {
            repository.rollOverPastDueDates(today)
            ReminderLogic.dueSubscriptions(repository.getAll(), today).forEach { sub ->
                NotificationHelper.notify(
                    applicationContext,
                    notificationId = (sub.id % Int.MAX_VALUE).toInt() + 1,
                    title = ReminderLogic.NOTIFICATION_TITLE,
                    text = ReminderLogic.message(sub, today)
                )
            }
            Result.success()
        } catch (e: Exception) {
            Result.retry()
        }
    }
}

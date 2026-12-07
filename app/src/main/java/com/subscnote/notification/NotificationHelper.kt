package com.subscnote.notification

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import com.subscnote.MainActivity
import com.subscnote.R
import com.subscnote.domain.logic.ReminderLogic
import com.subscnote.domain.model.Subscription
import java.time.LocalDate

object NotificationHelper {
    const val CHANNEL_ID = "subscription_reminder"
    private const val TEST_NOTIFICATION_ID = 0

    fun createChannel(context: Context) {
        val channel = NotificationChannel(
            CHANNEL_ID,
            context.getString(R.string.notification_channel_name),
            NotificationManager.IMPORTANCE_DEFAULT
        ).apply {
            description = context.getString(R.string.notification_channel_description)
        }
        context.getSystemService(NotificationManager::class.java).createNotificationChannel(channel)
    }

    fun hasPermission(context: Context): Boolean {
        val runtimeGranted = Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU ||
            ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) ==
            PackageManager.PERMISSION_GRANTED
        return runtimeGranted && NotificationManagerCompat.from(context).areNotificationsEnabled()
    }

    /** @return 通知を発行できた場合 true */
    fun notify(context: Context, notificationId: Int, title: String, text: String): Boolean {
        if (!hasPermission(context)) return false
        val intent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val pendingIntent = PendingIntent.getActivity(
            context, 0, intent, PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
        )
        val notification = NotificationCompat.Builder(context, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_notification)
            .setContentTitle(title)
            .setContentText(text)
            .setStyle(NotificationCompat.BigTextStyle().bigText(text))
            .setPriority(NotificationCompat.PRIORITY_DEFAULT)
            .setContentIntent(pendingIntent)
            .setAutoCancel(true)
            .build()
        return try {
            NotificationManagerCompat.from(context).notify(notificationId, notification)
            true
        } catch (e: SecurityException) {
            false
        }
    }

    fun notifyReminder(context: Context, subscription: Subscription, today: LocalDate): Boolean = notify(
        context,
        notificationId = (subscription.id % Int.MAX_VALUE).toInt() + 1,
        title = ReminderLogic.NOTIFICATION_TITLE,
        text = ReminderLogic.message(subscription, today),
    )

    fun sendTestNotification(context: Context): Boolean = notify(
        context,
        TEST_NOTIFICATION_ID,
        context.getString(R.string.test_notification_title),
        context.getString(R.string.test_notification_text)
    )
}

package com.subscnote

import android.app.Application
import com.subscnote.notification.NotificationHelper
import com.subscnote.notification.ReminderScheduler

class SubscNoteApplication : Application() {
    lateinit var container: AppContainer
        private set

    override fun onCreate() {
        super.onCreate()
        container = AppContainer(this)
        NotificationHelper.createChannel(this)
        ReminderScheduler.schedule(this)
    }
}

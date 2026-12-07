package com.subscnote

import android.content.Context
import com.subscnote.data.local.AppDatabase
import com.subscnote.data.repository.OfflineSubscriptionRepository
import com.subscnote.data.repository.SubscriptionRepository

class AppContainer(context: Context) {
    val subscriptionRepository: SubscriptionRepository by lazy {
        OfflineSubscriptionRepository(AppDatabase.getInstance(context).subscriptionDao())
    }
}

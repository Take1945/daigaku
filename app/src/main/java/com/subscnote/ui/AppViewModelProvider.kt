package com.subscnote.ui

import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.ViewModelProvider.AndroidViewModelFactory.Companion.APPLICATION_KEY
import androidx.lifecycle.createSavedStateHandle
import androidx.lifecycle.viewmodel.CreationExtras
import androidx.lifecycle.viewmodel.initializer
import androidx.lifecycle.viewmodel.viewModelFactory
import com.subscnote.SubscNoteApplication
import com.subscnote.notification.NotificationHelper
import com.subscnote.ui.addedit.AddEditViewModel
import com.subscnote.ui.home.HomeViewModel

object AppViewModelProvider {
    val Factory: ViewModelProvider.Factory = viewModelFactory {
        initializer {
            HomeViewModel(subscNoteApplication().container.subscriptionRepository)
        }
        initializer {
            val app = subscNoteApplication()
            AddEditViewModel(
                createSavedStateHandle(),
                app.container.subscriptionRepository,
                notifyReminder = { sub, today -> NotificationHelper.notifyReminder(app, sub, today) },
            )
        }
    }
}

private fun CreationExtras.subscNoteApplication(): SubscNoteApplication =
    this[APPLICATION_KEY] as SubscNoteApplication

package com.subscnote.domain.logic

import com.subscnote.domain.model.Subscription
import java.time.LocalDate

object ReminderLogic {
    const val NOTIFICATION_TITLE = "サブスク更新のお知らせ"

    fun shouldNotify(subscription: Subscription, today: LocalDate): Boolean {
        if (!subscription.isNotificationEnabled) return false
        return DateUtils.daysUntil(subscription.nextBillingDate, today) == subscription.notifyDaysBefore.toLong()
    }

    fun dueSubscriptions(subscriptions: List<Subscription>, today: LocalDate): List<Subscription> =
        subscriptions.filter { shouldNotify(it, today) }

    fun message(subscription: Subscription, today: LocalDate): String {
        val days = DateUtils.daysUntil(subscription.nextBillingDate, today)
        val whenText = if (days <= 0L) "本日" else "あと${days}日"
        return "『${subscription.name}』（${PriceCalculator.formatYen(subscription.price)}）の更新日が${whenText}です。"
    }
}

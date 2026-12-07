package com.subscnote.domain.logic

import com.subscnote.domain.model.Subscription
import java.time.LocalDate

object ReminderLogic {
    const val NOTIFICATION_TITLE = "サブスク更新のお知らせ"

    fun shouldNotify(subscription: Subscription, today: LocalDate): Boolean =
        targetBillingDate(subscription, today) != null

    /**
     * 今日が通知日にあたる更新日を返す。次回更新日当日はまだ繰り越されないため、
     * その次の周期の更新日（週額の「7日前」など）も対象にする。
     */
    fun targetBillingDate(subscription: Subscription, today: LocalDate): LocalDate? {
        if (!subscription.isNotificationEnabled) return null
        val next = subscription.nextBillingDate
        return listOf(next, BillingDateRoller.nextOccurrence(next, subscription.billingCycle))
            .firstOrNull { DateUtils.daysUntil(it, today) == subscription.notifyDaysBefore.toLong() }
    }

    fun dueSubscriptions(subscriptions: List<Subscription>, today: LocalDate): List<Subscription> =
        subscriptions.filter { shouldNotify(it, today) }

    fun message(subscription: Subscription, today: LocalDate): String {
        val date = targetBillingDate(subscription, today) ?: subscription.nextBillingDate
        val days = DateUtils.daysUntil(date, today)
        val whenText = if (days <= 0L) "本日" else "あと${days}日"
        return "『${subscription.name}』（${PriceCalculator.formatYen(subscription.price)}）の更新日が${whenText}です。"
    }
}

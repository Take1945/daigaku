package com.subscnote.domain.model

import java.time.LocalDate

data class Subscription(
    val id: Long = 0,
    val name: String,
    val price: Int,
    val billingCycle: BillingCycle,
    val nextBillingDate: LocalDate,
    val category: Category,
    val notifyDaysBefore: Int,
    val memo: String = "",
    val createdAt: Long,
) {
    val isNotificationEnabled: Boolean get() = notifyDaysBefore >= 0
}

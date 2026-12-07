package com.subscnote.domain.logic

import com.subscnote.domain.model.BillingCycle
import com.subscnote.domain.model.Subscription
import java.text.NumberFormat
import java.util.Locale

object PriceCalculator {

    /** 月額換算額。年額は ÷12（切り捨て）、週間は ×4。 */
    fun monthlyAmount(price: Int, cycle: BillingCycle): Long = when (cycle) {
        BillingCycle.MONTHLY -> price.toLong()
        BillingCycle.YEARLY -> price.toLong() / 12
        BillingCycle.WEEKLY -> price.toLong() * 4
    }

    fun monthlyTotal(subscriptions: List<Subscription>): Long =
        subscriptions.sumOf { monthlyAmount(it.price, it.billingCycle) }

    fun yearlyTotal(subscriptions: List<Subscription>): Long = monthlyTotal(subscriptions) * 12

    fun formatYen(amount: Long): String = "¥" + NumberFormat.getNumberInstance(Locale.JAPAN).format(amount)

    fun formatYen(amount: Int): String = formatYen(amount.toLong())
}

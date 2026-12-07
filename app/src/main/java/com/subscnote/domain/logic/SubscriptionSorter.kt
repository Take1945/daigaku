package com.subscnote.domain.logic

import com.subscnote.domain.model.Category
import com.subscnote.domain.model.SortOrder
import com.subscnote.domain.model.Subscription

object SubscriptionSorter {

    fun filter(subscriptions: List<Subscription>, category: Category?): List<Subscription> =
        if (category == null) subscriptions else subscriptions.filter { it.category == category }

    fun sort(subscriptions: List<Subscription>, order: SortOrder): List<Subscription> = when (order) {
        SortOrder.NEXT_BILLING_DATE -> subscriptions.sortedWith(
            compareBy<Subscription> { it.nextBillingDate }.thenBy { it.createdAt }.thenBy { it.id }
        )
        SortOrder.PRICE_DESC -> subscriptions.sortedWith(
            compareByDescending<Subscription> { PriceCalculator.monthlyAmount(it.price, it.billingCycle) }
                .thenByDescending { it.price }
                .thenBy { it.id }
        )
        SortOrder.CREATED -> subscriptions.sortedWith(compareBy<Subscription> { it.createdAt }.thenBy { it.id })
    }
}

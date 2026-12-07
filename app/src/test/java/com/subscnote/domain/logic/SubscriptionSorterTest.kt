package com.subscnote.domain.logic

import com.subscnote.domain.model.BillingCycle
import com.subscnote.domain.model.Category
import com.subscnote.domain.model.SortOrder
import com.subscnote.testutil.subscription
import org.junit.Assert.assertEquals
import org.junit.Test
import java.time.LocalDate

class SubscriptionSorterTest {
    private val a = subscription(id = 1, price = 1000, nextBillingDate = LocalDate.of(2026, 12, 20), category = Category.MUSIC, createdAt = 10)
    private val b = subscription(id = 2, price = 24000, cycle = BillingCycle.YEARLY, nextBillingDate = LocalDate.of(2026, 12, 8), category = Category.CLOUD, createdAt = 20)
    private val c = subscription(id = 3, price = 500, cycle = BillingCycle.WEEKLY, nextBillingDate = LocalDate.of(2026, 12, 12), category = Category.MUSIC, createdAt = 30)
    private val all = listOf(c, a, b)

    @Test
    fun sortByNextBillingDate() {
        assertEquals(listOf(2L, 3L, 1L), SubscriptionSorter.sort(all, SortOrder.NEXT_BILLING_DATE).map { it.id })
    }

    @Test
    fun sortByPriceDesc_usesMonthlyEquivalent() {
        // b=2000/月, c=2000/月(週500×4) -> 同額は元の金額が高い順, a=1000
        assertEquals(listOf(2L, 3L, 1L), SubscriptionSorter.sort(all, SortOrder.PRICE_DESC).map { it.id })
    }

    @Test
    fun sortByCreated() {
        assertEquals(listOf(1L, 2L, 3L), SubscriptionSorter.sort(all, SortOrder.CREATED).map { it.id })
    }

    @Test
    fun filterByCategory() {
        assertEquals(listOf(3L, 1L), SubscriptionSorter.filter(all, Category.MUSIC).map { it.id })
        assertEquals(3, SubscriptionSorter.filter(all, null).size)
    }
}

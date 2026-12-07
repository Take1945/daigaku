package com.subscnote.domain.logic

import com.subscnote.domain.model.BillingCycle
import com.subscnote.testutil.subscription
import org.junit.Assert.assertEquals
import org.junit.Test

class PriceCalculatorTest {

    @Test
    fun monthlyAmount_monthly_isUnchanged() {
        assertEquals(1080L, PriceCalculator.monthlyAmount(1080, BillingCycle.MONTHLY))
    }

    @Test
    fun monthlyAmount_yearly_isDividedBy12AndFloored() {
        assertEquals(1000L, PriceCalculator.monthlyAmount(12000, BillingCycle.YEARLY))
        assertEquals(491L, PriceCalculator.monthlyAmount(5900, BillingCycle.YEARLY)) // 491.66...
        assertEquals(0L, PriceCalculator.monthlyAmount(11, BillingCycle.YEARLY))
    }

    @Test
    fun monthlyAmount_weekly_isMultipliedBy4() {
        assertEquals(2000L, PriceCalculator.monthlyAmount(500, BillingCycle.WEEKLY))
    }

    @Test
    fun monthlyTotal_sumsConvertedAmounts() {
        val list = listOf(
            subscription(id = 1, price = 1080, cycle = BillingCycle.MONTHLY),
            subscription(id = 2, price = 5900, cycle = BillingCycle.YEARLY),
            subscription(id = 3, price = 300, cycle = BillingCycle.WEEKLY),
        )
        assertEquals(1080L + 491L + 1200L, PriceCalculator.monthlyTotal(list))
    }

    @Test
    fun yearlyTotal_isMonthlyTotalTimes12() {
        val list = listOf(
            subscription(id = 1, price = 1080, cycle = BillingCycle.MONTHLY),
            subscription(id = 2, price = 5900, cycle = BillingCycle.YEARLY),
        )
        assertEquals((1080L + 491L) * 12, PriceCalculator.yearlyTotal(list))
    }

    @Test
    fun totals_emptyList_isZero() {
        assertEquals(0L, PriceCalculator.monthlyTotal(emptyList()))
        assertEquals(0L, PriceCalculator.yearlyTotal(emptyList()))
    }

    @Test
    fun totals_largeValues_doNotOverflow() {
        val list = List(3) { subscription(id = it.toLong(), price = Int.MAX_VALUE, cycle = BillingCycle.WEEKLY) }
        assertEquals(Int.MAX_VALUE.toLong() * 4 * 3, PriceCalculator.monthlyTotal(list))
    }

    @Test
    fun formatYen_addsSymbolAndSeparators() {
        assertEquals("¥1,080", PriceCalculator.formatYen(1080))
        assertEquals("¥0", PriceCalculator.formatYen(0))
        assertEquals("¥1,234,567", PriceCalculator.formatYen(1234567L))
    }
}

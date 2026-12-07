package com.subscnote.domain.logic

import com.subscnote.domain.model.BillingCycle
import org.junit.Assert.assertEquals
import org.junit.Test
import java.time.LocalDate

class BillingDateRollerTest {
    private val today = LocalDate.of(2026, 12, 7)

    @Test
    fun futureDate_isUnchanged() {
        val date = LocalDate.of(2026, 12, 20)
        assertEquals(date, BillingDateRoller.rollForward(date, BillingCycle.MONTHLY, today))
    }

    @Test
    fun today_isUnchanged() {
        assertEquals(today, BillingDateRoller.rollForward(today, BillingCycle.WEEKLY, today))
    }

    @Test
    fun monthly_pastDate_rollsByOneMonth() {
        val date = LocalDate.of(2026, 11, 20)
        assertEquals(LocalDate.of(2026, 12, 20), BillingDateRoller.rollForward(date, BillingCycle.MONTHLY, today))
    }

    @Test
    fun monthly_farPastDate_rollsUntilTodayOrLater() {
        val date = LocalDate.of(2026, 3, 5)
        assertEquals(LocalDate.of(2027, 1, 5), BillingDateRoller.rollForward(date, BillingCycle.MONTHLY, today))
    }

    @Test
    fun monthly_landingOnToday_stopsAtToday() {
        val date = LocalDate.of(2026, 10, 7)
        assertEquals(today, BillingDateRoller.rollForward(date, BillingCycle.MONTHLY, today))
    }

    @Test
    fun monthly_endOfMonth_doesNotDrift() {
        val date = LocalDate.of(2026, 1, 31)
        val rolled = BillingDateRoller.rollForward(date, BillingCycle.MONTHLY, LocalDate.of(2026, 3, 15))
        assertEquals(LocalDate.of(2026, 3, 31), rolled)
    }

    @Test
    fun yearly_pastDate_rollsByYears() {
        val date = LocalDate.of(2024, 6, 1)
        assertEquals(LocalDate.of(2027, 6, 1), BillingDateRoller.rollForward(date, BillingCycle.YEARLY, today))
    }

    @Test
    fun yearly_leapDay_handled() {
        val date = LocalDate.of(2024, 2, 29)
        val rolled = BillingDateRoller.rollForward(date, BillingCycle.YEARLY, LocalDate.of(2025, 1, 1))
        assertEquals(LocalDate.of(2025, 2, 28), rolled)
    }

    @Test
    fun weekly_pastDate_rollsBy7Days() {
        val date = LocalDate.of(2026, 12, 1)
        assertEquals(LocalDate.of(2026, 12, 8), BillingDateRoller.rollForward(date, BillingCycle.WEEKLY, today))
    }

    @Test
    fun weekly_yesterday_rollsToSixDaysLater() {
        val date = today.minusDays(1)
        assertEquals(today.plusDays(6), BillingDateRoller.rollForward(date, BillingCycle.WEEKLY, today))
    }
}

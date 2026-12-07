package com.subscnote.data.repository

import com.subscnote.domain.model.BillingCycle
import com.subscnote.testutil.FakeSubscriptionRepository
import com.subscnote.testutil.subscription
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Test
import java.time.LocalDate

class RollOverRepositoryTest {
    private val today = LocalDate.of(2026, 12, 7)

    @Test
    fun rollOverPastDueDates_updatesOnlyPastRecords() = runTest {
        val repo = FakeSubscriptionRepository(
            listOf(
                subscription(id = 1, cycle = BillingCycle.MONTHLY, nextBillingDate = LocalDate.of(2026, 11, 1)),
                subscription(id = 2, cycle = BillingCycle.YEARLY, nextBillingDate = LocalDate.of(2025, 12, 1)),
                subscription(id = 3, cycle = BillingCycle.WEEKLY, nextBillingDate = LocalDate.of(2026, 12, 6)),
                subscription(id = 4, cycle = BillingCycle.MONTHLY, nextBillingDate = today),
            )
        )

        val count = repo.rollOverPastDueDates(today)

        assertEquals(3, count)
        val dates = repo.current.associate { it.id to it.nextBillingDate }
        assertEquals(LocalDate.of(2027, 1, 1), dates[1])
        assertEquals(LocalDate.of(2026, 12, 1).plusYears(1), dates[2])
        assertEquals(LocalDate.of(2026, 12, 13), dates[3])
        assertEquals(today, dates[4])
    }
}

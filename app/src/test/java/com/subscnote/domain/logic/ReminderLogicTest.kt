package com.subscnote.domain.logic

import com.subscnote.domain.model.BillingCycle
import com.subscnote.testutil.subscription
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.time.LocalDate

class ReminderLogicTest {
    private val today = LocalDate.of(2026, 12, 7)

    @Test
    fun notifies_whenDaysUntilMatches() {
        assertTrue(ReminderLogic.shouldNotify(subscription(nextBillingDate = today.plusDays(3), notifyDaysBefore = 3), today))
        assertTrue(ReminderLogic.shouldNotify(subscription(nextBillingDate = today, notifyDaysBefore = 0), today))
    }

    @Test
    fun doesNotNotify_whenDaysDiffer_orOff() {
        assertFalse(ReminderLogic.shouldNotify(subscription(nextBillingDate = today.plusDays(2), notifyDaysBefore = 3), today))
        assertFalse(ReminderLogic.shouldNotify(subscription(nextBillingDate = today, notifyDaysBefore = -1), today))
    }

    @Test
    fun weeklySevenDaysBefore_notifiesOnBillingDay_forFollowingRenewal() {
        val sub = subscription(cycle = BillingCycle.WEEKLY, nextBillingDate = today, notifyDaysBefore = 7)
        assertTrue(ReminderLogic.shouldNotify(sub, today))
        assertEquals(today.plusDays(7), ReminderLogic.targetBillingDate(sub, today))
        assertEquals("『Netflix』（¥1,490）の更新日があと7日です。", ReminderLogic.message(sub.copy(name = "Netflix", price = 1490), today))
    }

    @Test
    fun dueSubscriptions_filtersMatching() {
        val list = listOf(
            subscription(id = 1, nextBillingDate = today.plusDays(1), notifyDaysBefore = 1),
            subscription(id = 2, nextBillingDate = today.plusDays(7), notifyDaysBefore = 3),
            subscription(id = 3, nextBillingDate = today.plusDays(7), notifyDaysBefore = 7),
        )
        assertEquals(listOf(1L, 3L), ReminderLogic.dueSubscriptions(list, today).map { it.id })
    }

    @Test
    fun message_format() {
        val sub = subscription(name = "Netflix", price = 1490, nextBillingDate = today.plusDays(3))
        assertEquals("『Netflix』（¥1,490）の更新日があと3日です。", ReminderLogic.message(sub, today))
        val todaySub = subscription(name = "Spotify", price = 980, nextBillingDate = today)
        assertEquals("『Spotify』（¥980）の更新日が本日です。", ReminderLogic.message(todaySub, today))
    }
}

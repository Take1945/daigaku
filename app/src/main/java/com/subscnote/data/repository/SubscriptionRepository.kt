package com.subscnote.data.repository

import com.subscnote.domain.logic.BillingDateRoller
import com.subscnote.domain.model.Subscription
import kotlinx.coroutines.flow.Flow
import java.time.LocalDate

interface SubscriptionRepository {
    fun observeAll(): Flow<List<Subscription>>
    suspend fun getAll(): List<Subscription>
    suspend fun getById(id: Long): Subscription?
    suspend fun insert(subscription: Subscription): Long
    suspend fun update(subscription: Subscription)
    suspend fun updateAll(subscriptions: List<Subscription>)
    suspend fun delete(id: Long)

    /** 次回更新日が [today] より過去のものを繰り越して保存し、更新件数を返す。 */
    suspend fun rollOverPastDueDates(today: LocalDate): Int {
        val updated = getAll().mapNotNull { sub ->
            val rolled = BillingDateRoller.rollForward(sub.nextBillingDate, sub.billingCycle, today)
            if (rolled != sub.nextBillingDate) sub.copy(nextBillingDate = rolled) else null
        }
        if (updated.isNotEmpty()) updateAll(updated)
        return updated.size
    }
}

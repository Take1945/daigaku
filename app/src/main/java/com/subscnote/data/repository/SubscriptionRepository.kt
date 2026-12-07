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

    /** 次回更新日が [expected] のままの場合だけ [newDate] に書き換える（他の列は変更しない）。 */
    suspend fun updateNextBillingDate(id: Long, expected: LocalDate, newDate: LocalDate)
    suspend fun delete(id: Long)

    /** 次回更新日が [today] より過去のものを繰り越して保存し、更新件数を返す。 */
    suspend fun rollOverPastDueDates(today: LocalDate): Int {
        var count = 0
        getAll().forEach { sub ->
            val rolled = BillingDateRoller.rollForward(sub.nextBillingDate, sub.billingCycle, today)
            if (rolled != sub.nextBillingDate) {
                updateNextBillingDate(sub.id, sub.nextBillingDate, rolled)
                count++
            }
        }
        return count
    }
}

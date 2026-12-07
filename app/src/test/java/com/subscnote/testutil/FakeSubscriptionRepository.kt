package com.subscnote.testutil

import com.subscnote.data.repository.SubscriptionRepository
import com.subscnote.domain.model.Subscription
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import java.time.LocalDate

class FakeSubscriptionRepository(initial: List<Subscription> = emptyList()) : SubscriptionRepository {
    private val data = MutableStateFlow(initial)
    private var nextId = (initial.maxOfOrNull { it.id } ?: 0) + 1

    val current: List<Subscription> get() = data.value

    override fun observeAll(): Flow<List<Subscription>> = data
    override suspend fun getAll(): List<Subscription> = data.value
    override suspend fun getById(id: Long): Subscription? = data.value.firstOrNull { it.id == id }
    override suspend fun insert(subscription: Subscription): Long {
        val id = nextId++
        data.value = data.value + subscription.copy(id = id)
        return id
    }
    override suspend fun update(subscription: Subscription) {
        data.value = data.value.map { if (it.id == subscription.id) subscription else it }
    }
    override suspend fun updateNextBillingDate(id: Long, expected: LocalDate, newDate: LocalDate) {
        data.value = data.value.map {
            if (it.id == id && it.nextBillingDate == expected) it.copy(nextBillingDate = newDate) else it
        }
    }
    override suspend fun delete(id: Long) {
        data.value = data.value.filterNot { it.id == id }
    }
}

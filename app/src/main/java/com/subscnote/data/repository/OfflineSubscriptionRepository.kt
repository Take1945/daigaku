package com.subscnote.data.repository

import com.subscnote.data.local.SubscriptionDao
import com.subscnote.domain.logic.DateUtils
import com.subscnote.domain.model.Subscription
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import java.time.LocalDate
import java.time.ZoneId

class OfflineSubscriptionRepository(
    private val dao: SubscriptionDao,
    private val zoneProvider: () -> ZoneId = { ZoneId.systemDefault() },
) : SubscriptionRepository {

    override fun observeAll(): Flow<List<Subscription>> =
        dao.observeAll().map { list -> list.map { it.toDomain(zoneProvider()) } }

    override suspend fun getAll(): List<Subscription> = dao.getAll().map { it.toDomain(zoneProvider()) }

    override suspend fun getById(id: Long): Subscription? = dao.getById(id)?.toDomain(zoneProvider())

    override suspend fun insert(subscription: Subscription): Long =
        dao.insert(subscription.copy(id = 0).toEntity(zoneProvider()))

    override suspend fun update(subscription: Subscription) = dao.update(subscription.toEntity(zoneProvider()))

    override suspend fun updateNextBillingDate(id: Long, expected: LocalDate, newDate: LocalDate) {
        val zone = zoneProvider()
        dao.updateNextBillingDate(id, DateUtils.toEpochMillis(expected, zone), DateUtils.toEpochMillis(newDate, zone))
    }

    override suspend fun delete(id: Long) = dao.deleteById(id)
}

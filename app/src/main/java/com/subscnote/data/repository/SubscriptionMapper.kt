package com.subscnote.data.repository

import com.subscnote.data.local.SubscriptionEntity
import com.subscnote.domain.logic.DateUtils
import com.subscnote.domain.model.BillingCycle
import com.subscnote.domain.model.Category
import com.subscnote.domain.model.Subscription
import java.time.ZoneId

fun SubscriptionEntity.toDomain(zone: ZoneId): Subscription = Subscription(
    id = id,
    name = name,
    price = price,
    billingCycle = BillingCycle.fromValue(billingCycle),
    nextBillingDate = DateUtils.fromEpochMillis(nextBillingDate, zone),
    category = Category.fromValue(category),
    notifyDaysBefore = notifyDaysBefore,
    memo = memo,
    createdAt = createdAt,
)

fun Subscription.toEntity(zone: ZoneId): SubscriptionEntity = SubscriptionEntity(
    id = id,
    name = name,
    price = price,
    billingCycle = billingCycle.name,
    nextBillingDate = DateUtils.toEpochMillis(nextBillingDate, zone),
    category = category.name,
    notifyDaysBefore = notifyDaysBefore,
    memo = memo,
    createdAt = createdAt,
)

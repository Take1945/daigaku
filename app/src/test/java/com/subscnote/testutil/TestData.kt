package com.subscnote.testutil

import com.subscnote.domain.model.BillingCycle
import com.subscnote.domain.model.Category
import com.subscnote.domain.model.Subscription
import java.time.LocalDate

fun subscription(
    id: Long = 1,
    name: String = "Service$id",
    price: Int = 1000,
    cycle: BillingCycle = BillingCycle.MONTHLY,
    nextBillingDate: LocalDate = LocalDate.of(2026, 12, 10),
    category: Category = Category.ENTERTAINMENT,
    notifyDaysBefore: Int = 1,
    createdAt: Long = id,
) = Subscription(
    id = id,
    name = name,
    price = price,
    billingCycle = cycle,
    nextBillingDate = nextBillingDate,
    category = category,
    notifyDaysBefore = notifyDaysBefore,
    createdAt = createdAt,
)

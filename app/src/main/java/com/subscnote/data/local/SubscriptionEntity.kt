package com.subscnote.data.local

import androidx.room.ColumnInfo
import androidx.room.Entity
import androidx.room.PrimaryKey

@Entity(tableName = "subscriptions")
data class SubscriptionEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val name: String,
    val price: Int,
    val billingCycle: String,
    val nextBillingDate: Long,
    val category: String,
    val notifyDaysBefore: Int,
    @ColumnInfo(defaultValue = "") val memo: String = "",
    val createdAt: Long,
)

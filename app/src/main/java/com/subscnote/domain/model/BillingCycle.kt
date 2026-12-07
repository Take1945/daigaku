package com.subscnote.domain.model

enum class BillingCycle(val label: String, val unitLabel: String) {
    MONTHLY("月額", "月"),
    YEARLY("年額", "年"),
    WEEKLY("週間", "週");

    companion object {
        fun fromValue(value: String): BillingCycle =
            entries.firstOrNull { it.name == value } ?: MONTHLY
    }
}

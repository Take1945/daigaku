package com.subscnote.domain.model

object NotifyTiming {
    const val OFF = -1
    const val DEFAULT_DAYS_BEFORE = 1
    val options: List<Int> = listOf(0, 1, 3, 7)

    fun label(daysBefore: Int): String = when (daysBefore) {
        0 -> "当日"
        else -> "${daysBefore}日前"
    }
}

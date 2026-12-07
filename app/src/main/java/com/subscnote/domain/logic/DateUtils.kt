package com.subscnote.domain.logic

import java.time.Instant
import java.time.LocalDate
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.time.temporal.ChronoUnit

object DateUtils {
    private val displayFormatter: DateTimeFormatter = DateTimeFormatter.ofPattern("yyyy/MM/dd")

    fun today(zone: ZoneId = ZoneId.systemDefault()): LocalDate = LocalDate.now(zone)

    /** その日の 00:00:00 のエポックミリ秒 */
    fun toEpochMillis(date: LocalDate, zone: ZoneId = ZoneId.systemDefault()): Long =
        date.atStartOfDay(zone).toInstant().toEpochMilli()

    fun fromEpochMillis(millis: Long, zone: ZoneId = ZoneId.systemDefault()): LocalDate =
        Instant.ofEpochMilli(millis).atZone(zone).toLocalDate()

    fun daysUntil(date: LocalDate, today: LocalDate): Long = ChronoUnit.DAYS.between(today, date)

    fun format(date: LocalDate): String = date.format(displayFormatter)

    fun remainingLabel(date: LocalDate, today: LocalDate): String {
        val days = daysUntil(date, today)
        return when {
            days == 0L -> "今日更新"
            days > 0L -> "あと${days}日"
            else -> "${-days}日超過"
        }
    }
}

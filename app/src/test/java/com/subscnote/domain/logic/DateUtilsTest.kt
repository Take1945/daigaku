package com.subscnote.domain.logic

import org.junit.Assert.assertEquals
import org.junit.Test
import java.time.LocalDate
import java.time.ZoneId

class DateUtilsTest {
    private val tokyo = ZoneId.of("Asia/Tokyo")

    @Test
    fun epochMillis_roundTrip_isStartOfDay() {
        val date = LocalDate.of(2026, 12, 7)
        val millis = DateUtils.toEpochMillis(date, tokyo)
        assertEquals(date.atStartOfDay(tokyo).toInstant().toEpochMilli(), millis)
        assertEquals(date, DateUtils.fromEpochMillis(millis, tokyo))
    }

    @Test
    fun format_isYyyyMmDd() {
        assertEquals("2026/01/05", DateUtils.format(LocalDate.of(2026, 1, 5)))
    }

    @Test
    fun remainingLabel_variants() {
        val today = LocalDate.of(2026, 12, 7)
        assertEquals("今日更新", DateUtils.remainingLabel(today, today))
        assertEquals("あと3日", DateUtils.remainingLabel(today.plusDays(3), today))
    }
}

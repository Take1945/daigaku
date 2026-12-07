package com.subscnote.domain.logic

import com.subscnote.domain.model.BillingCycle
import java.time.LocalDate

object BillingDateRoller {

    /**
     * [date] が [today] より過去なら、[cycle] 単位で [today] 以降になるまで繰り越した日付を返す。
     * 月末日のずれを防ぐため、元の日付から n 周期分を毎回計算する。
     */
    fun rollForward(date: LocalDate, cycle: BillingCycle, today: LocalDate): LocalDate {
        if (!date.isBefore(today)) return date
        var periods = 1L
        var candidate = advance(date, cycle, periods)
        while (candidate.isBefore(today)) {
            periods++
            candidate = advance(date, cycle, periods)
        }
        return candidate
    }

    /** [date] の次の周期の更新日 */
    fun nextOccurrence(date: LocalDate, cycle: BillingCycle): LocalDate = advance(date, cycle, 1)

    private fun advance(date: LocalDate, cycle: BillingCycle, periods: Long): LocalDate = when (cycle) {
        BillingCycle.MONTHLY -> date.plusMonths(periods)
        BillingCycle.YEARLY -> date.plusYears(periods)
        BillingCycle.WEEKLY -> date.plusWeeks(periods)
    }
}

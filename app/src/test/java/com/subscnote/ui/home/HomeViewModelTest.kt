package com.subscnote.ui.home

import com.subscnote.domain.model.BillingCycle
import com.subscnote.domain.model.Category
import com.subscnote.domain.model.SortOrder
import com.subscnote.testutil.FakeSubscriptionRepository
import com.subscnote.testutil.MainDispatcherRule
import com.subscnote.testutil.subscription
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.launch
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import java.time.LocalDate

@OptIn(ExperimentalCoroutinesApi::class)
class HomeViewModelTest {
    @get:Rule
    val mainDispatcherRule = MainDispatcherRule()

    private val today = LocalDate.of(2026, 12, 7)

    @Test
    fun uiState_computesTotals_filters_sorts_andRollsOver() = runTest {
        val repo = FakeSubscriptionRepository(
            listOf(
                subscription(id = 1, price = 1080, category = Category.MUSIC, nextBillingDate = LocalDate.of(2026, 11, 20)),
                subscription(id = 2, price = 12000, cycle = BillingCycle.YEARLY, category = Category.CLOUD, nextBillingDate = LocalDate.of(2026, 12, 9)),
            )
        )
        val viewModel = HomeViewModel(repo) { today }
        backgroundScope.launch(UnconfinedTestDispatcher(testScheduler)) { viewModel.uiState.collect {} }

        val state = viewModel.uiState.first { !it.isLoading }
        assertEquals(1080L + 1000L, state.monthlyTotal)
        assertEquals((1080L + 1000L) * 12, state.yearlyTotal)
        // id=1 は 2026/12/20 に繰り越されるため、更新日が近い順では id=2 が先頭
        assertEquals(listOf(2L, 1L), state.subscriptions.map { it.id })
        assertEquals(LocalDate.of(2026, 12, 20), state.subscriptions.last().nextBillingDate)

        viewModel.selectCategory(Category.MUSIC)
        assertEquals(listOf(1L), viewModel.uiState.value.subscriptions.map { it.id })
        assertEquals(1080L + 1000L, viewModel.uiState.value.monthlyTotal)

        viewModel.selectCategory(null)
        viewModel.selectSortOrder(SortOrder.CREATED)
        assertEquals(listOf(1L, 2L), viewModel.uiState.value.subscriptions.map { it.id })
    }
}

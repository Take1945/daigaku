package com.subscnote.ui.addedit

import androidx.lifecycle.SavedStateHandle
import com.subscnote.domain.logic.SubscriptionValidator
import com.subscnote.domain.model.BillingCycle
import com.subscnote.domain.model.Category
import com.subscnote.domain.model.NotifyTiming
import com.subscnote.testutil.FakeSubscriptionRepository
import com.subscnote.testutil.MainDispatcherRule
import com.subscnote.testutil.subscription
import com.subscnote.ui.navigation.Destinations
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import java.time.LocalDate

class AddEditViewModelTest {
    @get:Rule
    val mainDispatcherRule = MainDispatcherRule()

    private val today = LocalDate.of(2026, 12, 7)

    private val notified = mutableListOf<Long>()

    private fun viewModel(repo: FakeSubscriptionRepository, id: Long? = null) = AddEditViewModel(
        SavedStateHandle(if (id != null) mapOf(Destinations.ARG_SUBSCRIPTION_ID to id) else emptyMap()),
        repo,
        todayProvider = { today },
        nowMillis = { 123L },
        notifyReminder = { sub, _ -> notified += sub.id },
    )

    @Test
    fun save_dueToday_notifiesImmediately() = runTest {
        val repo = FakeSubscriptionRepository()
        val vm = viewModel(repo)
        vm.onNameChange("Netflix")
        vm.onPriceChange("1490")
        vm.onNotifyDaysBeforeChange(0)
        vm.save()
        assertEquals(listOf(repo.current.single().id), notified)
    }

    @Test
    fun save_withPastDate_notifiesForUpcomingRenewalDueToday() = runTest {
        val repo = FakeSubscriptionRepository()
        val vm = viewModel(repo)
        vm.onNameChange("Netflix")
        vm.onPriceChange("1490")
        vm.onBillingCycleChange(BillingCycle.WEEKLY)
        vm.onNextBillingDateChange(today.minusDays(18))
        vm.onNotifyDaysBeforeChange(3)
        vm.save()
        assertEquals(listOf(repo.current.single().id), notified)
    }

    @Test
    fun save_notDueToday_doesNotNotify() = runTest {
        val repo = FakeSubscriptionRepository()
        val vm = viewModel(repo)
        vm.onNameChange("Netflix")
        vm.onPriceChange("1490")
        vm.onNotifyDaysBeforeChange(3)
        vm.save()
        assertTrue(notified.isEmpty())
    }

    @Test
    fun newMode_defaults() {
        val state = viewModel(FakeSubscriptionRepository()).uiState.value
        assertFalse(state.isEditMode)
        assertEquals(BillingCycle.MONTHLY, state.billingCycle)
        assertEquals(today, state.nextBillingDate)
    }

    @Test
    fun save_withInvalidInput_showsErrors_andDoesNotSave() = runTest {
        val repo = FakeSubscriptionRepository()
        val vm = viewModel(repo)
        vm.save()
        assertEquals(SubscriptionValidator.NAME_REQUIRED, vm.uiState.value.nameError)
        assertEquals(SubscriptionValidator.PRICE_REQUIRED, vm.uiState.value.priceError)
        assertTrue(repo.current.isEmpty())
    }

    @Test
    fun save_withPastedDecimalPrice_showsError_andDoesNotSave() = runTest {
        val repo = FakeSubscriptionRepository()
        val vm = viewModel(repo)
        vm.onNameChange("Netflix")
        vm.onPriceChange("¥1,480.00")
        vm.save()
        assertEquals(SubscriptionValidator.PRICE_INVALID, vm.uiState.value.priceError)
        assertTrue(repo.current.isEmpty())
    }

    @Test
    fun save_tappedTwice_insertsOnce() = runTest {
        val repo = FakeSubscriptionRepository()
        val vm = viewModel(repo)
        vm.onNameChange("Netflix")
        vm.onPriceChange("1490")
        vm.save()
        vm.save()
        assertEquals(1, repo.current.size)
    }

    @Test
    fun save_newSubscription_inserts() = runTest {
        val repo = FakeSubscriptionRepository()
        val vm = viewModel(repo)
        vm.onNameChange("Netflix")
        vm.onPriceChange("1,490")
        vm.onBillingCycleChange(BillingCycle.YEARLY)
        vm.onCategoryChange(Category.MUSIC)
        vm.onNotifyEnabledChange(false)
        vm.save()

        assertTrue(vm.uiState.value.isFinished)
        val saved = repo.current.single()
        assertEquals("Netflix", saved.name)
        assertEquals(1490, saved.price)
        assertEquals(BillingCycle.YEARLY, saved.billingCycle)
        assertEquals(NotifyTiming.OFF, saved.notifyDaysBefore)
        assertEquals(123L, saved.createdAt)
    }

    @Test
    fun editMode_loads_updates_andDeletes() = runTest {
        val repo = FakeSubscriptionRepository(listOf(subscription(id = 5, name = "Spotify", price = 980, notifyDaysBefore = 3, createdAt = 50)))
        val vm = viewModel(repo, 5)
        assertTrue(vm.uiState.value.isEditMode)
        assertEquals("Spotify", vm.uiState.value.name)
        assertEquals(3, vm.uiState.value.notifyDaysBefore)

        vm.onPriceChange("1080")
        vm.save()
        assertEquals(1080, repo.current.single().price)
        assertEquals(50L, repo.current.single().createdAt)

        val vm2 = viewModel(repo, 5)
        vm2.requestDelete()
        assertTrue(vm2.uiState.value.showDeleteDialog)
        vm2.confirmDelete()
        assertTrue(repo.current.isEmpty())
        assertTrue(vm2.uiState.value.isFinished)
    }
}

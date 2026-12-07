package com.subscnote.ui.addedit

import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.subscnote.data.repository.SubscriptionRepository
import com.subscnote.domain.logic.BillingDateRoller
import com.subscnote.domain.logic.DateUtils
import com.subscnote.domain.logic.ReminderLogic
import com.subscnote.domain.logic.SubscriptionValidator
import com.subscnote.domain.model.BillingCycle
import com.subscnote.domain.model.Category
import com.subscnote.domain.model.NotifyTiming
import com.subscnote.domain.model.Subscription
import com.subscnote.ui.navigation.Destinations
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import java.time.LocalDate

data class AddEditUiState(
    val isEditMode: Boolean = false,
    val isLoading: Boolean = false,
    val name: String = "",
    val priceText: String = "",
    val billingCycle: BillingCycle = BillingCycle.MONTHLY,
    val nextBillingDate: LocalDate = LocalDate.now(),
    val category: Category = Category.ENTERTAINMENT,
    val notifyEnabled: Boolean = true,
    val notifyDaysBefore: Int = NotifyTiming.DEFAULT_DAYS_BEFORE,
    val memo: String = "",
    val nameError: String? = null,
    val priceError: String? = null,
    val showDeleteDialog: Boolean = false,
    val isSaving: Boolean = false,
    val isFinished: Boolean = false,
)

class AddEditViewModel(
    savedStateHandle: SavedStateHandle,
    private val repository: SubscriptionRepository,
    private val todayProvider: () -> LocalDate = { DateUtils.today() },
    private val nowMillis: () -> Long = { System.currentTimeMillis() },
    private val notifyReminder: (Subscription, LocalDate) -> Unit = { _, _ -> },
) : ViewModel() {

    private val subscriptionId: Long =
        savedStateHandle.get<Long>(Destinations.ARG_SUBSCRIPTION_ID) ?: Destinations.NO_ID

    private var original: Subscription? = null

    private val _uiState = MutableStateFlow(
        AddEditUiState(
            isEditMode = subscriptionId != Destinations.NO_ID,
            isLoading = subscriptionId != Destinations.NO_ID,
            nextBillingDate = todayProvider(),
        )
    )
    val uiState: StateFlow<AddEditUiState> = _uiState.asStateFlow()

    init {
        if (subscriptionId != Destinations.NO_ID) {
            viewModelScope.launch {
                val sub = repository.getById(subscriptionId)
                original = sub
                _uiState.update { state ->
                    if (sub == null) {
                        state.copy(isLoading = false, isEditMode = false)
                    } else {
                        state.copy(
                            isLoading = false,
                            name = sub.name,
                            priceText = sub.price.toString(),
                            billingCycle = sub.billingCycle,
                            nextBillingDate = sub.nextBillingDate,
                            category = sub.category,
                            notifyEnabled = sub.isNotificationEnabled,
                            notifyDaysBefore = if (sub.isNotificationEnabled) {
                                sub.notifyDaysBefore
                            } else {
                                NotifyTiming.DEFAULT_DAYS_BEFORE
                            },
                            memo = sub.memo,
                        )
                    }
                }
            }
        }
    }

    fun onNameChange(value: String) = _uiState.update { it.copy(name = value, nameError = null) }

    fun onPriceChange(value: String) {
        val cleaned = value.filterNot { it in IGNORED_PRICE_CHARS || it.isWhitespace() }
        _uiState.update { it.copy(priceText = cleaned, priceError = null) }
    }

    fun onBillingCycleChange(value: BillingCycle) = _uiState.update { it.copy(billingCycle = value) }

    fun onNextBillingDateChange(value: LocalDate) = _uiState.update { it.copy(nextBillingDate = value) }

    fun onCategoryChange(value: Category) = _uiState.update { it.copy(category = value) }

    fun onNotifyEnabledChange(value: Boolean) = _uiState.update { it.copy(notifyEnabled = value) }

    fun onNotifyDaysBeforeChange(value: Int) = _uiState.update { it.copy(notifyDaysBefore = value) }

    fun onMemoChange(value: String) = _uiState.update { it.copy(memo = value) }

    fun save() {
        val state = _uiState.value
        if (state.isSaving || state.isFinished) return
        val result = SubscriptionValidator.validate(state.name, state.priceText)
        if (!result.isValid) {
            _uiState.update { it.copy(nameError = result.nameError, priceError = result.priceError) }
            return
        }
        val subscription = Subscription(
            id = original?.id ?: 0,
            name = state.name.trim(),
            price = SubscriptionValidator.parsePrice(state.priceText) ?: 0,
            billingCycle = state.billingCycle,
            nextBillingDate = state.nextBillingDate,
            category = state.category,
            notifyDaysBefore = if (state.notifyEnabled) state.notifyDaysBefore else NotifyTiming.OFF,
            memo = state.memo.trim(),
            createdAt = original?.createdAt ?: nowMillis(),
        )
        _uiState.update { it.copy(isSaving = true) }
        viewModelScope.launch {
            val saved = original?.let {
                repository.update(subscription)
                subscription
            } ?: subscription.copy(id = repository.insert(subscription))
            notifyIfDueToday(saved)
            _uiState.update { it.copy(isFinished = true) }
        }
    }

    /** その日の定期チェック後に保存された場合でも、今日が通知日なら取りこぼさないよう即時通知する。 */
    private fun notifyIfDueToday(saved: Subscription) {
        val prev = original
        val reminderChanged = prev == null ||
            prev.nextBillingDate != saved.nextBillingDate ||
            prev.billingCycle != saved.billingCycle ||
            prev.notifyDaysBefore != saved.notifyDaysBefore
        val today = todayProvider()
        val upcoming = saved.copy(
            nextBillingDate = BillingDateRoller.rollForward(saved.nextBillingDate, saved.billingCycle, today)
        )
        if (reminderChanged && ReminderLogic.shouldNotify(upcoming, today)) notifyReminder(upcoming, today)
    }

    fun requestDelete() = _uiState.update { it.copy(showDeleteDialog = true) }

    fun dismissDelete() = _uiState.update { it.copy(showDeleteDialog = false) }

    fun confirmDelete() {
        val target = original ?: return
        if (_uiState.value.isSaving || _uiState.value.isFinished) return
        _uiState.update { it.copy(isSaving = true) }
        viewModelScope.launch {
            repository.delete(target.id)
            _uiState.update { it.copy(showDeleteDialog = false, isFinished = true) }
        }
    }

    private companion object {
        const val IGNORED_PRICE_CHARS = ",，¥￥"
    }
}

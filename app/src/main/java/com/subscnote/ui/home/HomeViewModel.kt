package com.subscnote.ui.home

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.subscnote.data.repository.SubscriptionRepository
import com.subscnote.domain.logic.DateUtils
import com.subscnote.domain.logic.PriceCalculator
import com.subscnote.domain.logic.SubscriptionSorter
import com.subscnote.domain.model.Category
import com.subscnote.domain.model.SortOrder
import com.subscnote.domain.model.Subscription
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import java.time.LocalDate

data class HomeUiState(
    val subscriptions: List<Subscription> = emptyList(),
    val monthlyTotal: Long = 0,
    val yearlyTotal: Long = 0,
    val selectedCategory: Category? = null,
    val sortOrder: SortOrder = SortOrder.NEXT_BILLING_DATE,
    val today: LocalDate = LocalDate.now(),
    val hasAnySubscription: Boolean = false,
    val isLoading: Boolean = true,
)

class HomeViewModel(
    private val repository: SubscriptionRepository,
    private val todayProvider: () -> LocalDate = { DateUtils.today() },
) : ViewModel() {

    private val selectedCategory = MutableStateFlow<Category?>(null)
    private val sortOrder = MutableStateFlow(SortOrder.NEXT_BILLING_DATE)

    val uiState: StateFlow<HomeUiState> = combine(
        repository.observeAll(),
        selectedCategory,
        sortOrder,
    ) { all, category, order ->
        HomeUiState(
            subscriptions = SubscriptionSorter.sort(SubscriptionSorter.filter(all, category), order),
            monthlyTotal = PriceCalculator.monthlyTotal(all),
            yearlyTotal = PriceCalculator.yearlyTotal(all),
            selectedCategory = category,
            sortOrder = order,
            today = todayProvider(),
            hasAnySubscription = all.isNotEmpty(),
            isLoading = false,
        )
    }.stateIn(
        scope = viewModelScope,
        started = SharingStarted.WhileSubscribed(5_000),
        initialValue = HomeUiState(today = todayProvider()),
    )

    init {
        viewModelScope.launch {
            repository.rollOverPastDueDates(todayProvider())
        }
    }

    fun selectCategory(category: Category?) {
        selectedCategory.value = category
    }

    fun selectSortOrder(order: SortOrder) {
        sortOrder.value = order
    }
}

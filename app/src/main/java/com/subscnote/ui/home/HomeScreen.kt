package com.subscnote.ui.home

import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FloatingActionButton
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.ScrollableTabRow
import androidx.compose.material3.Surface
import androidx.compose.material3.Tab
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import com.subscnote.domain.logic.DateUtils
import com.subscnote.domain.logic.PriceCalculator
import com.subscnote.domain.model.Category
import com.subscnote.domain.model.SortOrder
import com.subscnote.domain.model.Subscription
import com.subscnote.ui.AppViewModelProvider
import com.subscnote.ui.components.CategoryIcon
import java.time.LocalDate

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun HomeScreen(
    onAddClick: () -> Unit,
    onItemClick: (Long) -> Unit,
    onSettingsClick: () -> Unit,
    viewModel: HomeViewModel = viewModel(factory = AppViewModelProvider.Factory),
) {
    val uiState by viewModel.uiState.collectAsStateWithLifecycle()

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("SubscNote", fontWeight = FontWeight.Bold) },
                actions = {
                    IconButton(onClick = onSettingsClick) {
                        Icon(Icons.Filled.Settings, contentDescription = "設定")
                    }
                },
            )
        },
        floatingActionButton = {
            FloatingActionButton(onClick = onAddClick) {
                Icon(Icons.Filled.Add, contentDescription = "サブスクを追加")
            }
        },
    ) { innerPadding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding)
        ) {
            SummaryCard(
                monthlyTotal = uiState.monthlyTotal,
                yearlyTotal = uiState.yearlyTotal,
                modifier = Modifier.padding(horizontal = 16.dp, vertical = 8.dp),
            )
            CategoryTabs(
                selected = uiState.selectedCategory,
                onSelect = viewModel::selectCategory,
            )
            SortSelector(
                selected = uiState.sortOrder,
                onSelect = viewModel::selectSortOrder,
            )
            HorizontalDivider()
            if (uiState.subscriptions.isEmpty() && !uiState.isLoading) {
                EmptyPlaceholder(
                    message = if (uiState.hasAnySubscription) {
                        "このカテゴリのサブスクはまだありません"
                    } else {
                        "まだサブスクが登録されていません。\n右下の「＋」ボタンから登録しましょう。"
                    }
                )
            } else {
                LazyColumn(
                    contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 8.dp, bottom = 88.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                    modifier = Modifier.fillMaxSize(),
                ) {
                    items(uiState.subscriptions, key = { it.id }) { subscription ->
                        SubscriptionItem(
                            subscription = subscription,
                            today = uiState.today,
                            onClick = { onItemClick(subscription.id) },
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun SummaryCard(monthlyTotal: Long, yearlyTotal: Long, modifier: Modifier = Modifier) {
    Card(
        modifier = modifier.fillMaxWidth(),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.primaryContainer),
    ) {
        Row(modifier = Modifier.padding(16.dp)) {
            SummaryValue(label = "今月の支払合計", value = PriceCalculator.formatYen(monthlyTotal), Modifier.weight(1f))
            SummaryValue(label = "年間の支払予測", value = PriceCalculator.formatYen(yearlyTotal), Modifier.weight(1f))
        }
    }
}

@Composable
private fun SummaryValue(label: String, value: String, modifier: Modifier = Modifier) {
    Column(modifier = modifier) {
        Text(
            text = label,
            style = MaterialTheme.typography.labelLarge,
            color = MaterialTheme.colorScheme.onPrimaryContainer,
        )
        Text(
            text = value,
            style = MaterialTheme.typography.headlineSmall,
            fontWeight = FontWeight.Bold,
            color = MaterialTheme.colorScheme.onPrimaryContainer,
        )
    }
}

@Composable
private fun CategoryTabs(selected: Category?, onSelect: (Category?) -> Unit) {
    val tabs: List<Category?> = listOf(null) + Category.entries
    val selectedIndex = tabs.indexOf(selected).coerceAtLeast(0)
    ScrollableTabRow(selectedTabIndex = selectedIndex, edgePadding = 8.dp) {
        tabs.forEachIndexed { index, category ->
            Tab(
                selected = index == selectedIndex,
                onClick = { onSelect(category) },
                text = { Text(category?.label ?: "すべて") },
            )
        }
    }
}

@Composable
private fun SortSelector(selected: SortOrder, onSelect: (SortOrder) -> Unit) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .horizontalScroll(rememberScrollState())
            .padding(horizontal = 16.dp, vertical = 4.dp),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        SortOrder.entries.forEach { order ->
            FilterChip(
                selected = order == selected,
                onClick = { onSelect(order) },
                label = { Text(order.label) },
            )
        }
    }
}

@Composable
private fun EmptyPlaceholder(message: String) {
    Box(
        modifier = Modifier
            .fillMaxSize()
            .padding(32.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            text = message,
            textAlign = TextAlign.Center,
            style = MaterialTheme.typography.bodyLarge,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
    }
}

@Composable
private fun SubscriptionItem(subscription: Subscription, today: LocalDate, onClick: () -> Unit) {
    Card(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick),
    ) {
        Row(
            modifier = Modifier.padding(12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            CategoryIcon(category = subscription.category)
            Spacer(Modifier.width(12.dp))
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    text = subscription.name,
                    style = MaterialTheme.typography.titleMedium,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
                Text(
                    text = "${PriceCalculator.formatYen(subscription.price)} / ${subscription.billingCycle.unitLabel}",
                    style = MaterialTheme.typography.bodyMedium,
                )
                Text(
                    text = "次回更新日：${DateUtils.format(subscription.nextBillingDate)}",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
            Spacer(Modifier.width(8.dp))
            RemainingDaysBadge(date = subscription.nextBillingDate, today = today)
        }
    }
}

@Composable
private fun RemainingDaysBadge(date: LocalDate, today: LocalDate) {
    val days = DateUtils.daysUntil(date, today)
    val (container, content) = when {
        days <= 0L -> MaterialTheme.colorScheme.error to MaterialTheme.colorScheme.onError
        days <= 3L -> MaterialTheme.colorScheme.tertiaryContainer to MaterialTheme.colorScheme.onTertiaryContainer
        else -> MaterialTheme.colorScheme.secondaryContainer to MaterialTheme.colorScheme.onSecondaryContainer
    }
    Surface(color = container, contentColor = content, shape = RoundedCornerShape(12.dp)) {
        Text(
            text = DateUtils.remainingLabel(date, today),
            style = MaterialTheme.typography.labelMedium,
            modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp),
        )
    }
}

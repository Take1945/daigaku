package com.subscnote.ui.navigation

import androidx.compose.runtime.Composable
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import com.subscnote.ui.addedit.AddEditScreen
import com.subscnote.ui.home.HomeScreen
import com.subscnote.ui.settings.SettingsScreen

object Destinations {
    const val HOME = "home"
    const val SETTINGS = "settings"
    const val ARG_SUBSCRIPTION_ID = "subscriptionId"
    const val NO_ID = -1L
    const val ADD_EDIT = "add_edit?$ARG_SUBSCRIPTION_ID={$ARG_SUBSCRIPTION_ID}"

    fun addEdit(subscriptionId: Long? = null): String =
        if (subscriptionId == null) "add_edit" else "add_edit?$ARG_SUBSCRIPTION_ID=$subscriptionId"
}

@Composable
fun SubscNoteNavHost() {
    val navController = rememberNavController()
    NavHost(navController = navController, startDestination = Destinations.HOME) {
        composable(Destinations.HOME) {
            HomeScreen(
                onAddClick = { navController.navigate(Destinations.addEdit()) },
                onItemClick = { id -> navController.navigate(Destinations.addEdit(id)) },
                onSettingsClick = { navController.navigate(Destinations.SETTINGS) },
            )
        }
        composable(
            route = Destinations.ADD_EDIT,
            arguments = listOf(
                navArgument(Destinations.ARG_SUBSCRIPTION_ID) {
                    type = NavType.LongType
                    defaultValue = Destinations.NO_ID
                }
            )
        ) {
            AddEditScreen(onNavigateBack = { navController.popBackStack() })
        }
        composable(Destinations.SETTINGS) {
            SettingsScreen(onNavigateBack = { navController.popBackStack() })
        }
    }
}

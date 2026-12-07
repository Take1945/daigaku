package com.subscnote

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import com.subscnote.ui.navigation.SubscNoteNavHost
import com.subscnote.ui.theme.SubscNoteTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            SubscNoteTheme {
                SubscNoteNavHost()
            }
        }
    }
}

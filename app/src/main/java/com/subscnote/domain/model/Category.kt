package com.subscnote.domain.model

enum class Category(val label: String, val colorArgb: Long) {
    ENTERTAINMENT("エンタメ", 0xFFE53935),
    MUSIC("音楽", 0xFF8E24AA),
    CLOUD("クラウド", 0xFF1E88E5),
    WORK("仕事", 0xFF00897B),
    LIFE("生活", 0xFFFB8C00),
    OTHER("その他", 0xFF757575);

    companion object {
        fun fromValue(value: String): Category =
            entries.firstOrNull { it.name == value || it.label == value } ?: OTHER
    }
}

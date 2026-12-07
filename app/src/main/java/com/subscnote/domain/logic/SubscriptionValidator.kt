package com.subscnote.domain.logic

object SubscriptionValidator {
    const val NAME_REQUIRED = "サービス名を入力してください"
    const val PRICE_REQUIRED = "金額を入力してください"
    const val PRICE_INVALID = "0以上の整数を入力してください"

    data class Result(val nameError: String?, val priceError: String?) {
        val isValid: Boolean get() = nameError == null && priceError == null
    }

    fun validate(name: String, priceText: String): Result {
        val nameError = if (name.isBlank()) NAME_REQUIRED else null
        val priceError = when {
            priceText.isBlank() -> PRICE_REQUIRED
            parsePrice(priceText) == null -> PRICE_INVALID
            else -> null
        }
        return Result(nameError, priceError)
    }

    fun parsePrice(priceText: String): Int? {
        val trimmed = priceText.trim()
        if (trimmed.isEmpty() || !trimmed.all { it.isDigit() }) return null
        return trimmed.toIntOrNull()?.takeIf { it >= 0 }
    }
}

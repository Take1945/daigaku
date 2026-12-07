package com.subscnote.domain.model

enum class SortOrder(val label: String) {
    NEXT_BILLING_DATE("更新日が近い順"),
    PRICE_DESC("金額が高い順"),
    CREATED("登録順"),
}

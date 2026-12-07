package com.subscnote.domain.logic

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class SubscriptionValidatorTest {
    @Test
    fun valid_input() {
        assertTrue(SubscriptionValidator.validate("Netflix", "0").isValid)
        assertTrue(SubscriptionValidator.validate("Netflix", "1490").isValid)
    }

    @Test
    fun blank_name_isError() {
        val result = SubscriptionValidator.validate("  ", "100")
        assertEquals(SubscriptionValidator.NAME_REQUIRED, result.nameError)
        assertNull(result.priceError)
    }

    @Test
    fun price_errors() {
        assertEquals(SubscriptionValidator.PRICE_REQUIRED, SubscriptionValidator.validate("a", "").priceError)
        assertEquals(SubscriptionValidator.PRICE_INVALID, SubscriptionValidator.validate("a", "-1").priceError)
        assertEquals(SubscriptionValidator.PRICE_INVALID, SubscriptionValidator.validate("a", "1.5").priceError)
        assertEquals(SubscriptionValidator.PRICE_INVALID, SubscriptionValidator.validate("a", "99999999999").priceError)
    }
}

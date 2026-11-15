package com.example.apphear.remote

import com.example.apphear.domain.texttoasl.AslAnimationAsset.Type
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class TwoDeviceSignPlanTest {
    @Test
    fun planListsEachClipWithItsSourceFile() {
        val json = TwoDeviceSignPlan.encode(listOf(
            TwoDeviceSignPlan.Step("resident-avatar.glb", "SIGN_HELLO", Type.WORD, "hello"),
            TwoDeviceSignPlan.Step("fingerspelling-avatar.glb", null, Type.LETTER, "m"),
        ), listOf("x\"y"))
        assertEquals("{\"s\":[{\"a\":\"resident-avatar.glb\",\"n\":\"SIGN_HELLO\",\"t\":\"WORD\",\"w\":\"hello\"}," +
            "{\"a\":\"fingerspelling-avatar.glb\",\"n\":null,\"t\":\"LETTER\",\"w\":\"m\"}],\"u\":[\"x\\\"y\"]}", json)
    }

    @Test
    fun quotesControlCharacters() {
        assertEquals("\"a\\\\b\\u000a\"", TwoDeviceSignPlan.quote("a\\b\n"))
    }

    @Test
    fun nothingToSignOrTooLongMeansNoPlan() {
        assertNull(TwoDeviceSignPlan.encode(emptyList(), listOf("xyz")))
        val many = List(400) { TwoDeviceSignPlan.Step("fingerspelling-avatar.glb", "SIGN_LETTER_A", Type.LETTER, "a") }
        assertNull(TwoDeviceSignPlan.encode(many, emptyList()))
    }
}

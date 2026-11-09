package com.example.apphear.demo

import com.example.apphear.perceptionvnext.PhoneRawObservation
import com.google.gson.JsonParser
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class DemoTraceFormatTest {
    private fun observation(index: Int, timestampMs: Double, x: Float): PhoneRawObservation {
        val handXy = Array(2) { FloatArray(42) }
        handXy[0][0] = x
        handXy[0][1] = 123.456f
        handXy[1][0] = Float.NaN
        val valid = Array(2) { BooleanArray(21) }
        valid[0][0] = true
        return PhoneRawObservation(
            sourceIndex = index, timestampMs = timestampMs, sourceWidth = 480, sourceHeight = 640,
            handXy = handXy, handJointValid = valid, handProposalSupport = Array(2) { FloatArray(21) },
            handPresence = floatArrayOf(0.915f, Float.NaN), handObserved = booleanArrayOf(true, false),
            handProposalPresent = booleanArrayOf(true, false), handRoiCenterSide = Array(2) { FloatArray(3) },
            bodyXy = FloatArray(16) { it * 10f }, bodySupport = FloatArray(8) { 0.5f },
            bodyValid = BooleanArray(8) { it < 6 }, bodyAvailable = true,
        )
    }

    @Test
    fun frameLineIsValidJsonWithAllLandmarks() {
        val line = DemoTraceFormat.frame(observation(7, 1234.56, 200.04f), "sign", 3)
        val row = JsonParser.parseString(line).asJsonObject
        assertEquals("f", row["type"].asString)
        assertEquals(7, row["i"].asInt)
        assertEquals(1234.6, row["t"].asDouble, 1e-9)
        assertEquals("sign", row["turn"].asString)
        assertEquals(3, row["k"].asInt)
        val hand = row["hand"].asJsonArray
        assertEquals(2, hand.size())
        assertEquals(42, hand[0].asJsonArray.size())
        assertEquals(200.0, hand[0].asJsonArray[0].asDouble, 1e-9)
        assertEquals(123.5, hand[0].asJsonArray[1].asDouble, 1e-9)
        assertTrue(hand[1].asJsonArray[0].isJsonNull) // NaN never breaks the line
        assertEquals("100000000000000000000", row["hv"].asJsonArray[0].asString)
        assertEquals(listOf(1, 0), row["ho"].asJsonArray.map { it.asInt })
        assertEquals(0.92, row["hp"].asJsonArray[0].asDouble, 1e-9)
        assertEquals(16, row["body"].asJsonArray.size())
        assertEquals("11111100", row["bv"].asString)
    }

    @Test
    fun eventFieldsAreEscaped() {
        val line = DemoTraceFormat.obj("type" to "event", "question" to "What's \"your\"\ncourse?", "signs" to 3,
            "spell" to false, "none" to null)
        val row = JsonParser.parseString(line).asJsonObject
        assertEquals("What's \"your\"\ncourse?", row["question"].asString)
        assertEquals(3, row["signs"].asInt)
        assertEquals(false, row["spell"].asBoolean)
        assertTrue(row["none"].isJsonNull)
    }

    /** Writes a small sample recording for tools/guided_demo/traces.py (build/demo_trace_sample.jsonl). */
    @Test
    fun sampleRecordingForTheSummaryTool() {
        val lines = mutableListOf(DemoTraceFormat.obj("type" to "session", "schema" to 1, "signer" to "TEST",
            "device" to "host", "started_ms" to 0L, "pace" to "normal"))
        lines += DemoTraceFormat.obj("type" to "event", "name" to "turn", "turn" to "sign", "k" to 1,
            "question" to "What course are you taking?", "answer" to "I am taking Information Technology.",
            "gloss" to "ME LEARN FS:IT", "signs" to 3, "spell" to false, "pace" to "normal")
        for (i in 0 until 30) lines += DemoTraceFormat.frame(observation(i, i * 111.0, 100f + i), "sign", 1)
        lines += DemoTraceFormat.obj("type" to "event", "name" to "sign_end", "k" to 1, "reason" to "signed")
        File("build/demo_trace_sample.jsonl").apply { parentFile.mkdirs() }.writeText(lines.joinToString("\n") + "\n")
    }
}

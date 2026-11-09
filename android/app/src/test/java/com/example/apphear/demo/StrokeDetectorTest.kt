package com.example.apphear.demo

import com.google.gson.JsonParser
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class StrokeDetectorTest {
    private fun policy(o: com.google.gson.JsonObject) = StrokePolicy(o["distance"].asDouble, o["back"].asDouble,
        o["hold_ms"].asDouble, o["hold_radius"].asDouble, o["refractory_ms"].asDouble, o["smooth_ms"].asDouble)

    /** Same strokes, frame for frame, as tools/guided_demo/strokes.py (fixture written by its `parity`). */
    @Test
    fun matchesPythonReference() {
        val fixture = javaClass.classLoader!!.getResource("guided_demo/stroke_parity.json")!!.readText()
        val cases = JsonParser.parseString(fixture).asJsonObject["cases"].asJsonArray
        var strokes = 0
        cases.forEachIndexed { c, element ->
            val case = element.asJsonObject
            val detector = StrokeDetector(policy(case["policy"].asJsonObject))
            val height = case["height"].asInt
            val expected = case["fired"].asJsonArray.map { it.asBoolean }
            case["frames"].asJsonArray.forEachIndexed { i, frameElement ->
                val frame = frameElement.asJsonObject
                val body = frame["body"].asJsonArray.map { it.asFloat }.toFloatArray()
                val valid = frame["valid"].asJsonArray.map { it.asBoolean }.toBooleanArray()
                val fired = detector.frame(frame["t"].asDouble, body, valid, height)
                assertEquals("case $c frame $i", expected[i], fired)
                if (fired) strokes++
            }
        }
        assertTrue("fixture exercises strokes", strokes >= 5)
    }

    @Test
    fun shippedPolicyParsesAndMatchesReferenceDefaults() {
        val text = File("src/main/assets/${StrokePolicy.ASSET}").readText()
        val shipped = JsonParser.parseString(text).asJsonObject["policy"].asJsonObject
        val fixture = JsonParser.parseString(javaClass.classLoader!!.getResource("guided_demo/stroke_parity.json")!!
            .readText()).asJsonObject["cases"].asJsonArray[0].asJsonObject["policy"].asJsonObject
        assertEquals(policy(fixture), policy(shipped)) // case 0 uses the Python defaults = the shipped policy
    }

    @Test
    fun armsDownNeverCounts() {
        val detector = StrokeDetector(policy(JsonParser.parseString(
            File("src/main/assets/${StrokePolicy.ASSET}").readText()).asJsonObject["policy"].asJsonObject))
        val valid = BooleanArray(8) { true }
        var count = 0
        for (i in 0 until 80) {
            // Wrists swing widely but stay below the elbows (picking up / holding the phone low).
            val x = 160f + 60f * kotlin.math.sin(i * 0.7f)
            val body = floatArrayOf(200f, 300f, 120f, 300f, 215f, 380f, 105f, 380f, x, 460f, x - 40f, 470f,
                190f, 520f, 130f, 520f)
            if (detector.frame(i * 100.0, body, valid, 640)) count++
        }
        assertEquals(0, count)
    }
}

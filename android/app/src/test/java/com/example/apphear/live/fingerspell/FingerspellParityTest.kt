package com.example.apphear.live.fingerspell

// Copied from AppHear Live (I:/AppHearLive/repo @ 3283210). V3 changes: package; fixture in live_parity/ (git-ignored).

import com.example.apphear.live.core.LandmarkFrame
import com.google.gson.JsonArray
import com.google.gson.JsonObject
import com.google.gson.JsonParser
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import kotlin.math.abs

/**
 * The Kotlin engine must make the same decisions as the Python twin (`ml/fingerspell/core.py`) on
 * recorded MediaPipe landmarks of held-out FSboard signers: signing hand, static letter, movement,
 * the resampled motion segments (within tolerance) and every committed event. Model outputs come
 * from the fixture (Python TFLite), in call order. Fixture: `python -m fingerspell.export`.
 */
class FingerspellParityTest {
    private fun fixture(): JsonObject? = javaClass.classLoader!!.getResource("live_parity/fingerspell_parity_fixture.json")
        ?.readText()?.let { JsonParser.parseString(it).asJsonObject }

    private fun floats(a: JsonArray) = FloatArray(a.size()) { a[it].asFloat }

    @Test
    fun kotlinEngineMatchesPython() {
        val root = fixture()
        assumeTrue("parity fixture not generated", root != null)
        root!!
        val tol = root["tolerance"].asDouble
        val cases = root["cases"].asJsonArray.map { it.asJsonObject }
        assertTrue(cases.isNotEmpty())
        var totalEvents = 0
        var totalSegments = 0
        for (c in cases) {
            val name = c["name"].asString
            val staticProbs = c["static_probabilities"].asJsonArray.map { floats(it.asJsonArray) }
            val segments = c["segments"].asJsonArray.map { it.asJsonObject }
            var si = 0
            var mi = 0
            val static = StaticLetterClassifier { staticProbs[si++] }
            val motion = MotionLetterClassifier { frames ->
                val seg = segments[mi++]
                val exp = seg["frames"].asJsonArray
                assertEquals(exp.size(), frames.size)
                var worst = 0.0
                for (k in frames.indices) {
                    val row = floats(exp[k].asJsonArray)
                    for (j in row.indices) worst = maxOf(worst, abs(row[j] - frames[k][j]).toDouble())
                }
                assertTrue("$name segment $mi resample max diff $worst", worst <= tol * 100) // pixels
                floats(seg["probabilities"].asJsonArray)
            }
            val engine = FingerspellEngine(static, motion, MotionConfig(), StabilizerConfig())
            for ((k, f) in c["frames"].asJsonArray.map { it.asJsonObject }.withIndex()) {
                val hands = f["hands"].asJsonArray.map { if (it.isJsonNull) null else floats(it.asJsonArray) }.toTypedArray()
                val frame = LandmarkFrame(f["t_ms"].asLong, 360, 640, hands, FloatArray(2), FloatArray(16), FloatArray(8))
                val o = engine.onFrame(frame)
                val where = "$name frame $k t=${f["t_ms"].asLong}"
                assertEquals(where, f["side"].takeIf { !it.isJsonNull }?.asInt, o.side)
                assertEquals(where, f["letter"].takeIf { !it.isJsonNull }?.asString, o.letter)
                assertEquals(where, f["moving"].asBoolean, o.moving)
                val expected = f["events"].asJsonArray.map { e ->
                    val a = e.asJsonArray
                    when (a[0].asString) {
                        "letter" -> FingerspellEvent.Letter(a[1].asString)
                        "replace" -> FingerspellEvent.ReplaceLast(a[1].asString)
                        else -> FingerspellEvent.Space
                    }
                }
                assertEquals(where, expected, o.events)
                totalEvents += expected.size
            }
            assertEquals("$name static calls", staticProbs.size, si)
            assertEquals("$name motion calls", segments.size, mi)
            totalSegments += segments.size
        }
        assertTrue("fixture must exercise commits", totalEvents > 0)
        assertTrue("fixture must exercise the motion model", totalSegments > 0)
    }
}

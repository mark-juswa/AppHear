package com.example.apphear.live.fingerspell

import com.example.apphear.live.core.LandmarkFrame
import com.google.gson.JsonArray
import com.google.gson.JsonObject
import com.google.gson.JsonParser
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test

/**
 * The precision-first hold decoder (StabilizerConfig precision options) must make the same decisions in
 * Kotlin as in Python (`ml/fingerspell/core.py`) on held-out FSboard landmarks, held and natural streams.
 * Model outputs come from the fixture in call order. Fixture: `python -m fingerspell.precise_fixture`
 * (git-ignored: signer data; skipped without it).
 */
class PreciseParityTest {
    private fun fixture(): JsonObject? = javaClass.classLoader!!.getResource("live_parity/precise_parity_fixture.json")
        ?.readText()?.let { JsonParser.parseString(it).asJsonObject }

    private fun floats(a: JsonArray) = FloatArray(a.size()) { a[it].asFloat }

    private fun event(e: FingerspellEvent): List<String> = when (e) {
        is FingerspellEvent.Letter -> listOf("letter", e.label)
        is FingerspellEvent.ReplaceLast -> listOf("replace", e.label)
        is FingerspellEvent.Undo -> listOf("undo", e.count.toString())
        FingerspellEvent.Space -> listOf("space", " ")
    }

    @Test
    fun kotlinPreciseEngineMatchesPython() {
        val root = fixture()
        assumeTrue("precise parity fixture not generated", root != null)
        root!!
        val s = root["stabilizer"].asJsonObject
        val config = StabilizerConfig(
            minConfidence = s["min_confidence"].asDouble, windowMs = s["window_ms"].asLong, minVotes = s["min_votes"].asInt,
            voteRatio = s["vote_ratio"].asDouble, gapMs = s["gap_ms"].asLong, spaceAfterMs = s["space_after_ms"].asLong,
            stillSpeed = s["still_speed"].asDouble, minHoldMs = s["min_hold_ms"].asLong,
            onePerHold = s["one_per_hold"].asBoolean, motionNeedsHold = s["motion_needs_hold"].asBoolean,
            ruCross = s["ru_cross"].asDouble,
        )
        val m = root["motion"].asJsonObject
        val shapes = m["start_shapes"].asJsonObject
        val motionConfig = MotionConfig(startShapes = shapes.keySet().associateWith { k -> shapes[k].asJsonArray.map { it.asString } },
            minConfidence = m["min_confidence"].asDouble)
        val cases = root["cases"].asJsonArray.map { it.asJsonObject }
        assertTrue(cases.isNotEmpty())
        var total = 0
        for ((ci, case) in cases.withIndex()) {
            val statics = case["static"].asJsonArray.map { floats(it.asJsonArray) }
            val motions = case["motion"].asJsonArray.map { floats(it.asJsonArray) }
            var si = 0
            var mi = 0
            val engine = FingerspellEngine({ statics[si++] }, { motions[mi++] }, motionConfig, config)
            val expected = case["events"].asJsonArray
            for ((k, fe) in case["frames"].asJsonArray.withIndex()) {
                val f = fe.asJsonObject
                val hands = f["hands"].asJsonArray.map { if (it.isJsonNull) null else floats(it.asJsonArray) }
                val frame = LandmarkFrame(f["t"].asLong, 360, 640, arrayOf(hands[0], hands[1]), FloatArray(2),
                    FloatArray(16), FloatArray(8))
                val got = engine.onFrame(frame).events.map(::event)
                val want = expected[k].asJsonArray.map { e -> e.asJsonArray.map { it.asString } }
                assertEquals("case $ci (${case["text"].asString}) frame $k", want, got)
                total += got.size
            }
            assertEquals("static calls, case $ci", statics.size, si)
            assertEquals("motion calls, case $ci", motions.size, mi)
        }
        assertTrue("no events at all", total > 0)
    }
}

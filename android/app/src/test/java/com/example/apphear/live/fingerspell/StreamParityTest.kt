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
 * The Kotlin stream decoder path must make the same decisions as its Python twin (`ml/fingerspell/stream.py`)
 * on recorded MediaPipe landmarks of held-out FSboard signers (natural speed and held-letter streams).
 * Model outputs come from the fixture (Python), in call order. Fixture: `python -m fingerspell.stream`
 * (git-ignored: signer data; the test is skipped without it).
 */
class StreamParityTest {
    private fun fixture(): JsonObject? = javaClass.classLoader!!.getResource("live_parity/stream_parity_fixture.json")
        ?.readText()?.let { JsonParser.parseString(it).asJsonObject }

    private fun floats(a: JsonArray) = FloatArray(a.size()) { a[it].asFloat }

    private fun event(e: FingerspellEvent): List<String> = when (e) {
        is FingerspellEvent.Letter -> listOf("letter", e.label)
        is FingerspellEvent.ReplaceLast -> listOf("replace", e.label)
        is FingerspellEvent.Undo -> listOf("undo", e.count.toString())
        FingerspellEvent.Space -> listOf("space", " ")
    }

    @Test
    fun kotlinStreamEngineMatchesPython() {
        val root = fixture()
        assumeTrue("stream parity fixture not generated", root != null)
        root!!
        val c = root["config"].asJsonObject
        val config = StreamConfig(
            blankP = c["blank_p"].asDouble, penalty = c["penalty"].asDouble, speedGain = c["speed_gain"].asDouble,
            lagMs = c["lag_ms"].asLong, spaceAfterMs = c["space_after_ms"].asLong, onsetMs = c["onset_ms"].asLong,
            minRunMs = c["min_run_ms"].asLong, gapMs = c["gap_ms"].asLong,
            runRatio = c["run_ratio"].asDouble, minRunFloorMs = c["min_run_floor_ms"].asLong,
        )
        val cases = root["cases"].asJsonArray.map { it.asJsonObject }
        assertTrue(cases.isNotEmpty())
        var total = 0
        for ((ci, case) in cases.withIndex()) {
            val statics = case["static"].asJsonArray.map { floats(it.asJsonArray) }
            val motions = case["motion"].asJsonArray.map { floats(it.asJsonArray) }
            var si = 0
            var mi = 0
            val engine = FingerspellEngine(
                { statics[si++] }, { motions[mi++] }, MotionConfig(), StabilizerConfig(), config,
            )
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

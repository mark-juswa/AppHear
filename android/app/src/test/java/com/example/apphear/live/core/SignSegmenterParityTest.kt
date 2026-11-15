package com.example.apphear.live.core

import com.google.gson.JsonArray
import com.google.gson.JsonElement
import com.google.gson.JsonParser
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test

/**
 * Kotlin [SignSegmenter] must cut the same segments as the Python twin (AppHear Live `apphear_live.engine`,
 * branch seg-lead-frame) on real DEV landmark streams at 15 fps, 6 fps and 4-14 fps jitter, with
 * [SignSegmenter.Config.leadFrame] off and on. The fixture holds ASL Citizen signers' landmarks, so it is
 * git-ignored; make it with AppHear Live `ml/tools/make_segmenter_fixture.py` (test skipped when absent).
 */
class SignSegmenterParityTest {
    @Test
    fun kotlinSegmentsMatchPythonTwin() {
        val url = javaClass.classLoader!!.getResource("live_parity/segmenter_fixture.json")
        assumeTrue("segmenter parity fixture not provisioned", url != null)
        val cases = JsonParser.parseString(url!!.readText()).asJsonObject["cases"].asJsonArray.map { it.asJsonObject }
        assertTrue(cases.isNotEmpty())
        var compared = 0
        for (c in cases) {
            val w = c["width"].asInt
            val h = c["height"].asInt
            val frames = c["frames"].asJsonArray.map { it.asJsonObject }.map { f ->
                val hands = f["hands"].asJsonArray.map { e -> if (e.isJsonNull) null else floats(e.asJsonArray) }
                LandmarkFrame(f["t"].asLong, w, h, arrayOf(hands[0], hands[1]), floats(f["score"].asJsonArray),
                    floats(f["body"].asJsonArray), floats(f["vis"].asJsonArray))
            }
            for ((key, lead) in listOf("plain" to false, "lead" to true)) {
                val seg = SignSegmenter(SignSegmenter.Config(leadFrame = lead))
                val got = frames.mapNotNull { seg.onFrame(it).segment }
                val want = c[key].asJsonArray.map { it.asJsonObject }
                val name = "${c["name"].asString} $key"
                assertEquals("$name: segment count", want.size, got.size)
                for ((g, e) in got.zip(want)) {
                    assertEquals("$name: start", e["start"].asLong, g.startMs)
                    assertEquals("$name: end", e["end"].asLong, g.endMs)
                    assertEquals("$name: reason", e["reason"].asString, g.reason.name)
                    assertEquals("$name: frames", e["frames"].asJsonArray.map { it.asLong }, g.frames.map { it.tMs })
                    compared++
                }
            }
        }
        assertTrue(compared > 0)
    }

    private fun floats(a: JsonArray) = FloatArray(a.size()) { i -> a[i].let(::num) }

    private fun num(e: JsonElement): Float = if (e.isJsonNull) Float.NaN else e.asFloat
}

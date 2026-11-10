package com.example.apphear.live.core

// Copied from AppHear Live (I:/AppHearLive/repo @ 13846da); package changed (V2ParityTest: fixture git-ignored, skipped when absent).

import com.example.apphear.perceptionvnext.RecognitionV2

import com.google.gson.JsonObject
import com.google.gson.JsonParser
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import kotlin.math.abs

/** Kotlin adapter + V2 features must equal the Python adapter + V4 Recognition V2 (fixture). */
class V2ParityTest {
    /** Derived from ASL Citizen clips, so it is git-ignored; provision with tools/live/provision_live_assets.ps1. */
    private fun fixture(): JsonObject? {
        val url = javaClass.classLoader!!.getResource("live_parity/v2_mediapipe_fixture.json") ?: return null
        return JsonParser.parseString(url.readText()).asJsonObject
    }

    @Test
    fun kotlinFeaturesMatchPython() {
        val root = fixture()
        assumeTrue("live parity fixture not provisioned", root != null)
        root!!
        val tol = root["tolerance"].asDouble
        for (c in root["cases"].asJsonArray.map { it.asJsonObject }) {
            val w = c["width"].asInt
            val h = c["height"].asInt
            val frames = c["frames"].asJsonArray.map { it.asJsonObject }.map { f ->
                val dets = f["hands"].asJsonArray.map { it.asJsonObject }
                val pose = f["pose"]?.takeIf { !it.isJsonNull }?.asJsonArray?.let { a -> FloatArray(a.size()) { a[it].asFloat } }
                RawObservationAdapter.frame(
                    tMs = f["t_ms"].asLong, width = w, height = h,
                    handsNorm = dets.map { d -> d["xy"].asJsonArray.let { a -> FloatArray(a.size()) { a[it].asFloat } } },
                    handScores = dets.map { it["score"].asFloat },
                    poseNorm = pose,
                )
            }
            val view = RecognitionV2.temporalView(RawObservationAdapter.toRawSequence(frames), RecognitionV2.TemporalCondition.DENSE)
            val rows = c["expected_rows"].asInt
            assertEquals(c["clip"].asString, rows, view.realLength)
            val expected = c["expected_features"].asJsonArray
            var worst = 0.0
            for (i in 0 until rows * RecognitionV2.FEATURE_WIDTH) {
                worst = maxOf(worst, abs(view.features[i] - expected[i].asDouble))
            }
            assertTrue("${c["clip"].asString}: max abs diff $worst", worst <= tol)
        }
    }
}

package com.example.apphear.live.core

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class WordContextTest {
    private val glosses = List(236) { "G$it" } + RecognitionEngine.NONE

    private fun moving(y: Float) = TestFrames.stream(0, 1200) { t -> (300f + 0.2f * t) to y }

    private fun segment(frames: List<LandmarkFrame>) =
        SignSegmenter.Segment(frames.first().tMs, frames.last().tMs, frames, SignSegmenter.EndReason.STILL)

    @Test
    fun restrictKeepsListAndNoneAndRenormalizes() {
        val ctx = WordContext.of("s", listOf("G1", "G2", "UNKNOWN"), glosses)!!
        assertEquals(2, ctx.size)
        val p = FloatArray(237) { 0f }.also { it[1] = 0.2f; it[2] = 0.1f; it[3] = 0.6f; it[236] = 0.1f }
        val q = ctx.restrict(p)
        assertEquals(0.5f, q[1], 1e-6f)
        assertEquals(0.25f, q[2], 1e-6f)
        assertEquals(0f, q[3], 0f)
        assertEquals(0.25f, q[236], 1e-6f)
        assertEquals(1f, q.sum(), 1e-6f)
    }

    @Test
    fun unusableInputIsReturnedUnchanged() {
        val ctx = WordContext.of("s", listOf("G1"), glosses)!!
        val zeroOnList = FloatArray(237).also { it[5] = 1f }
        assertArrayEquals(zeroOnList, ctx.restrict(zeroOnList), 0f)
        val wrongSize = FloatArray(10) { 0.1f }
        assertArrayEquals(wrongSize, ctx.restrict(wrongSize), 0f)
    }

    @Test
    fun listWithoutKnownGlossesIsNoList() {
        assertNull(WordContext.of("s", listOf("NOPE"), glosses))
    }

    @Test
    fun engineCommitsTheBestListedWordWhenAContextIsSet() {
        // G3 (off the list) is the model's top word; with the list only G1 / G2 / _none remain.
        val p = FloatArray(237) { 0f }.also { it[3] = 0.6f; it[1] = 0.25f; it[2] = 0.1f; it[236] = 0.05f }
        val engine = RecognitionEngine(WordClassifier { p }, glosses)
        val segment = segment(moving(250f))
        assertEquals("G3", (engine.decide(segment) as RecognitionEngine.Event.Committed).word)
        engine.reset()
        engine.context = WordContext.of("s", listOf("G1", "G2"), glosses)
        val committed = engine.decide(segment) as RecognitionEngine.Event.Committed
        assertEquals("G1", committed.word)
        assertTrue(committed.probabilities[3] == 0f)
    }

    @Test
    fun offListSignMostlyRejectedAsNotASign() {
        // Off-list sign: the listed words are unlikely, "_none" wins after renormalization -> rejected.
        val p = FloatArray(237) { 0f }.also { it[3] = 0.9f; it[1] = 0.02f; it[236] = 0.08f }
        val engine = RecognitionEngine(WordClassifier { p }, glosses)
        engine.context = WordContext.of("s", listOf("G1"), glosses)
        val e = engine.decide(segment(moving(250f)))
        assertEquals("NOT_A_SIGN", (e as RecognitionEngine.Event.Rejected).reason)
    }
}

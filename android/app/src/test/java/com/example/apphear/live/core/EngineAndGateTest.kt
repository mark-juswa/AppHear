package com.example.apphear.live.core

// Copied from AppHear Live (I:/AppHearLive/repo @ 13846da); package changed (V2ParityTest: fixture git-ignored, skipped when absent).

import com.example.apphear.perceptionvnext.RecognitionV2

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class EngineAndGateTest {
    private val glosses = List(236) { "G$it" }

    private fun oneHot(i: Int, p: Float = 0.9f) = FloatArray(236) { if (it == i) p else (1f - p) / 235f }

    private fun moving(y: Float) = TestFrames.stream(0, 1200) { t -> (300f + 0.2f * t) to y }

    @Test
    fun gateAcceptsRaisedConfidentSign() {
        val r = CommitGate().judge(moving(250f), oneHot(7))
        assertEquals(CommitGate.Decision.ACCEPT, r.decision)
        assertEquals(7, r.label)
    }

    @Test
    fun gateRejectsLowHands() {
        val r = CommitGate().judge(moving(470f), oneHot(7))
        assertEquals("HANDS_LOW", r.reason)
    }

    @Test
    fun gateRejectsMissingHands() {
        val frames = TestFrames.stream(0, 1200) { t -> if (t < 300) 300f to 250f else null }
        assertEquals("NO_HAND", CommitGate().judge(frames, oneHot(7)).reason)
    }

    @Test
    fun gateRejectsInvalidOutput() {
        val p = oneHot(7).also { it[3] = Float.NaN }
        assertEquals("INVALID_OUTPUT", CommitGate().judge(moving(250f), p).reason)
    }

    @Test
    fun gateIsUncertainBelowFloor() {
        assertEquals(CommitGate.Decision.UNCERTAIN, CommitGate(floor = 0.3f).judge(moving(250f), oneHot(7, 0.2f)).decision)
    }

    @Test
    fun engineCommitsTwoConsecutiveSignsWithHandsUp() {
        var calls = 0
        val engine = RecognitionEngine(WordClassifier { view ->
            assertEquals(RecognitionV2.MAX_SEQUENCE_LENGTH * RecognitionV2.FEATURE_WIDTH, view.features.size)
            oneHot(if (calls++ % 2 == 0) 11 else 22)
        }, glosses)
        val frames = TestFrames.stream(0, 3600) { t ->
            val x = when {
                t < 500 -> 300f
                t < 1100 -> 300f + 120f * (t - 500) / 600f
                t < 1400 -> 420f
                t < 2000 -> 420f - 120f * (t - 1400) / 600f
                else -> 300f
            }
            x to 250f
        }
        val events = frames.mapNotNull { engine.onFrame(it).finished }.map { engine.decide(it) }
        assertEquals(2, events.size)
        assertTrue(events.all { it is RecognitionEngine.Event.Committed })
        assertEquals(listOf("G11", "G22"), events.map { (it as RecognitionEngine.Event.Committed).word })
    }

    @Test
    fun engineOffersLivePreviewWhileSigning() {
        val engine = RecognitionEngine(WordClassifier { oneHot(5) }, glosses)
        val previews = TestFrames.stream(0, 2000) { t -> (300f + 0.2f * t) to 250f }
            .mapNotNull { engine.onFrame(it).previewFrames }
        assertTrue(previews.isNotEmpty())
        assertEquals("G5", engine.preview(previews.first())!!.first)
    }

    @Test
    fun gateRejectsNotASign() {
        val probs = FloatArray(237) { 0.001f }.also { it[236] = 0.8f }
        assertEquals("NOT_A_SIGN", CommitGate().judge(moving(250f), probs, noneIndex = 236).reason)
    }

    @Test
    fun sameWordTwiceInARowIsBlockedUntilHandsLeave() {
        val engine = RecognitionEngine(WordClassifier { oneHot(9) }, glosses)
        val segments = TestFrames.stream(0, 3600) { t ->
            val x = when {
                t < 500 -> 300f
                t < 1100 -> 300f + 120f * (t - 500) / 600f
                t < 1400 -> 420f
                t < 2000 -> 420f - 120f * (t - 1400) / 600f
                else -> 300f
            }
            x to 250f
        }.mapNotNull { engine.onFrame(it).finished }
        val events = segments.map { engine.decide(it) }
        assertEquals(2, events.size)
        assertTrue(events[0] is RecognitionEngine.Event.Committed)
        assertEquals("REPEAT", (events[1] as RecognitionEngine.Event.Rejected).reason)
        // Hands leave the frame: the same word may be committed again.
        TestFrames.stream(4000, 800) { null }.forEach { engine.onFrame(it) }
        assertTrue(engine.decide(segments[1]) is RecognitionEngine.Event.Committed)
    }

    @Test
    fun displayWordDropsVariantDigits() {
        assertEquals("EAT", RecognitionEngine.displayWord("EAT1"))
        assertEquals("HELLO", RecognitionEngine.displayWord("HELLO"))
    }
}

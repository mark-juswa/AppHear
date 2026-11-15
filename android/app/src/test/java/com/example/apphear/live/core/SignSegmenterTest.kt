package com.example.apphear.live.core

// Copied from AppHear Live (I:/AppHearLive/repo @ 13846da); package changed (V2ParityTest: fixture git-ignored, skipped when absent).

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class SignSegmenterTest {
    private fun run(frames: List<LandmarkFrame>, seg: SignSegmenter = SignSegmenter()) =
        frames.mapNotNull { seg.onFrame(it).segment }

    /** x position: hold, move right, short hold, move left, hold. Hands never leave the frame. */
    private fun twoSigns(holdBetweenMs: Long) = TestFrames.stream(0, 3200 + holdBetweenMs) { t ->
        val moveA = 500L..1100L
        val holdEnd = 1100L + holdBetweenMs
        val moveB = holdEnd..(holdEnd + 600)
        val x = when {
            t < moveA.first -> 300f
            t in moveA -> 300f + 120f * (t - moveA.first) / 600f
            t < moveB.first -> 420f
            t in moveB -> 420f - 120f * (t - moveB.first) / 600f
            else -> 300f
        }
        x to 250f
    }

    @Test
    fun consecutiveSignsWithShortHoldGiveTwoSegmentsWithoutLoweringHands() {
        val segments = run(twoSigns(holdBetweenMs = 260))
        assertEquals(2, segments.size)
        segments.forEach { assertEquals(SignSegmenter.EndReason.STILL, it.reason) }
        assertTrue(segments.all { s -> s.frames.all { it.handCount == 1 } })
        // Each ends about stopHold after the movement stops: low latency.
        assertTrue(segments[0].endMs in 1150L..1500L)
    }

    @Test
    fun holdShorterThanStopHoldMergesSigns() {
        val segments = run(twoSigns(holdBetweenMs = 70))
        assertEquals(1, segments.size)
    }

    @Test
    fun continuousMotionIsCutAtMaxLengthAndKeepsGoing() {
        val frames = TestFrames.stream(0, 6000) { t -> (300f + 100f * kotlin.math.sin(t / 150.0).toFloat()) to 250f }
        val segments = run(frames)
        assertTrue(segments.size >= 2)
        assertTrue(segments.take(2).all { it.reason == SignSegmenter.EndReason.MAX_LENGTH })
    }

    @Test
    fun noHandsNoSegments() {
        assertEquals(0, run(TestFrames.stream(0, 3000) { null }).size)
    }

    @Test
    fun stillHandsNoSegments() {
        assertEquals(0, run(TestFrames.stream(0, 3000) { 300f to 250f }).size)
    }

    @Test
    fun detectorFlickerOnAStillHandIsNotMovement() {
        // Still hand that drops out every 3rd frame (one frame each time): no segment.
        var k = 0
        val frames = TestFrames.stream(0, 3000) { _ -> if (k++ % 3 == 2) null else 300f to 250f }
        assertEquals(0, run(frames).size)
    }

    @Test
    fun handLeavingEndsSegment() {
        val frames = TestFrames.stream(0, 2500) { t ->
            when {
                t < 400 -> 300f to 250f
                t < 1200 -> (300f + 150f * (t - 400) / 800f) to 250f
                else -> null
            }
        }
        val segments = run(frames)
        assertEquals(1, segments.size)
        assertEquals(SignSegmenter.EndReason.NO_HAND, segments[0].reason)
    }

    /** One sign: still until 500 ms, then moves right for 600 ms, then holds. */
    private fun oneSign(fps: Int) = TestFrames.stream(0, 2500, fps) { t ->
        (if (t < 500) 300f else if (t < 1100) 300f + 150f * (t - 500) / 600f else 450f) to 250f
    }

    @Test
    fun leadFrameIsAddedWhenThePadHoldsNoFrame() {
        // 6 fps: frames 166 ms apart, so the 150 ms pad before the start point is empty.
        val plain = run(oneSign(6)).single()
        val lead = run(oneSign(6), SignSegmenter(SignSegmenter.Config(leadFrame = true))).single()
        assertEquals(plain.frames.size + 1, lead.frames.size)
        assertTrue(lead.frames.first().tMs < plain.frames.first().tMs)
        assertEquals(lead.frames.first().tMs, lead.startMs)
        assertEquals(plain.endMs, lead.endMs)
    }

    @Test
    fun leadFrameChangesNothingWhenThePadHoldsAFrame() {
        val plain = run(oneSign(15)).single()
        val lead = run(oneSign(15), SignSegmenter(SignSegmenter.Config(leadFrame = true))).single()
        assertEquals(plain.frames.map { it.tMs }, lead.frames.map { it.tMs })
        assertEquals(plain.startMs, lead.startMs)
    }
}

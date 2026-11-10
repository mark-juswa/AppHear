package com.example.apphear.fingerspelling

import org.junit.Assert.*
import org.junit.Test

/** Synthetic per-frame CTC classes (0..25 letters, 27 blank, null = no hand). No wrist motion anywhere. */
class StreamingLetterPolicyTest {
    private val step = 1000.0 / 6.0 // phone fingerspell cadence is about 6 observations/s
    private fun common(t: Double, hand: Boolean = true) = CommonObservation(t, 480, 640,
        Array(2) { FloatArray(42) { 100f } }, Array(2) { BooleanArray(21) { hand } }, Array(2) { FloatArray(21) { 1f } },
        floatArrayOf(if (hand) 1f else 0f, 0f), booleanArrayOf(hand, false), BooleanArray(2), Array(2) { FloatArray(3) },
        FloatArray(16), FloatArray(8), BooleanArray(8), false)
    private fun row(c: Int) = FloatArray(28).also { it[c] = 10f }
    private fun letters(s: String) = s.map { if (it == '_') 27 else it - 'A' }

    private class Replay(val p: StreamingLetterPolicy) {
        val classes = HashMap<Double, Int>()
        var t = 0.0
        val firstShown = HashMap<Char, Double>()
    }

    private fun feed(r: Replay, frames: List<Int?>, step: Double = this.step) {
        for (c in frames) {
            r.t += step
            r.p.observe(common(r.t, c != null))
            if (c != null) r.classes[r.t] = c
            val window = r.p.request() ?: continue
            val logits = window.map { row(r.classes[it.timestampMs] ?: 27) }.toTypedArray()
            r.p.accept(r.p.epoch, window, FingerspellGreedyRuns.decode(logits))
            for (ch in r.p.preview) r.firstShown.putIfAbsent(ch, r.t)
        }
    }
    private fun hold(s: String, frames: Int) = letters(s).flatMap { c -> List(frames) { c } }

    @Test fun handshapeChangeInPlaceCommitsNextLetterWithoutMovingTheHand() {
        val r = Replay(StreamingLetterPolicy(StreamingLetterConfig()))
        feed(r, hold("A", 3)); feed(r, hold("B", 3))
        assertEquals("AB", r.p.preview)
        // B is shown at the first observation that contains it: no dwell, far under the old 2 s hold.
        val bStart = 4 * step
        assertTrue(r.firstShown['B']!! - bStart <= step)
        feed(r, hold("B", 9))
        assertEquals("AB", r.p.frozenText)
        assertEquals("AB", r.p.preview)
    }

    @Test fun fluentSpellingAtFourLettersPerSecondKeepsEveryLetter() {
        val r = Replay(StreamingLetterPolicy(StreamingLetterConfig()))
        // 6 obs/s, ~1.5 frames per letter: H E L _ L O (blank separates the double L).
        feed(r, letters("HHEELL_LOO"))
        feed(r, List(12) { 27 })
        assertEquals("HELLO", r.p.preview)
        assertEquals("HELLO", r.p.frozenText)
    }

    @Test fun heldLetterNeverRepeatsEvenWhenTheWindowIsCut() {
        val r = Replay(StreamingLetterPolicy(StreamingLetterConfig(maximumObservations = 8)))
        feed(r, hold("A", 60)) // 10 s held, window cut many times
        assertEquals("A", r.p.preview)
        feed(r, hold("M", 12)); feed(r, hold("Y", 12))
        assertEquals("AMY", r.p.preview)
    }

    @Test fun sameLetterAgainNeedsABlankBounceOrAHandAbsence() {
        val r = Replay(StreamingLetterPolicy(StreamingLetterConfig()))
        feed(r, hold("L", 6)); feed(r, List(2) { 27 }); feed(r, hold("L", 6))
        assertEquals("LL", r.p.preview) // decoder separated the two runs with blanks
        val absent = Replay(StreamingLetterPolicy(StreamingLetterConfig()))
        feed(absent, hold("O", 12)); feed(absent, List(6) { null }); feed(absent, hold("O", 12))
        assertEquals("OO", absent.p.preview) // lowering the hand ends the segment
    }

    @Test fun minimumRunDropsTransitionBlipsAndWaitsForAHeldLetter() {
        val cfg = StreamingLetterConfig(minimumRunMs = 250.0)
        // One-frame misreads (Y, S) between held letters are handshape transitions, not letters.
        val r = Replay(StreamingLetterPolicy(cfg))
        feed(r, hold("A", 4)); feed(r, hold("Y", 1)); feed(r, hold("B", 4)); feed(r, hold("S", 1)); feed(r, hold("C", 4))
        assertEquals("ABC", r.p.preview)
        // A held letter shows only once it has lasted the minimum run (3 frames at 6 obs/s), not on its first frame.
        val wait = Replay(StreamingLetterPolicy(cfg))
        feed(wait, hold("D", 2))
        assertEquals("", wait.p.preview)
        feed(wait, hold("D", 1))
        assertEquals("D", wait.p.preview)
        // A blip inside a held letter does not split it into a doubled letter.
        val blip = Replay(StreamingLetterPolicy(cfg))
        feed(blip, hold("K", 4)); feed(blip, hold("R", 1)); feed(blip, hold("K", 4))
        assertEquals("K", blip.p.preview)
        // A real double letter (blank bounce) still doubles.
        val double = Replay(StreamingLetterPolicy(cfg))
        feed(double, hold("L", 4)); feed(double, List(2) { 27 }); feed(double, hold("L", 4))
        assertEquals("LL", double.p.preview)
    }

    @Test fun briefTrackingDropDoesNotSplitAHeldLetter() {
        val r = Replay(StreamingLetterPolicy(StreamingLetterConfig()))
        feed(r, hold("K", 6)); feed(r, listOf(null)); feed(r, hold("K", 6))
        assertEquals("K", r.p.preview)
    }

    @Test fun useDoesNotAppendTheStillHeldLetterAgain() {
        val r = Replay(StreamingLetterPolicy(StreamingLetterConfig()))
        feed(r, hold("C", 4))
        assertEquals("C", r.p.preview)
        r.p.reset(clearPreview = true, keepLatch = true)
        feed(r, hold("C", 12))
        assertEquals("", r.p.preview)
        feed(r, hold("D", 6))
        assertEquals("D", r.p.preview)
    }

    @Test fun staleEpochAndOutOfOrderResultsCannotChangeThePreview() {
        val p = StreamingLetterPolicy(StreamingLetterConfig())
        p.observe(common(0.0)); p.observe(common(200.0))
        val window = p.request()!!
        val e = p.epoch
        val runs = FingerspellGreedyRuns.decode(arrayOf(row(0), row(0)))
        assertTrue(p.accept(e, window, runs)); assertEquals("A", p.preview)
        assertFalse(p.accept(e, window, FingerspellGreedyRuns.decode(arrayOf(row(1), row(1)))))
        p.reset()
        assertFalse(p.accept(e, window, runs)); assertEquals("", p.preview)
    }

    @Test fun greedyRunsKeepPositionsAndApplyTheFrozenBlankPenalty() {
        val tie = FloatArray(28).also { it[3] = 1.0f; it[27] = 1.2f } // blank wins only before the 0.5 penalty
        val runs = FingerspellGreedyRuns.decode(arrayOf(row(0), row(0), row(27), tie, row(26), row(3)))
        assertEquals(listOf(FingerspellGreedyRuns.Run(0, 0, 1), FingerspellGreedyRuns.Run(3, 3, 3),
            FingerspellGreedyRuns.Run(26, 4, 4), FingerspellGreedyRuns.Run(3, 5, 5)), runs)
        assertEquals("AD D", FingerspellCtcDecoder.decode(arrayOf(row(0), row(0), row(27), tie, row(26), row(3)), 0.5f))
    }
}

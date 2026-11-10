package com.example.apphear.live.fingerspell

// Copied from AppHear Live (I:/AppHearLive/repo @ 3283210); only the package changed.

import com.example.apphear.live.core.LandmarkFrame
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class FingerspellCoreTest {
    private fun hand(cx: Float, cy: Float, spread: Float = 12f): FloatArray = FloatArray(42) { i ->
        val j = i / 2
        if (i % 2 == 0) cx + (j % 5) * spread - 2 * spread else cy - (j / 5) * 15f
    }

    private fun frame(t: Long, left: FloatArray? = null, right: FloatArray? = null) = LandmarkFrame(
        t, 480, 640, arrayOf(left, right), floatArrayOf(if (left != null) 0.9f else 0f, if (right != null) 0.9f else 0f),
        FloatArray(16), FloatArray(8),
    )

    private val stepMs = 100L // the phone's ~10 fps

    @Test
    fun signingHandIsTheOnlyOrTheHigherHand() {
        assertNull(FingerspellContract.chooseHand(arrayOf(null, null)))
        assertEquals(0, FingerspellContract.chooseHand(arrayOf(hand(100f, 300f), null)))
        assertEquals(1, FingerspellContract.chooseHand(arrayOf(null, hand(100f, 300f))))
        assertEquals(1, FingerspellContract.chooseHand(arrayOf(hand(100f, 500f), hand(300f, 300f))))
        assertEquals(0, FingerspellContract.chooseHand(arrayOf(hand(100f, 300f), hand(300f, 500f))))
        assertEquals(0, FingerspellContract.chooseHand(arrayOf(hand(100f, 300f), hand(300f, 300f))))
    }

    private fun hold(s: LetterStabilizer, from: Long, ms: Long, label: String?, moving: Boolean = false, hand: Boolean = true): List<FingerspellEvent> {
        val out = ArrayList<FingerspellEvent>()
        var t = from
        while (t < from + ms) {
            s.onFrame(t, label?.let { LetterGuess(it, 0.9f) }, hand, moving)?.let { out += it }
            t += stepMs
        }
        return out
    }

    @Test
    fun heldLetterCommitsOnceAndNoisyFramesDoNot() {
        val s = LetterStabilizer()
        assertEquals(listOf<FingerspellEvent>(FingerspellEvent.Letter("A")), hold(s, 0, 2000, "A"))
        // low-confidence frames never vote
        val s2 = LetterStabilizer()
        var t = 0L
        repeat(20) { assertNull(s2.onFrame(t, LetterGuess("B", 0.2f), true, false)); t += stepMs }
    }

    @Test
    fun doubleLetterNeedsAMovementOrAGap() {
        val s = LetterStabilizer()
        assertEquals(1, hold(s, 0, 1000, "L").size)
        // one dropped detection is ignored: no second L
        assertTrue(hold(s, 1000, 100, null, hand = false).isEmpty())
        assertTrue(hold(s, 1100, 1000, "L").isEmpty())
        // a bounce (movement) then the same shape: second L
        assertTrue(hold(s, 2100, 300, "L", moving = true).isEmpty())
        assertEquals(listOf<FingerspellEvent>(FingerspellEvent.Letter("L")), hold(s, 2400, 1000, "L"))
        // the hand gone for >= gap: third L
        assertTrue(hold(s, 3400, 400, null, hand = false).isEmpty())
        assertEquals(listOf<FingerspellEvent>(FingerspellEvent.Letter("L")), hold(s, 3800, 1000, "L"))
    }

    @Test
    fun spaceAfterTheHandDropsButNotAtTheStartOrTwice() {
        val s = LetterStabilizer()
        assertTrue(hold(s, 0, 2000, null, hand = false).isEmpty())
        assertEquals(1, hold(s, 2000, 1000, "H").size)
        assertEquals(listOf<FingerspellEvent>(FingerspellEvent.Space), hold(s, 3000, 3000, null, hand = false))
    }

    @Test
    fun motionLetterReplacesItsStartShape() {
        val s = LetterStabilizer()
        assertEquals(listOf<FingerspellEvent>(FingerspellEvent.Letter("I")), hold(s, 0, 1000, "I"))
        assertEquals(FingerspellEvent.ReplaceLast("J"), s.onMotion(1600, 1000, LetterGuess("J", 0.9f)))
        // I is blocked right after the J, even when the hand rests in the I shape
        assertTrue(hold(s, 1700, 1000, "I").isEmpty())
        // _none and unsure motion results commit nothing
        assertNull(s.onMotion(3000, 2500, LetterGuess("_none", 0.99f)))
        assertNull(s.onMotion(3000, 2500, LetterGuess("Z", 0.5f)))
        // Z without a just-committed D is a new letter
        assertEquals(FingerspellEvent.Letter("Z"), s.onMotion(3000, 2500, LetterGuess("Z", 0.9f)))
    }

    @Test
    fun segmenterFindsAMovementAndResamplesIt() {
        val seg = MotionSegmenter()
        var t = 0L
        val segments = ArrayList<MotionSegmenter.Segment>()
        var sawMoving = false
        fun feed(x: Float) {
            val o = seg.onFrame(t, hand(x, 300f))
            sawMoving = sawMoving || o.moving
            o.segment?.let { segments += it }
            t += stepMs
        }
        repeat(10) { feed(200f) }
        repeat(6) { feed(200f + (it + 1) * 25f) } // ~4 hand sizes per second
        repeat(10) { feed(350f) }
        assertTrue(sawMoving)
        assertEquals(1, segments.size)
        assertEquals(32, segments[0].frames.size)
        assertEquals(42, segments[0].frames[0].size)
        assertTrue(segments[0].frames.last()[0] > segments[0].frames.first()[0])
    }

    @Test
    fun engineCommitsHeldLettersAndJReplacesI() {
        // static model: "I" for a narrow hand, "A" for a wide one; motion model: always J
        val static = StaticLetterClassifier { h ->
            val wide = h[8] - h[0] > 30f
            FloatArray(24).also { it[FingerspellContract.STATIC_LABELS.indexOf(if (wide) "A" else "I")] = 0.95f }
        }
        val motion = MotionLetterClassifier { FloatArray(3).also { it[0] = 0.9f } }
        val engine = FingerspellEngine(static, motion)
        val text = FingerspellText(engine, listOf("JAM", "JAZZ"))
        var t = 0L
        fun run(n: Int, h: (Int) -> FloatArray?) = repeat(n) { k ->
            val o = engine.onFrame(frame(t, right = h(k)))
            text.apply(o.events)
            t += stepMs
        }
        run(12) { hand(200f, 300f, spread = 5f) } // hold I
        assertEquals("I", text.text)
        run(6) { k -> hand(200f + (k + 1) * 25f, 300f, spread = 5f) } // the J movement
        run(8) { hand(350f, 300f, spread = 5f) } // stop (I shape is blocked after J)
        assertEquals("J", text.text)
        run(12) { hand(350f, 300f, spread = 12f) } // hold A
        assertEquals("JA", text.text)
        assertEquals(listOf("JA", "JAM", "JAZZ"), text.suggestions())
        run(15) { null } // hand down: space
        assertEquals("JA ", text.text)
        text.backspace()
        assertEquals("JA", text.text)
        val idle = engine.onFrame(frame(t))
        assertEquals(FingerspellOutput.Status.NO_HAND, idle.status)
    }

    @Test
    fun engineWithoutModelsSaysSo() {
        val engine = FingerspellEngine(null, null)
        assertEquals(FingerspellOutput.Status.NO_MODEL, engine.onFrame(frame(0, right = hand(1f, 1f))).status)
    }
}

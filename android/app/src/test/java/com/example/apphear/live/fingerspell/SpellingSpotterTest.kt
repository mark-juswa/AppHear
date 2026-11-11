package com.example.apphear.live.fingerspell

import com.example.apphear.live.core.TestFrames
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class SpellingSpotterTest {
    /** A hand whose fingers bend by [bend] (a different letter shape) with the wrist at (x, y). */
    private fun hand(x: Float, y: Float, bend: Float): FloatArray = TestFrames.hand(x, y).also { p ->
        for (j in 1 until 21) if (j % 4 == 0) p[j * 2 + 1] += bend
    }

    /** 15 fps for [ms]; the shape changes every 330 ms; letters committed at [letterAt] (ms from start). */
    private fun run(ms: Long, letterAt: Set<Long>, travelPx: Float = 0f, two: Boolean = false): Boolean {
        val s = SpellingSpotter()
        var seen = false
        var t = 0L
        while (t < ms) {
            val shape = if ((t / 330) % 2 == 0L) 0f else 60f
            val x = 300f + travelPx * (t.toFloat() / ms)
            val right = hand(x, 250f, shape)
            val left = if (two) hand(150f, 250f, 0f) else null
            val letters = letterAt.count { it in t until t + 66 }
            seen = s.onFrame(t, arrayOf(left, right), letters) || seen
            t += 66
        }
        return seen
    }

    @Test fun heldLettersInOnePlaceAreSpelling() = assertTrue(run(3_000, setOf(1_000L, 1_600L)))

    @Test fun oneLetterIsNotEnough() = assertFalse(run(3_000, setOf(1_000L)))

    @Test fun lettersWhileTheHandTravelsAreAWordSign() = assertFalse(run(3_000, setOf(1_000L, 1_600L), travelPx = 600f))

    @Test fun twoHandsAreAWordSign() = assertFalse(run(3_000, setOf(1_000L, 1_600L), two = true))

    @Test fun aStillHandWithoutLettersIsNotSpelling() = assertFalse(run(3_000, emptySet()))

    @Test fun lettersTooFarApartAreNotSpelling() = assertFalse(run(6_000, setOf(500L, 4_500L)))
}

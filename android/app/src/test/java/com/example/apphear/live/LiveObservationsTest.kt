package com.example.apphear.live

import com.example.apphear.live.core.LandmarkFrame
import com.example.apphear.live.core.RawObservationAdapter
import com.example.apphear.live.core.TestFrames
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class LiveObservationsTest {
    @Test
    fun presentHandIsObservedWithAllJointsAndACandidate01StyleCrop() {
        val frame = TestFrames.frame(1234, right = TestFrames.hand(300f, 250f))
        val o = LiveObservations.of(frame, sourceIndex = 7, totalMs = 42.0)
        assertEquals(7, o.sourceIndex)
        assertEquals(1234.0, o.timestampMs, 0.0)
        assertEquals(TestFrames.W, o.sourceWidth)
        assertTrue(o.handObserved[1] && o.handProposalPresent[1])
        assertTrue(o.handJointValid[1].all { it })
        assertEquals(RawObservationAdapter.HAND_SUPPORT, o.handProposalSupport[1][0], 0f)
        assertEquals(0.95f, o.handPresence[1], 0f)
        assertEquals(frame.hands[1]!!.toList(), o.handXy[1].toList())
        val (cx, cy, side) = o.handRoiCenterSide[1].toList()
        assertTrue(cx in 270f..330f && cy in 190f..260f)
        assertTrue(side >= 480 * 0.12f && side <= 480 * 0.50f)
        assertEquals(42.0, o.candidateTotalMs!!, 0.0)
    }

    @Test
    fun absentHandLooksLikeCandidate01sAbsentHand() {
        val o = LiveObservations.of(TestFrames.frame(0, right = TestFrames.hand(300f, 250f)), 0)
        assertFalse(o.handObserved[0] || o.handProposalPresent[0])
        assertTrue(o.handJointValid[0].none { it })
        assertTrue(o.handPresence[0].isNaN())
        assertEquals(listOf(0f, 0f, 0f), o.handRoiCenterSide[0].toList())
    }

    @Test
    fun bodyPointsKeepTheirOrderAndValidity() {
        val frame = TestFrames.frame(0, right = null)
        val o = LiveObservations.of(frame, 0)
        assertEquals(frame.bodyXy.toList(), o.bodyXy.toList())
        assertTrue(o.bodyAvailable)
        val dim = LandmarkFrame(0, 640, 480, arrayOf(null, null), FloatArray(2), frame.bodyXy,
            FloatArray(8) { if (it < 2) 0.9f else 0.1f })
        val od = LiveObservations.of(dim, 0)
        assertEquals(listOf(true, true, false, false, false, false, false, false), od.bodyValid.toList())
        assertFalse(od.bodyAvailable)
    }
}

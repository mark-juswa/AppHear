package com.example.apphear.live

import com.example.apphear.live.core.LandmarkFrame
import com.example.apphear.live.core.RawObservationAdapter
import com.example.apphear.perceptionvnext.PhoneRawObservation

/**
 * AppHear Live [LandmarkFrame] -> the [PhoneRawObservation] that V3's other camera-thread consumers read
 * (placement guide, auto-say raised hands, guided demo, fingerspelling, overlay). Same layout and
 * semantics as Candidate01: upright unmirrored source pixels, side 0 = signer's left, body points
 * L/R shoulder, elbow, wrist, hip. The word model never reads this: it uses the Live adapter directly.
 */
internal object LiveObservations {
    fun of(frame: LandmarkFrame, sourceIndex: Int, totalMs: Double? = null): PhoneRawObservation {
        val present = BooleanArray(2) { frame.hands[it] != null }
        val bodyXy = FloatArray(16) { frame.bodyXy[it].takeIf { v -> v.isFinite() } ?: 0f }
        val bodySupport = FloatArray(8) { frame.bodyVisibility[it].takeIf { v -> v.isFinite() } ?: 0f }
        val bodyValid = BooleanArray(8) { RawObservationAdapter.bodyPointValid(frame, it) }
        return PhoneRawObservation(
            sourceIndex = sourceIndex,
            timestampMs = frame.tMs.toDouble(),
            sourceWidth = frame.width,
            sourceHeight = frame.height,
            handXy = Array(2) { frame.hands[it]?.copyOf() ?: FloatArray(42) },
            handJointValid = Array(2) { side -> BooleanArray(21) { present[side] } },
            handProposalSupport = Array(2) { side ->
                FloatArray(21) { if (present[side]) RawObservationAdapter.HAND_SUPPORT else 0f }
            },
            // Candidate01 marks an absent hand's presence as NaN (fingerspelling reads isFinite()).
            handPresence = FloatArray(2) { if (present[it]) frame.handScore[it] else Float.NaN },
            handObserved = present.copyOf(),
            handProposalPresent = present.copyOf(),
            handRoiCenterSide = Array(2) { side -> frame.hands[side]?.let { roi(it, frame.width, frame.height) } ?: FloatArray(3) },
            bodyXy = bodyXy,
            bodySupport = bodySupport,
            bodyValid = bodyValid,
            bodyAvailable = bodyValid.count { it } >= 6,
            candidateTotalMs = totalMs?.takeIf { it.isFinite() && it >= 0.0 },
        )
    }

    /** Hand crop square like Candidate01's (median centre, 5-95 % extent x 1.8, 12-50 % of the short side). */
    fun roi(hand: FloatArray, width: Int, height: Int): FloatArray {
        val xs = (0 until 21).map { hand[it * 2] }.filter { it.isFinite() }.sorted()
        val ys = (0 until 21).map { hand[it * 2 + 1] }.filter { it.isFinite() }.sorted()
        if (xs.size < 5 || ys.size < 5) return FloatArray(3)
        val extent = maxOf(quantile(xs, 0.95f) - quantile(xs, 0.05f), quantile(ys, 0.95f) - quantile(ys, 0.05f))
        val short = minOf(width, height).toFloat()
        val side = (extent * 1.8f).coerceIn(short * 0.12f, short * 0.50f)
        return floatArrayOf(quantile(xs, 0.5f), quantile(ys, 0.5f), side)
    }

    private fun quantile(sorted: List<Float>, q: Float): Float {
        val position = q * (sorted.size - 1)
        val low = position.toInt()
        val high = minOf(low + 1, sorted.size - 1)
        return sorted[low] + (sorted[high] - sorted[low]) * (position - low)
    }
}

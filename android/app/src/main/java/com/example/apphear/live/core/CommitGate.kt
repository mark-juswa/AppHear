package com.example.apphear.live.core

// Copied from AppHear Live (I:/AppHearLive/repo @ 13846da); only the package changed.

/**
 * The single place where a model output becomes a committed word: ACCEPT, REJECT or UNCERTAIN.
 * Design follows the collaborator's PhoneCommitGate (branch jepjep-claude, F-001):
 * - REJECT: unusable model output; a hand missing in more than 30 % of the segment (Senya's
 *   max_missing, measured: true signs p90 = 21 %); hands stayed low; or the model says "_none"
 *   (not a sign: raising, lowering or holding the hands, trained Senya-style).
 * - UNCERTAIN: top-1 probability below [floor]; nothing is committed, alternatives are offered.
 * - ACCEPT otherwise.
 */
class CommitGate(
    val floor: Float = 0.30f,
    private val minHandFraction: Float = 0.7f,
    private val minRaisedFraction: Float = 0.3f,
    /** A wrist is "raised" when it is above shoulder line + this many shoulder widths. */
    private val raisedDepth: Float = 1.3f,
) {
    enum class Decision { ACCEPT, REJECT, UNCERTAIN }

    data class Result(
        val decision: Decision,
        val reason: String,
        val top: List<Pair<Int, Float>>,
    ) {
        val label: Int get() = top.first().first
        val probability: Float get() = top.first().second
    }

    /** @param noneIndex index of the "_none" (not a sign) output, or -1 when the model has none. */
    fun judge(frames: List<LandmarkFrame>, probabilities: FloatArray, noneIndex: Int = -1): Result {
        val top = probabilities.indices.sortedByDescending { probabilities[it] }.take(3).map { it to probabilities[it] }
        if (probabilities.isEmpty() || probabilities.any { !it.isFinite() }) {
            return Result(Decision.REJECT, "INVALID_OUTPUT", top.ifEmpty { listOf(0 to 0f) })
        }
        if (frames.isEmpty()) return Result(Decision.REJECT, "EMPTY_SEGMENT", top)
        val withHand = frames.count { it.handCount > 0 }
        if (withHand < frames.size * minHandFraction) return Result(Decision.REJECT, "NO_HAND", top)
        val raised = frames.count { raised(it) }
        if (raised < withHand * minRaisedFraction) return Result(Decision.REJECT, "HANDS_LOW", top)
        if (top.first().first == noneIndex) return Result(Decision.REJECT, "NOT_A_SIGN", top)
        if (top.first().second < floor) return Result(Decision.UNCERTAIN, "LOW_CONFIDENCE", top)
        return Result(Decision.ACCEPT, "OK", top)
    }

    /** True when some visible hand's wrist is inside the signing space (above the low line). */
    fun raised(frame: LandmarkFrame): Boolean {
        val lOk = RawObservationAdapter.bodyPointValid(frame, 0)
        val rOk = RawObservationAdapter.bodyPointValid(frame, 1)
        if (!lOk || !rOk) return frame.handCount > 0 // no body reference: do not reject
        val shoulderY = (frame.bodyXy[1] + frame.bodyXy[3]) / 2f
        val width = kotlin.math.hypot(frame.bodyXy[0] - frame.bodyXy[2], frame.bodyXy[1] - frame.bodyXy[3])
        val low = shoulderY + raisedDepth * width
        return frame.hands.any { it != null && it[1] < low }
    }
}

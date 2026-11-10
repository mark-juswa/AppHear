package com.example.apphear.live.core

// Copied from AppHear Live (I:/AppHearLive/repo @ 13846da); only the package changed.

import com.example.apphear.perceptionvnext.RecognitionV2

import kotlin.math.hypot

/**
 * MediaPipe Tasks output -> [LandmarkFrame] -> AppHear raw-v1 ([RecognitionV2.RawSequence]).
 *
 * Kotlin twin of `ml/apphear_live/adapter.py`; both apply the same rules:
 * - body = pose points 11,12,13,14,15,16,23,24; support = visibility; valid = support >= 0.30 and
 *   inside the image; body available = at least 6 valid points.
 * - each detected hand goes to the anatomical side whose pose wrist (15 left, 16 right) is nearest;
 *   with two hands the pairing with the smaller total distance wins. MediaPipe's handedness label is
 *   not used (it can name both hands the same and depends on mirroring).
 * - a present hand is observed: all joints valid, presence = handedness score,
 *   proposal support = [HAND_SUPPORT].
 */
object RawObservationAdapter {
    const val HAND_SUPPORT = 0.678f
    const val BODY_SUPPORT_THRESHOLD = 0.30f
    val POSE_BODY = intArrayOf(11, 12, 13, 14, 15, 16, 23, 24)
    private const val POSE_LEFT_WRIST = 15
    private const val POSE_RIGHT_WRIST = 16

    /**
     * @param handsNorm detected hands, each 42 floats of normalized (x, y) in the upright frame.
     * @param handScores handedness score per detected hand.
     * @param poseNorm 33 x (x, y, visibility) normalized, or null if no pose this frame.
     */
    fun frame(
        tMs: Long,
        width: Int,
        height: Int,
        handsNorm: List<FloatArray>,
        handScores: List<Float>,
        poseNorm: FloatArray?,
    ): LandmarkFrame {
        val bodyXy = FloatArray(16)
        val bodyVis = FloatArray(8)
        var leftWrist: FloatArray? = null
        var rightWrist: FloatArray? = null
        if (poseNorm != null) {
            require(poseNorm.size == 33 * 3)
            for ((i, p) in POSE_BODY.withIndex()) {
                bodyXy[i * 2] = poseNorm[p * 3] * width
                bodyXy[i * 2 + 1] = poseNorm[p * 3 + 1] * height
                bodyVis[i] = poseNorm[p * 3 + 2]
            }
            leftWrist = floatArrayOf(poseNorm[POSE_LEFT_WRIST * 3] * width, poseNorm[POSE_LEFT_WRIST * 3 + 1] * height)
            rightWrist = floatArrayOf(poseNorm[POSE_RIGHT_WRIST * 3] * width, poseNorm[POSE_RIGHT_WRIST * 3 + 1] * height)
        }
        val pixels = handsNorm.take(2).map { n ->
            FloatArray(42) { if (it % 2 == 0) n[it] * width else n[it] * height }
        }
        val sides = assignSides(pixels.map { floatArrayOf(it[0], it[1]) }, leftWrist, rightWrist, width)
        val hands = arrayOfNulls<FloatArray>(2)
        val scores = FloatArray(2)
        for ((k, side) in sides.withIndex()) {
            hands[side] = pixels[k]
            scores[side] = handScores[k]
        }
        return LandmarkFrame(tMs, width, height, hands, scores, bodyXy, bodyVis)
    }

    /** Anatomical side per hand wrist. Without a pose, the hand on the image's left is the signer's right. */
    fun assignSides(wrists: List<FloatArray>, leftWrist: FloatArray?, rightWrist: FloatArray?, width: Int): List<Int> {
        if (wrists.isEmpty()) return emptyList()
        val lw = leftWrist ?: floatArrayOf(width * 0.75f, 0f)
        val rw = rightWrist ?: floatArrayOf(width * 0.25f, 0f)
        fun d(w: FloatArray, p: FloatArray): Double {
            val v = hypot((w[0] - p[0]).toDouble(), (w[1] - p[1]).toDouble())
            return if (v.isFinite()) v else 1e9
        }
        if (wrists.size == 1) return listOf(if (d(wrists[0], lw) <= d(wrists[0], rw)) 0 else 1)
        val straight = d(wrists[0], lw) + d(wrists[1], rw)
        val crossed = d(wrists[0], rw) + d(wrists[1], lw)
        return if (straight <= crossed) listOf(0, 1) else listOf(1, 0)
    }

    fun bodyPointValid(frame: LandmarkFrame, point: Int): Boolean {
        val x = frame.bodyXy[point * 2]
        val y = frame.bodyXy[point * 2 + 1]
        val s = frame.bodyVisibility[point]
        return x.isFinite() && y.isFinite() && s.isFinite() && s >= BODY_SUPPORT_THRESHOLD &&
            x >= 0f && x < frame.width && y >= 0f && y < frame.height
    }

    /** Builds the raw-v1 sequence the V2 feature builder consumes. Timestamps must increase. */
    fun toRawSequence(frames: List<LandmarkFrame>): RecognitionV2.RawSequence {
        require(frames.isNotEmpty())
        val t = frames.size
        val handXy = FloatArray(t * 2 * 21 * 2) { Float.NaN }
        val support = FloatArray(t * 2 * 21)
        val jointValid = BooleanArray(t * 2 * 21)
        val presence = FloatArray(t * 2)
        val observed = BooleanArray(t * 2)
        val bodyXy = FloatArray(t * 16)
        val bodySupport = FloatArray(t * 8)
        val bodyValid = BooleanArray(t * 8)
        val bodyAvailable = BooleanArray(t)
        for ((f, frame) in frames.withIndex()) {
            for (side in 0..1) {
                val hand = frame.hands[side] ?: continue
                hand.copyInto(handXy, (f * 2 + side) * 42)
                for (j in 0 until 21) {
                    support[(f * 2 + side) * 21 + j] = HAND_SUPPORT
                    jointValid[(f * 2 + side) * 21 + j] = true
                }
                presence[f * 2 + side] = frame.handScore[side]
                observed[f * 2 + side] = true
            }
            var valid = 0
            for (p in 0 until 8) {
                bodyXy[f * 16 + p * 2] = frame.bodyXy[p * 2].takeIf { it.isFinite() } ?: 0f
                bodyXy[f * 16 + p * 2 + 1] = frame.bodyXy[p * 2 + 1].takeIf { it.isFinite() } ?: 0f
                bodySupport[f * 8 + p] = frame.bodyVisibility[p].takeIf { it.isFinite() } ?: 0f
                val ok = bodyPointValid(frame, p)
                bodyValid[f * 8 + p] = ok
                if (ok) valid++
            }
            bodyAvailable[f] = valid >= 6
        }
        return RecognitionV2.RawSequence(
            schema = RecognitionV2.RAW_SCHEMA,
            imageSemantics = "UPRIGHT_UNMIRRORED_SOURCE_RGB",
            frameIndex = IntArray(t) { it },
            timestampMs = DoubleArray(t) { frames[it].tMs.toDouble() },
            sourceSize = IntArray(t * 2) { if (it % 2 == 0) frames[it / 2].width else frames[it / 2].height },
            handXy = handXy,
            handProposalSupport = support,
            handJointValid = jointValid,
            handPresence = presence,
            handObserved = observed,
            bodyXy = bodyXy,
            bodySupport = bodySupport,
            bodyValid = bodyValid,
            bodyAvailable = bodyAvailable,
        )
    }
}

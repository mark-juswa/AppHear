package com.example.apphear.live.core

// Copied from AppHear Live (I:/AppHearLive/repo @ 13846da); only the package changed.

/**
 * One processed camera frame in upright, UNMIRRORED image pixels (the semantics the V4 model was
 * trained on). Hand sides are anatomical: 0 = signer's left hand, 1 = signer's right hand.
 */
class LandmarkFrame(
    val tMs: Long,
    val width: Int,
    val height: Int,
    /** [2] sides; each 42 floats = 21 joints x (x, y) in pixels, or null when that hand is absent. */
    val hands: Array<FloatArray?>,
    /** [2] MediaPipe handedness score of each present hand (0 when absent). */
    val handScore: FloatArray,
    /** 16 floats = 8 body points x (x, y) pixels: L/R shoulder, L/R elbow, L/R wrist, L/R hip. */
    val bodyXy: FloatArray,
    /** [8] MediaPipe visibility of the body points (0 when no pose). */
    val bodyVisibility: FloatArray,
) {
    val handCount: Int get() = (if (hands[0] != null) 1 else 0) + (if (hands[1] != null) 1 else 0)

    init {
        require(hands.size == 2 && handScore.size == 2)
        require(bodyXy.size == 16 && bodyVisibility.size == 8)
        hands.forEach { require(it == null || it.size == 42) }
    }
}

package com.example.apphear.live.core

// Copied from AppHear Live (I:/AppHearLive/repo @ 13846da); package changed (V2ParityTest: fixture git-ignored, skipped when absent).

/** Synthetic frames: a standing signer (shoulders at y=200) with hands that move or hold. */
object TestFrames {
    const val W = 640
    const val H = 480

    private val body = floatArrayOf(
        420f, 200f, 220f, 200f, // L/R shoulder (signer's left is on the image right)
        440f, 300f, 200f, 300f, // elbows
        430f, 380f, 210f, 380f, // wrists
        400f, 470f, 240f, 470f, // hips
    )

    /** A 21-joint hand of size ~60 px centred at (cx, cy). */
    fun hand(cx: Float, cy: Float): FloatArray = FloatArray(42) { i ->
        val j = i / 2
        if (i % 2 == 0) cx + (j % 5) * 12f - 24f else cy - (j / 5) * 15f
    }

    fun frame(tMs: Long, right: FloatArray?, left: FloatArray? = null): LandmarkFrame =
        LandmarkFrame(tMs, W, H, arrayOf(left, right), floatArrayOf(if (left != null) 0.95f else 0f, if (right != null) 0.95f else 0f),
            body.copyOf(), FloatArray(8) { 0.99f })

    /** Hand position over time: still at (x0,y), then moves to x1 over [moveMs], then holds. */
    fun stream(
        startMs: Long,
        durationMs: Long,
        fps: Int = 15,
        position: (Long) -> Pair<Float, Float>?,
    ): List<LandmarkFrame> {
        val step = 1000L / fps
        return (0 until durationMs / step).map { k ->
            val t = startMs + k * step
            val p = position(t - startMs)
            frame(t, p?.let { hand(it.first, it.second) })
        }
    }
}

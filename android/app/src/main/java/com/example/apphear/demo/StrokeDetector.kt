package com.example.apphear.demo

import android.content.Context
import org.json.JSONObject
import kotlin.math.exp
import kotlin.math.hypot

/**
 * Guided demo v2: counts sign movements (strokes) from the body pose, so CURRENT SIGN can reveal the next
 * word each time the signer finishes a movement. Same arithmetic as tools/guided_demo/strokes.py (the fit
 * and the parity fixture come from there). Works on positions, not speeds, so the count does not depend on
 * how many frames see a movement (frame rate, signing pace).
 *
 * Per wrist: its position relative to the shoulder midpoint in shoulder widths (lightly smoothed), the
 * anchor (where the last stroke ended) and the extreme (farthest point from the anchor since). A stroke ends
 * when, while a forearm is raised, a wrist's extreme is at least [StrokePolicy.distance] from its anchor and
 * the wrist came back from the extreme ([StrokePolicy.back] x distance) or held still
 * ([StrokePolicy.holdRadius] for [StrokePolicy.holdMs]). Not thread-safe: one camera thread.
 */
class StrokeDetector(private val policy: StrokePolicy) {
    private var t = Double.NaN
    private var width = 0.0
    private val pos = arrayOfNulls<DoubleArray>(2)
    private val anchor = arrayOfNulls<DoubleArray>(2)
    private val extreme = arrayOfNulls<DoubleArray>(2)
    private val ref = arrayOfNulls<DoubleArray>(2)
    private val still = DoubleArray(2)
    private var last = Double.NEGATIVE_INFINITY
    private var prevUp = false

    fun reset() {
        t = Double.NaN
        width = 0.0
        for (side in 0..1) {
            pos[side] = null; anchor[side] = null; extreme[side] = null; ref[side] = null; still[side] = 0.0
        }
        last = Double.NEGATIVE_INFINITY
        prevUp = false
    }

    /**
     * One analysed frame: [timeMs], body points as x/y pairs in source pixels (0/1 shoulders, 2/3 elbows,
     * 4/5 wrists, 6/7 hips) with their validity, and the source height. Returns true when a stroke ends here.
     */
    fun frame(timeMs: Double, bodyXy: FloatArray, bodyValid: BooleanArray, sourceHeight: Int): Boolean {
        if (!bodyValid[0] || !bodyValid[1]) { reset(); return false }
        val b = DoubleArray(bodyXy.size) { bodyXy[it].toDouble() } // double arithmetic, as the reference
        val shoulderWidth = hypot(b[0] - b[2], b[1] - b[3])
        if (shoulderWidth <= 1e-3) { reset(); return false }
        val midX = (b[0] + b[2]) * 0.5
        val midY = (b[1] + b[3]) * 0.5
        val first = t.isNaN()
        val dt = if (first) 0.0 else timeMs - t
        if (first) width = shoulderWidth
        else if (dt > 0) width += (1.0 - exp(-dt / WIDTH_SMOOTH_MS)) * (shoulderWidth - width)
        val a = if (first || dt <= 0 || policy.smoothMs <= 0) 1.0 else 1.0 - exp(-dt / policy.smoothMs)
        var up = false
        for (side in 0..1) {
            val wrist = 4 + side
            val elbow = 2 + side
            if (bodyValid[elbow] && bodyValid[wrist] &&
                b[wrist * 2 + 1] < b[elbow * 2 + 1] - RAISED_MARGIN * sourceHeight) up = true
        }
        val active = up || prevUp
        var fire = false
        for (side in 0..1) {
            val wrist = 4 + side
            if (!bodyValid[wrist]) continue
            val px = (b[wrist * 2] - midX) / width
            val py = (b[wrist * 2 + 1] - midY) / width
            val old = pos[side]
            val point = if (old == null) doubleArrayOf(px, py)
                else doubleArrayOf(old[0] + a * (px - old[0]), old[1] + a * (py - old[1]))
            pos[side] = point
            if (old == null || !active) {
                anchor[side] = point; extreme[side] = point; ref[side] = point
                still[side] = timeMs
                continue
            }
            val from = anchor[side]!!
            if (dist(point, from) > dist(extreme[side]!!, from)) extreme[side] = point
            if (dist(point, ref[side]!!) > policy.holdRadius) {
                ref[side] = point
                still[side] = timeMs
            }
            val far = dist(extreme[side]!!, from) >= policy.distance
            val turned = dist(point, extreme[side]!!) >= policy.back * policy.distance
            val held = timeMs - still[side] >= policy.holdMs
            if (far && (turned || held) && timeMs - last >= policy.refractoryMs) fire = true
        }
        if (fire) {
            last = timeMs
            for (side in 0..1) pos[side]?.let { anchor[side] = it; extreme[side] = it }
        }
        t = timeMs
        prevUp = up
        return fire
    }

    private fun dist(p: DoubleArray, q: DoubleArray) = hypot(p[0] - q[0], p[1] - q[1])

    private companion object {
        /** Forearm raised: wrist above its elbow by this share of the image height (as forearmRaised). */
        const val RAISED_MARGIN = 0.04
        const val WIDTH_SMOOTH_MS = 500.0
    }
}

/** Stroke detector thresholds, fitted by tools/guided_demo/strokes.py (assets/guided_demo/stroke_policy_v1.json). */
data class StrokePolicy(
    val distance: Double,
    val back: Double,
    val holdMs: Double,
    val holdRadius: Double,
    val refractoryMs: Double,
    val smoothMs: Double,
) {
    companion object {
        const val ASSET = "guided_demo/stroke_policy_v1.json"

        fun parse(text: String): StrokePolicy = JSONObject(text).getJSONObject("policy").run {
            StrokePolicy(getDouble("distance"), getDouble("back"), getDouble("hold_ms"), getDouble("hold_radius"),
                getDouble("refractory_ms"), getDouble("smooth_ms"))
        }

        fun load(context: Context): StrokePolicy =
            parse(context.assets.open(ASSET).bufferedReader().use { it.readText() })
    }
}

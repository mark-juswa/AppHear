package com.example.apphear.live.core

// Copied from AppHear Live (I:/AppHearLive/repo @ 13846da); only the package changed.

import kotlin.math.hypot

/**
 * Cuts the live landmark stream into sign segments without asking the signer to lower the hands.
 *
 * Adapted from Senya's MotionSegmenter (Apache-2.0, see NOTICE), extended from one hand to two:
 * - speed of a hand = mean (x, y) movement of its 21 joints since the previous frame / its hand
 *   size (largest wrist-to-joint distance) / seconds; frame speed = the faster hand; smoothed over
 *   the last 3 frames. A hand that appears or disappears counts as movement ([APPEAR_SPEED]).
 * - a segment STARTS when the smoothed speed rises above [Config.startSpeed] with a hand visible.
 * - it ENDS when the instant (unsmoothed, so no lag) speed stays below [Config.stopSpeed] for
 *   [Config.stopHoldMs] (the short hold that ends most signs), or no hand is seen for [Config.noHandMs], or it reaches [Config.maxMs]
 *   (then the next segment starts at once, so fluent signing keeps flowing).
 * - the segment keeps [Config.padMs] of frames before the start (at least one frame with [Config.leadFrame]).
 */
class SignSegmenter(private val config: Config = Config()) {

    data class Config(
        val startSpeed: Float = 1.0f,
        val stopSpeed: Float = 0.5f,
        val stopHoldMs: Long = 130,
        val padMs: Long = 150,
        val minMs: Long = 300,
        val maxMs: Long = 2500,
        val noHandMs: Long = 250,
        /**
         * liveSegLeadFrame: when the [padMs] lead pad holds no frame (frames >= [padMs] apart, i.e. the phone
         * runs below ~7 fps), the segment also keeps the last frame before the pad. Without it a low-fps segment
         * lacks the sign's first frame and the model calls it "_none" (docs/recognition-review-2026-11-15.md:
         * TEST 11 unseen signers at 6 fps 52.3 -> 66.4 %, phone-like 4-14 fps 57.1 -> 66.9 %, 15 fps unchanged).
         */
        val leadFrame: Boolean = false,
    )

    enum class EndReason { STILL, NO_HAND, MAX_LENGTH }

    class Segment(val startMs: Long, val endMs: Long, val frames: List<LandmarkFrame>, val reason: EndReason) {
        val durationMs: Long get() = endMs - startMs
    }

    data class Output(val active: Boolean, val speed: Float?, val segment: Segment?)

    private val history = ArrayDeque<LandmarkFrame>()
    private val speeds = ArrayDeque<Float>()
    private var prev: LandmarkFrame? = null
    private var active = false
    private var startMs = 0L
    private var belowSinceMs: Long? = null
    private var lastHandMs: Long? = null

    val isActive: Boolean get() = active

    /** Frames of the segment in progress (empty when idle). */
    fun currentFrames(): List<LandmarkFrame> =
        if (!active) emptyList() else history.filter { it.tMs >= startMs - config.padMs }

    fun reset() {
        history.clear(); speeds.clear(); prev = null; active = false; belowSinceMs = null; lastHandMs = null
    }

    fun onFrame(frame: LandmarkFrame): Output {
        prev?.let { require(frame.tMs > it.tMs) { "timestamps must increase" } }
        history.addLast(frame)
        while (frame.tMs - history.first().tMs > config.maxMs + config.padMs + config.stopHoldMs + 500) {
            history.removeFirst()
        }
        val smoothed = smoothedSpeed(frame)
        val rawSpeed = if (smoothed == null) null else speeds.lastOrNull()
        remember(frame)
        prev = frame
        if (frame.handCount > 0) lastHandMs = frame.tMs

        if (!active) {
            if (smoothed != null && smoothed > config.startSpeed && frame.handCount > 0) {
                active = true
                startMs = frame.tMs
                belowSinceMs = null
            }
            return Output(active, smoothed, null)
        }

        val end: Pair<Long, EndReason>? = when {
            frame.tMs - startMs >= config.maxMs -> frame.tMs to EndReason.MAX_LENGTH
            frame.handCount == 0 -> lastHandMs?.takeIf { frame.tMs - it >= config.noHandMs }?.let { it to EndReason.NO_HAND }
            rawSpeed != null && rawSpeed < config.stopSpeed -> {
                val since = belowSinceMs ?: frame.tMs.also { belowSinceMs = it }
                if (frame.tMs - since >= config.stopHoldMs) frame.tMs to EndReason.STILL else null
            }
            else -> {
                belowSinceMs = null
                null
            }
        }
        if (end == null) return Output(true, smoothed, null)
        val (endMs, reason) = end
        val from = startMs - config.padMs
        var frames = history.filter { it.tMs in from..endMs }
        var segmentStart = from
        if (config.leadFrame && frames.none { it.tMs < startMs }) {
            history.lastOrNull { it.tMs < from }?.let { lead ->
                frames = listOf(lead) + frames
                segmentStart = lead.tMs
            }
        }
        val segment = Segment(segmentStart, endMs, frames, reason).takeIf { endMs - startMs >= config.minMs }
        if (reason == EndReason.MAX_LENGTH) {
            // Still moving: continue straight into the next segment.
            startMs = frame.tMs
            belowSinceMs = null
        } else {
            active = false
            belowSinceMs = null
        }
        return Output(active, smoothed, segment)
    }

    private fun smoothedSpeed(frame: LandmarkFrame): Float? {
        val before = prev ?: return null
        val dt = (frame.tMs - before.tMs) / 1000f
        if (dt <= 0f) return null
        if (frame.handCount == 0 && before.handCount == 0) {
            speeds.clear()
            return null
        }
        var speed = 0f
        for (side in 0..1) {
            // A hand that drops out for up to DROPOUT_MS keeps its last position: detector flicker is not movement.
            val a = before.hands[side] ?: lastSeen[side]?.takeIf { before.tMs - lastSeenMs[side] <= DROPOUT_MS }
            val b = frame.hands[side] ?: lastSeen[side]?.takeIf { frame.tMs - lastSeenMs[side] <= DROPOUT_MS }
            val s = when {
                a != null && b != null -> {
                    val size = handSize(b)
                    if (size <= 0f) 0f else {
                        var moved = 0f
                        for (j in 0 until 21) moved += hypot(b[j * 2] - a[j * 2], b[j * 2 + 1] - a[j * 2 + 1])
                        moved / 21f / size / dt
                    }
                }
                a == null && b == null -> 0f
                else -> APPEAR_SPEED
            }
            speed = maxOf(speed, s)
        }
        speeds.addLast(speed)
        while (speeds.size > 3) speeds.removeFirst()
        return speeds.sum() / speeds.size
    }

    private val lastSeen = arrayOfNulls<FloatArray>(2)
    private val lastSeenMs = LongArray(2)

    private fun remember(frame: LandmarkFrame) {
        for (side in 0..1) frame.hands[side]?.let { lastSeen[side] = it; lastSeenMs[side] = frame.tMs }
    }

    companion object {
        /** Hand dropouts up to this long are bridged with the last seen hand. */
        const val DROPOUT_MS = 150L
        /** Speed assigned to a hand entering or leaving the frame (in hand sizes per second). */
        const val APPEAR_SPEED = 2.0f

        fun handSize(p: FloatArray): Float {
            var max = 0f
            for (j in 1 until 21) max = maxOf(max, hypot(p[j * 2] - p[0], p[j * 2 + 1] - p[1]))
            return max
        }
    }
}

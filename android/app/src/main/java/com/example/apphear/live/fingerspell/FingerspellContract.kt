package com.example.apphear.live.fingerspell

// Copied from AppHear Live (I:/AppHearLive/repo @ 3283210); only the package changed.

import kotlin.math.hypot

/**
 * Contract "apphear.fingerspell.v1" (Python twin: `ml/fingerspell/core.py`).
 *
 * Input per frame = one hand, 21 joints x (x, y) = 42 floats in PIXELS of the upright, unmirrored
 * frame (`LandmarkFrame.hands[side]`). Normalization (wrist subtract / hand size) is INSIDE the models.
 * Static model `[1,42] -> 24 letters` (A-Z without J, Z); motion model `[1,32,42] -> J, Z, _none`.
 */
object FingerspellContract {
    const val SCHEMA = "apphear.fingerspell.v1"
    const val POINTS = 21
    const val FLOATS = 42
    const val NONE_LABEL = "_none"
    val STATIC_LABELS: List<String> = "ABCDEFGHIKLMNOPQRSTUVWXY".map { it.toString() }
    val MOTION_LABELS: List<String> = listOf("J", "Z", NONE_LABEL)

    /**
     * The signing hand: the only present hand, or with two hands the one whose wrist is higher in the
     * image (smaller y); ties go to side 0. Stateless, so Python and Kotlin always agree.
     */
    fun chooseHand(hands: Array<FloatArray?>): Int? {
        val l = hands[0]?.takeIf { it.all(Float::isFinite) }
        val r = hands[1]?.takeIf { it.all(Float::isFinite) }
        return when {
            l == null && r == null -> null
            l == null -> 1
            r == null -> 0
            r[1] < l[1] -> 1
            else -> 0
        }
    }

    /** Largest (x, y) distance from the wrist to any other joint. */
    fun handSize(p: FloatArray): Float {
        var max = 0f
        for (i in 1 until POINTS) max = maxOf(max, hypot(p[i * 2] - p[0], p[i * 2 + 1] - p[1]))
        return max
    }
}

/** Senya motion settings, 2D. Speeds are in hand sizes per second. Published as `fingerspell/config.json`. */
data class MotionConfig(
    val t: Int = 32,
    val startSpeed: Float = 1.0f,
    val stopSpeed: Float = 0.5f,
    val stopHoldMs: Long = 200,
    val padMs: Long = 150,
    val minMs: Long = 300,
    val maxMs: Long = 2500,
    val maxMissing: Float = 0.25f,
    val minConfidence: Float = 0.7f,
    val replaceWindowMs: Long = 1000,
    /** Static letters a motion letter starts from: committing the motion letter replaces them. */
    val startShapes: Map<String, List<String>> = mapOf("J" to listOf("I"), "Z" to listOf("D")),
)

/** Hold-vote settings, time based so they work at the phone's 8-12 fps. Defaults tuned on VAL signers (held-letter simulation). */
data class StabilizerConfig(
    /** A frame votes only when the static model is at least this sure. */
    val minConfidence: Float = 0.3f,
    /** Votes are counted over this much recent still-hand time. */
    val windowMs: Long = 700,
    /** At least this many agreeing frames ... */
    val minVotes: Int = 3,
    /** ... and at least this share of the frames in the window. */
    val voteRatio: Float = 0.6f,
    /** A hand missing at least this long ends the letter (the same letter may follow again). */
    val gapMs: Long = 300,
    /** A hand missing at least this long adds a space. */
    val spaceAfterMs: Long = 1000,
)

data class LetterGuess(val label: String, val confidence: Float)

sealed class FingerspellEvent {
    data class Letter(val label: String) : FingerspellEvent()
    /** A motion letter (J, Z) replacing the static start letter just committed (I, D). */
    data class ReplaceLast(val label: String) : FingerspellEvent()
    /** Take back the last [count] characters (letters read while a J / Z movement was going on). */
    data class Undo(val count: Int) : FingerspellEvent()
    object Space : FingerspellEvent() {
        override fun toString() = "Space"
    }
}

/** Static letter model: 42 raw pixel floats -> probabilities in [FingerspellContract.STATIC_LABELS] order. */
fun interface StaticLetterClassifier {
    fun probabilities(hand: FloatArray): FloatArray
}

/** Motion letter model: T x 42 resampled frames -> probabilities in [FingerspellContract.MOTION_LABELS] order. */
fun interface MotionLetterClassifier {
    fun probabilities(frames: Array<FloatArray>): FloatArray
}

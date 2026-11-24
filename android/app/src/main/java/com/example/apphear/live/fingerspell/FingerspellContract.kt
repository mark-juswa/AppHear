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

    /**
     * Index tip minus middle tip along the pinky-MCP -> index-MCP axis, divided by the hand size; below 0 the index
     * finger has crossed over the middle finger (R). Mirror-invariant. Twin of `core.crossing` (same Float math).
     */
    fun crossing(p: FloatArray): Float {
        val ax = p[10] - p[34]
        val ay = p[11] - p[35]
        val n = hypot(ax.toDouble(), ay.toDouble()).toFloat()
        val size = handSize(p)
        if (n <= 0f || size <= 0f) return 0f
        val dx = p[16] - p[24]
        val dy = p[17] - p[25]
        return (dx * ax + dy * ay) / n / size
    }

    /**
     * R and U differ only by the crossing, and the model learned a looser R than many signers make: when the top two
     * letters are U then R and the index tip crossed by more than [threshold] hand sizes, read R (with R + U
     * probability). Twin of `core.ru_tiebreak`.
     */
    fun ruTiebreak(probs: FloatArray, hand: FloatArray, threshold: Double): FloatArray {
        if (threshold.isInfinite()) return probs
        val r = STATIC_LABELS.indexOf("R")
        val u = STATIC_LABELS.indexOf("U")
        var top1 = 0
        for (i in 1 until probs.size) if (probs[i] > probs[top1]) top1 = i
        var top2 = -1
        for (i in probs.indices) if (i != top1 && (top2 < 0 || probs[i] > probs[top2])) top2 = i
        if (top1 != u || top2 != r || crossing(hand).toDouble() >= -threshold) return probs
        val out = probs.copyOf()
        out[r] = probs[r] + probs[u]
        out[u] = 0f
        return out
    }

    /** Wrist-relative joints / hand size in Double, plain loops in the same order as `core.shape_of`. */
    fun shapeOf(p: FloatArray): DoubleArray {
        val wx = p[0].toDouble()
        val wy = p[1].toDouble()
        var size = 0.0
        for (i in 1 until POINTS) {
            val dx = p[2 * i].toDouble() - wx
            val dy = p[2 * i + 1].toDouble() - wy
            size = maxOf(size, Math.sqrt(dx * dx + dy * dy))
        }
        if (size <= 0.0) return DoubleArray(FLOATS)
        return DoubleArray(FLOATS) { k -> ((p[k].toDouble()) - (if (k % 2 == 0) wx else wy)) / size }
    }

    /** RMS per-joint distance between two [shapeOf] shapes (`core.shape_distance`). */
    fun shapeDistance(a: DoubleArray, b: DoubleArray): Double {
        var total = 0.0
        for (i in 0 until POINTS) {
            val dx = a[2 * i] - b[2 * i]
            val dy = a[2 * i + 1] - b[2 * i + 1]
            total += dx * dx + dy * dy
        }
        return Math.sqrt(total / POINTS)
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
    val minConfidence: Double = 0.7,
    val replaceWindowMs: Long = 1000,
    /** Static letters a motion letter starts from: committing the motion letter replaces them. */
    val startShapes: Map<String, List<String>> = mapOf("J" to listOf("I"), "Z" to listOf("D")),
    /**
     * Anchored J / Z (fix 2; off by default): after a committed start letter, the first movement (speed >=
     * [anchorSpeed] within [anchorAfterMs]) is classified on the window [onset - anchorPreMs, onset + anchorWindowMs]
     * instead of waiting for the speed segmenter's start/stop boundaries. Twin of `core.Engine._anchored`.
     */
    val anchor: Boolean = false,
    val anchorSpeed: Double = 0.5,
    val anchorAfterMs: Long = 1000,
    val anchorPreMs: Long = 150,
    val anchorWindowMs: Long = 500,
    val anchorAttempts: Int = 2,
    /** Watch after ANY held letter: replace it when it is the start shape (I; D, T), otherwise add the J / Z. */
    val anchorAny: Boolean = false,
) {
    /** [precise] + anchored J / Z (flag fingerspellFixes). Twin of `core.fixes_motion`; chosen on VAL signers. */
    fun fixes() = precise().copy(anchor = true, anchorAny = true, anchorSpeed = 0.5, anchorAfterMs = 1000, anchorPreMs = 150,
        anchorWindowMs = 700, anchorAttempts = 2, minConfidence = 0.95)

    /**
     * Precision-first (flag fingerspellPrecise, chosen on VAL signers): Z's start shape is read as T for most signers,
     * so a Z replaces a held T or D; J replaces a held I. The motion model must be >= 0.9 sure (0.7 let transitions
     * away from a real I / T turn into J / Z). Twin of `core.precise_motion`.
     */
    fun precise() = copy(startShapes = mapOf("J" to listOf("I"), "Z" to listOf("D", "T")), minConfidence = 0.9)
}

/** Hold-vote settings, time based so they work at the phone's 8-12 fps. Defaults tuned on VAL signers (held-letter simulation). */
data class StabilizerConfig(
    /** A frame votes only when the static model is at least this sure (Double: same comparison as Python). */
    val minConfidence: Double = 0.3,
    /** Votes are counted over this much recent still-hand time. */
    val windowMs: Long = 700,
    /** At least this many agreeing frames ... */
    val minVotes: Int = 3,
    /** ... and at least this share of the frames in the window. */
    val voteRatio: Double = 0.6,
    /** A hand missing at least this long ends the letter (the same letter may follow again). */
    val gapMs: Long = 300,
    /** A hand missing at least this long adds a space. */
    val spaceAfterMs: Long = 1000,
    // Precision options (off by default = the original hold-vote rules); Python twin `core.StabilizerConfig`.
    /** A frame votes only when the smoothed hand speed (hand sizes per second) is below this. */
    val stillSpeed: Double = Double.POSITIVE_INFINITY,
    /** The winning letter's votes must span at least this long. */
    val minHoldMs: Long = 0,
    /** After a letter, the next one needs the hand to move or drop first (no flip between look-alikes). */
    val onePerHold: Boolean = false,
    /** J / Z only right after a held (committed) letter: free hand movement never adds a letter. */
    val motionNeedsHold: Boolean = false,
    /** R/U tie-break threshold ([FingerspellContract.ruTiebreak]); infinite = off. */
    val ruCross: Double = Double.POSITIVE_INFINITY,
    /**
     * Hold lock v2 (fix 1; off when infinite): the one-per-hold lock also opens when the hand shape moved at least
     * this far from the committed shape ([FingerspellContract.shapeDistance]) on [releaseFrames] still frames in a
     * row, or when a different letter's votes at least [releaseVoteConf] sure span [releaseVoteMs] (0 = off).
     * Only a real movement or a hand drop then allows the same letter again (no repeats from jitter).
     */
    val releaseShape: Double = Double.POSITIVE_INFINITY,
    val releaseFrames: Int = 2,
    val releaseVoteMs: Long = 0,
    val releaseVoteConf: Double = 0.7,
) {
    /**
     * Precision-first (AppHear V3 Live Lab, flag fingerspellPrecise): a letter only for a still (< 0.3 hand sizes/s),
     * confident (>= 0.5) hold of at least 0.2 s, one letter per hold; J / Z only right after a held letter (with
     * [MotionConfig.precise] start shapes); R/U crossing tie-break at 0.03 hand sizes. Chosen on VAL signers.
     * Twin of `core.precise_stabilizer`; results in docs/fingerspell-r-j-z.md.
     */
    fun precise() = copy(minConfidence = 0.5, stillSpeed = 0.3, minHoldMs = 200, onePerHold = true,
        motionNeedsHold = true, ruCross = 0.03)

    /** [precise] + hold lock v2 (flag fingerspellFixes). Twin of `core.fixes_stabilizer`; chosen on VAL signers. */
    fun fixes() = precise().copy(releaseShape = 0.10, releaseFrames = 2, releaseVoteMs = 400, releaseVoteConf = 0.7)
}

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

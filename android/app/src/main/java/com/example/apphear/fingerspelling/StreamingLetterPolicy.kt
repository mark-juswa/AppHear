package com.example.apphear.fingerspelling

import kotlin.math.abs

/**
 * Streaming CTC letter policy (flag FINGERSPELL_STREAMING_ENABLED, asset fingerspelling/streaming_policy.json).
 *
 * The held-letter policy decodes a window that grows from the last commit with a SINGLE-letter
 * grammar. A handshape change in place leaves the previous letter in that window, so the decode
 * stays on the latched letter (or empty) until the hand leaves the camera and the window clears.
 *
 * This policy decodes the whole segment (frames since the last cut, Use, Clear or hand absence)
 * with the frozen model's own multi-letter greedy CTC path. Every letter onset carries a timestamp.
 * Letters older than [StreamingLetterConfig.freezeMs] are frozen; newer letters form a revisable
 * tail shown at once. A handshape change alone is enough: the CTC path itself marks the boundary.
 * Doubled letters need the model to separate them (a blank between two runs) or a hand absence.
 */
data class StreamingLetterConfig(
    val maximumObservations: Int = 64,
    val minimumUsable: Int = 2,
    val inferenceIntervalMs: Double = 0.0,
    val freezeMs: Double = 1500.0,
    val mergeMs: Double = 340.0,
    val edgeMs: Double = 340.0,
    val rearmMissingMs: Double = 800.0,
    val rearmMissingObservations: Int = 3,
    /**
     * A letter must be read continuously for this long (first to last frame of its CTC run) before it is
     * shown. Shorter runs are transitions between handshapes or misreads; 0 shows every run at once.
     */
    val minimumRunMs: Double = 0.0,
) {
    init {
        require(maximumObservations >= 8 && minimumUsable >= 1 && minimumUsable <= maximumObservations)
        require(inferenceIntervalMs >= 0 && freezeMs > 0 && mergeMs >= 0 && edgeMs >= 0)
        require(rearmMissingMs > 0 && rearmMissingObservations >= 2 && minimumRunMs >= 0)
    }
}

/** Greedy CTC path with frame positions. Same float32 blank-penalty arithmetic as [FingerspellCtcDecoder]. */
object FingerspellGreedyRuns {
    const val VERSION = "apphear.fingerspelling.greedy_runs.v1"
    data class Run(val label: Int, val first: Int, val last: Int)
    fun decode(logits: Array<FloatArray>, blankPenalty: Float = 0.5f): List<Run> {
        val runs = ArrayList<Run>(); var previous = 27
        for ((i, row) in logits.withIndex()) {
            require(row.size == 28 && row.all { it.isFinite() })
            var best = 0; var score = row[0]
            for (c in 1..27) {
                val value = row[c] - if (c == 27) blankPenalty else 0f
                if (value > score) { best = c; score = value }
            }
            if (best != 27) {
                if (best != previous) runs.add(Run(best, i, i)) else runs[runs.size - 1] = runs.last().copy(last = i)
            }
            previous = best
        }
        return runs
    }
}

class StreamingLetterPolicy(val config: StreamingLetterConfig) {
    private data class Emission(val letter: Char, val startMs: Double, var endMs: Double)

    private val observations = java.util.ArrayDeque<CommonObservation>()
    private var lastTimestamp: Double? = null
    private var lastRequest = Double.NEGATIVE_INFINITY
    private var lastDecision = Double.NEGATIVE_INFINITY
    private var missingStart: Double? = null
    private var missingCount = 0
    private var rearmedDuringAbsence = false
    private var allowSame = false
    private val frozen = StringBuilder()
    private var lastFrozen: Emission? = null
    private var tail: List<Emission> = emptyList()

    var epoch = 0; private set
    val preview get() = frozen.toString() + tail.joinToString("") { it.letter.toString() }
    /** Presentation-only latest decoded letter. */
    var currentLetter = ""; private set
    val windowCount get() = observations.size
    val waitingForHand get() = missingCount > 0
    val frozenText get() = frozen.toString()
    val tailText get() = tail.joinToString("") { it.letter.toString() }

    fun reset(clearPreview: Boolean = true, keepLatch: Boolean = false) {
        epoch++; observations.clear(); lastTimestamp = null; lastRequest = Double.NEGATIVE_INFINITY
        lastDecision = Double.NEGATIVE_INFINITY; missingStart = null; missingCount = 0
        rearmedDuringAbsence = false; currentLetter = ""
        if (keepLatch) tail.lastOrNull()?.let { lastFrozen = it }
        if (clearPreview) { frozen.setLength(0); tail = emptyList() }
        // keepLatch: after Use the still-held letter must not be appended again.
        if (!keepLatch) { lastFrozen = null; allowSame = false }
    }

    fun observe(observation: CommonObservation) {
        val t = observation.timestampMs
        require(t.isFinite() && (lastTimestamp == null || t > lastTimestamp!!)) { "Chronological observations required" }
        lastTimestamp = t
        if (HeldLetterPolicy.usable(observation)) {
            missingStart = null; missingCount = 0; rearmedDuringAbsence = false
        } else {
            currentLetter = ""
            if (missingStart == null) missingStart = t
            missingCount++
            if (!rearmedDuringAbsence && missingCount >= config.rearmMissingObservations &&
                t - missingStart!! >= config.rearmMissingMs) {
                // A sustained absence ends the segment: freeze the tail, allow the same letter again.
                freezeTail(); observations.clear(); epoch++; allowSame = true
                rearmedDuringAbsence = true
            }
        }
        if (rearmedDuringAbsence) return
        observations.addLast(observation.detached())
        if (observations.size > config.maximumObservations) {
            // Cut just after the last frozen letter when that is enough; otherwise drop the oldest frames.
            val end = lastFrozen?.endMs
            if (end != null && observations.count { it.timestampMs > end } <= config.maximumObservations) {
                while (observations.first.timestampMs <= end) observations.removeFirst()
            }
            while (observations.size > config.maximumObservations) observations.removeFirst()
            // A tail letter whose onset leaves the window can no longer be decoded: freeze it now.
            val windowStart = observations.first.timestampMs
            val leaving = tail.takeWhile { it.startMs < windowStart }
            if (leaving.isNotEmpty()) {
                for (e in leaving) { frozen.append(e.letter); lastFrozen = e }
                tail = tail.drop(leaving.size); allowSame = false
            }
        }
    }

    fun request(): List<CommonObservation>? {
        if (observations.isEmpty()) return null
        val t = observations.last.timestampMs
        if (t - lastRequest < config.inferenceIntervalMs) return null
        if (observations.count { HeldLetterPolicy.usable(it) } < config.minimumUsable) return null
        lastRequest = t
        return observations.toList()
    }

    /** [window] is the exact list returned by [request]; [runs] index into it. Returns true when the preview changed. */
    fun accept(requestEpoch: Int, window: List<CommonObservation>, runs: List<FingerspellGreedyRuns.Run>): Boolean {
        if (requestEpoch != epoch || window.isEmpty()) return false
        val now = window.last().timestampMs
        if (now <= lastDecision) return false
        lastDecision = now
        val before = preview
        val windowStart = window.first().timestampMs
        val nextTail = ArrayList<Emission>()
        var previousSame = false
        var latest = ""
        var previousLetter: Char? = null; var previousLast = -1
        // Frames of runs too short to be a letter: a blip inside a held letter must not split it in two.
        val transition = BooleanArray(window.size)
        for (run in runs) {
            require(run.label in 0..26 && run.first in window.indices && run.last in window.indices)
            if (run.label == 26) { previousLetter = null; continue } // SPACE is not part of the letter preview.
            val letter = 'A' + run.label
            val start = window[run.first].timestampMs; val end = window[run.last].timestampMs
            if (end - start < config.minimumRunMs) {
                for (i in run.first..run.last) transition[i] = true
                continue
            }
            latest = letter.toString()
            // Same letter split only by frames without a usable hand (or by a too-short blip) is one letter.
            val continuation = previousLetter == letter &&
                (previousLast + 1 until run.first).none { HeldLetterPolicy.usable(window[it]) && !transition[it] }
            previousLetter = letter; previousLast = run.last
            if (continuation) {
                if (nextTail.isNotEmpty()) nextTail.last().endMs = maxOf(nextTail.last().endMs, end)
                else lastFrozen?.takeIf { it.letter == letter }?.let { it.endMs = maxOf(it.endMs, end) }
                continue
            }
            val last = lastFrozen
            if (last != null) {
                if (start <= last.startMs) {
                    if (letter == last.letter && abs(start - last.startMs) <= config.mergeMs) previousSame = true
                    continue
                }
                // The frozen emission seen again with a shifted onset (non-causal encoder jitter).
                if (letter == last.letter && !previousSame && start <= last.endMs + config.mergeMs) {
                    if (nextTail.isEmpty()) last.endMs = maxOf(last.endMs, end)
                    previousSame = true; continue
                }
                // Held letter re-emitted at a cut edge: the decoder did not separate it from the frozen one.
                if (letter == last.letter && !previousSame && !allowSame && nextTail.isEmpty() &&
                    start < windowStart + config.edgeMs) continue
            }
            if (nextTail.isEmpty() && start <= now - config.freezeMs) {
                val e = Emission(letter, start, end)
                frozen.append(letter); lastFrozen = e; allowSame = false; previousSame = true
                continue
            }
            nextTail.add(Emission(letter, start, end))
        }
        tail = nextTail
        currentLetter = latest
        return preview != before
    }

    private fun freezeTail() {
        for (e in tail) { frozen.append(e.letter); lastFrozen = e }
        tail = emptyList()
    }
}

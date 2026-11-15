package com.example.apphear.live.fingerspell

import kotlin.math.ln
import kotlin.math.min

/**
 * Streaming letter decoder (v2) for natural AND held fingerspelling. Python twin: `ml/fingerspell/stream.py`
 * `StreamDecoder` (same arithmetic, in Double).
 *
 * Online Viterbi over {transition, 24 static letters} on the static model's per-frame probabilities.
 * Entering a letter costs [StreamConfig.penalty]; a repeated letter needs a transition in between. The
 * transition scores ln(blankP) + speedGain * min(speed, 3) (hand sizes per second). Letters entered more
 * than [StreamConfig.lagMs] ago are committed and never change; a letter shorter than
 * [StreamConfig.minRunMs] on the best path is a transition. A hand rising into view is a transition for
 * [StreamConfig.onsetMs]; a hand gone for [StreamConfig.spaceAfterMs] adds a space. Not thread-safe.
 */
class StreamDecoder(val config: StreamConfig = StreamConfig()) {
    /** A committed static letter and the time its run started on the best path. */
    data class Letter(val label: String, val entryMs: Long)

    private var score = DoubleArray(N) { if (it == 0) 0.0 else NEG }
    private val back = ArrayList<IntArray>()
    private val times = ArrayList<Long>()
    var committedState = 0
    private var lastEntryMs: Long? = null
    /** Recent letter-to-letter times: the signer's pace. */
    private val intervals = ArrayList<Long>()
    private var noHandSinceMs: Long? = null
    private var handSinceMs: Long? = null
    private var spaceEmitted = false
    var outputEmptyOrSpace = true

    fun reset() {
        score = DoubleArray(N) { if (it == 0) 0.0 else NEG }
        back.clear(); times.clear()
        committedState = 0
        lastEntryMs = null; intervals.clear()
        noHandSinceMs = null; handSinceMs = null
        spaceEmitted = false
        outputEmptyOrSpace = true
    }

    /** [probs]: the 24 static probabilities, or null without a hand. Returns committed letters / spaces. */
    fun onFrame(tMs: Long, probs: FloatArray?, speed: Float?): List<Any> {
        val c = config
        val events = ArrayList<Any>(2)
        val em = DoubleArray(N)
        if (probs == null) {
            val since = noHandSinceMs ?: tMs.also { noHandSinceMs = it }
            if (tMs - since >= c.gapMs) handSinceMs = null
            for (i in 1 until N) em[i] = NEG
            em[0] = 0.0
        } else {
            noHandSinceMs = null
            spaceEmitted = false
            val since = handSinceMs ?: tMs.also { handSinceMs = it }
            em[0] = ln(c.blankP) + c.speedGain * min((speed ?: 0f).toDouble(), 3.0)
            if (tMs - since < c.onsetMs) for (i in 1 until N) em[i] = NEG
            else for (i in 1 until N) em[i] = ln(probs[i - 1].toDouble() + 1e-8)
        }
        step(em, tMs)
        events.addAll(commit(tMs - c.lagMs, final = false))
        if (probs == null) {
            val gone = tMs - noHandSinceMs!!
            if (gone >= c.lagMs) events.addAll(commit(tMs, final = true))
            if (gone >= c.spaceAfterMs && !spaceEmitted && !outputEmptyOrSpace) {
                spaceEmitted = true
                outputEmptyOrSpace = true
                events += FingerspellEvent.Space
            }
        }
        return events
    }

    /** Commits everything decided so far (used before a motion letter, and at the end). */
    fun flush(): List<Any> = if (times.isEmpty()) emptyList() else commit(times.last(), final = true)

    /** Letters of the best path that are not committed yet (display only). */
    fun preview(): String {
        if (back.isEmpty()) return ""
        val path = trace()
        val sb = StringBuilder()
        var prev = committedState
        for (s in path) {
            if (s != 0 && s != prev) sb.append(FingerspellContract.STATIC_LABELS[s - 1])
            prev = s
        }
        return sb.toString()
    }

    /** After the text was edited (Backspace / Clear): forget the undecided part. */
    fun sync(emptyOrEndsWithSpace: Boolean) {
        reset()
        outputEmptyOrSpace = emptyOrEndsWithSpace
    }

    private fun step(em: DoubleArray, tMs: Long) {
        val s = score
        val pen = config.penalty
        val bp = IntArray(N)
        val next = DoubleArray(N)
        var k = 0
        for (i in 1 until N) if (s[i] > s[k]) k = i
        next[0] = s[k] + em[0]; bp[0] = k
        // best and second-best letter (first index wins ties, like numpy's stable argsort)
        var top1 = 0
        for (i in 1 until 24) if (s[i + 1] > s[top1 + 1]) top1 = i
        var top2 = -1
        for (i in 0 until 24) if (i != top1 && (top2 < 0 || s[i + 1] > s[top2 + 1])) top2 = i
        for (j in 0 until 24) {
            val other = (if (j == top1) s[top2 + 1] else s[top1 + 1]) - pen
            val otherFrom = (if (j == top1) top2 else top1) + 1
            var enter = s[0] - pen
            var enterFrom = 0
            if (other > enter) { enter = other; enterFrom = otherFrom }
            val stay = s[j + 1]
            if (stay >= enter) { next[j + 1] = stay + em[j + 1]; bp[j + 1] = j + 1 }
            else { next[j + 1] = enter + em[j + 1]; bp[j + 1] = enterFrom }
        }
        var max = next[0]
        for (i in 1 until N) if (next[i] > max) max = next[i]
        for (i in 0 until N) next[i] -= max
        score = next
        back += bp
        times += tMs
    }

    private fun trace(): IntArray {
        var state = 0
        for (i in 1 until N) if (score[i] > score[state]) state = i
        val path = IntArray(back.size)
        for (i in back.indices.reversed()) {
            path[i] = state
            state = back[i][state]
        }
        return path
    }

    /** Minimum letter duration: fixed, or [StreamConfig.runRatio] x the median recent pace, clamped. */
    private fun minRun(): Double {
        val c = config
        if (c.runRatio <= 0.0) return c.minRunMs.toDouble()
        val base = if (intervals.isEmpty()) c.minRunFloorMs.toDouble() else {
            val sorted = intervals.sorted()
            val m = sorted.size / 2
            c.runRatio * (if (sorted.size % 2 == 1) sorted[m].toDouble() else (sorted[m - 1] + sorted[m]) / 2.0)
        }
        return minOf(c.minRunMs.toDouble(), maxOf(c.minRunFloorMs.toDouble(), base))
    }

    private fun dt(): Long = if (times.size >= 2) times[times.size - 1] - times[times.size - 2] else 80

    private fun commit(untilMs: Long, final: Boolean): List<Any> {
        var n = times.count { it <= untilMs }
        if (n == 0) return emptyList()
        val path = trace()
        val events = ArrayList<Any>(2)
        var prev = committedState
        var i = 0
        while (i < n) {
            val s = path[i]
            if (s == 0 || s == prev) { prev = s; i++; continue }
            var j = i
            while (j + 1 < path.size && path[j + 1] == s) j++
            val ongoing = j == path.size - 1 && !final
            val dur = times[j] - times[i] + dt()
            if (dur < minRun()) {
                if (ongoing) { n = i; break }          // too short so far: decide when the run ends
                i = j + 1                               // a transition, not a letter
                prev = if (prev == s) 0 else prev
                continue
            }
            outputEmptyOrSpace = false
            val entry = times[i]
            lastEntryMs?.let { if (entry - it < 3000) { intervals += entry - it; if (intervals.size > 4) intervals.removeAt(0) } }
            lastEntryMs = entry
            events += Letter(FingerspellContract.STATIC_LABELS[s - 1], entry)
            prev = s; i++
        }
        if (n == 0) return events
        committedState = prev
        repeat(n) { back.removeAt(0); times.removeAt(0) }
        return events
    }

    private companion object {
        const val N = 25
        const val NEG = -1e9
    }
}

/** Stream decoder settings (best on VAL signers; Python twin `stream.StreamConfig`, same defaults). */
data class StreamConfig(
    val blankP: Double = 0.1,
    val penalty: Double = 2.0,
    val speedGain: Double = 0.0,
    val lagMs: Long = 300,
    val spaceAfterMs: Long = 1000,
    val onsetMs: Long = 250,
    val minRunMs: Long = 250,
    /** > 0: the minimum follows the signer's pace (ratio x median letter-to-letter time), within [minRunFloorMs, minRunMs]. */
    val runRatio: Double = 0.3,
    val minRunFloorMs: Long = 0,
    val gapMs: Long = 300,
)

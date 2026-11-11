package com.example.apphear.live.fingerspell

import kotlin.math.hypot

/**
 * Recognition orchestrator step 2: notices fingerspelling while the screen is in WORD mode, so the app can
 * switch by itself instead of waiting for a question or the mode pill. Pure Kotlin; twin of
 * `tools/orchestrator/arbitration_study.py` (the "both" detector).
 *
 * Spelling = the letter engine committed [minLetters]+ letters within [letterWindowMs] AND, over the last
 * [windowMs], one hand stayed in place ([maxTravel] hand sizes) while its shape kept changing
 * ([minShapeChange]). Held-out signers: 99 % of held-letter phrases found (median 2.4 s), false alarms on
 * 0.4-0.6 % of word signs. Natural-speed spelling is not found (the letter engine cannot read it either).
 */
class SpellingSpotter(
    private val windowMs: Long = 1_000,
    private val letterWindowMs: Long = 3_000,
    private val maxTravel: Float = 0.6f,
    private val minShapeChange: Float = 0.3f,
    private val minLetters: Int = 2,
) {
    private class Frame(val tMs: Long, val hands: Int, val wristX: Float, val wristY: Float, val size: Float, val shape: FloatArray?)

    private val frames = ArrayDeque<Frame>()
    private val letters = ArrayDeque<Long>()

    /** A letter was committed within the letter window. */
    val lettersRecent: Boolean get() = letters.isNotEmpty()

    fun reset() {
        frames.clear()
        letters.clear()
    }

    /** One analysed frame: both hands' 21 joints in pixels (null when absent) and letters committed now. */
    fun onFrame(tMs: Long, hands: Array<FloatArray?>, lettersCommitted: Int): Boolean {
        repeat(lettersCommitted) { letters.addLast(tMs) }
        while (letters.isNotEmpty() && tMs - letters.first() > letterWindowMs) letters.removeFirst()
        frames.addLast(frameOf(tMs, hands))
        while (tMs - frames.first().tMs > windowMs) frames.removeFirst()
        return letters.size >= minLetters && still()
    }

    private fun frameOf(tMs: Long, hands: Array<FloatArray?>): Frame {
        val present = hands.filterNotNull()
        // The larger (nearer) hand is the one spelling.
        val hand = present.maxByOrNull(FingerspellContract::handSize)
        val size = hand?.let(FingerspellContract::handSize) ?: 0f
        if (hand == null || !size.isFinite() || size <= 0f) return Frame(tMs, present.size, Float.NaN, Float.NaN, Float.NaN, null)
        val shape = FloatArray(42) { i -> (hand[i] - hand[i % 2]) / size }
        return Frame(tMs, present.size, hand[0], hand[1], size, shape)
    }

    private fun still(): Boolean {
        if (frames.size < 4 || frames.last().tMs - frames.first().tMs < windowMs * 0.6) return false
        if (frames.count { it.hands == 1 } < 0.8 * frames.size) return false
        val valid = frames.filter { it.shape != null }
        if (valid.size < 4) return false
        val size = valid.map { it.size }.sorted().let { (it[(it.size - 1) / 2] + it[it.size / 2]) / 2f }
        val mx = valid.map { it.wristX }.sorted().let { (it[(it.size - 1) / 2] + it[it.size / 2]) / 2f }
        val my = valid.map { it.wristY }.sorted().let { (it[(it.size - 1) / 2] + it[it.size / 2]) / 2f }
        val travel = valid.maxOf { hypot(it.wristX - mx, it.wristY - my) } / size
        var change = 0f
        for (k in 1 until valid.size) {
            val a = valid[k - 1].shape!!
            val b = valid[k].shape!!
            var sum = 0f
            for (j in 0 until 21) sum += hypot(b[j * 2] - a[j * 2], b[j * 2 + 1] - a[j * 2 + 1])
            change += sum / 21f
        }
        return travel <= maxTravel && change >= minShapeChange
    }
}

package com.example.apphear.live.core

/**
 * A context word list (schoolWordLists): only these glosses may be committed while it is set.
 *
 * [restrict] keeps the listed glosses and "_none", sets every other output to 0 and renormalizes, so the
 * commit gate decides on the list exactly like a model trained on the list would rank it. Measured offline
 * on held-out signers with the same rule (I:/AppHearLive/school_vocab/tools/streams.py, `decide(keep=...)`):
 * wrong words drop by half or more; signs outside the list are mostly rejected, some become a list word.
 */
class WordContext private constructor(val name: String, private val keep: BooleanArray, val size: Int) {

    fun restrict(probabilities: FloatArray): FloatArray {
        if (probabilities.size != keep.size) return probabilities
        var sum = 0.0
        for (i in probabilities.indices) if (keep[i]) sum += probabilities[i]
        if (!(sum > 0.0) || !sum.isFinite()) return probabilities
        return FloatArray(probabilities.size) { i -> if (keep[i]) (probabilities[i] / sum).toFloat() else 0f }
    }

    fun allows(index: Int): Boolean = keep.getOrElse(index) { false }

    companion object {
        /** null when no listed gloss is in [vocabulary] (an empty list would reject every sign). */
        fun of(name: String, glosses: Collection<String>, vocabulary: List<String>): WordContext? {
            val wanted = glosses.toSet()
            val keep = BooleanArray(vocabulary.size) { vocabulary[it] in wanted }
            val size = keep.count { it }
            if (size == 0) return null
            val none = vocabulary.indexOf(RecognitionEngine.NONE)
            if (none >= 0) keep[none] = true
            return WordContext(name, keep, size)
        }
    }
}

package com.example.apphear.live.core

// Copied from AppHear Live (I:/AppHearLive/repo @ 13846da). V3 changes: package; Committed carries all probabilities.

import com.example.apphear.perceptionvnext.RecognitionV2

/** Runs the word model on one V2 view and returns one probability per gloss (236 words, optionally + "_none"). */
fun interface WordClassifier {
    fun classify(view: RecognitionV2.TemporalView): FloatArray
}

/**
 * Continuous recognition core, no Android imports.
 *
 * Camera thread: [onFrame] feeds the segmenter and says what needs classifying (a finished segment,
 * and at most every [partialEveryMs] a live preview of the segment in progress).
 * Worker thread: [decide] / [preview] run the model and the commit gate.
 */
class RecognitionEngine(
    private val classifier: WordClassifier,
    val glosses: List<String>,
    private val segmenter: SignSegmenter = SignSegmenter(),
    val gate: CommitGate = CommitGate(),
    private val maxFps: Double = 15.0,
    private val maxRows: Int = 32,
    private val partialEveryMs: Long = 300,
    private val minPartialMs: Long = 250,
) {
    sealed class Event {
        abstract val segment: SignSegmenter.Segment
        data class Committed(val word: String, val probability: Float, val alternatives: List<Pair<String, Float>>,
                             override val segment: SignSegmenter.Segment,
                             /** Every model output (AppHear V3: top-5 evidence for Context Assist / sentence assist). */
                             val probabilities: FloatArray = FloatArray(0)) : Event()
        data class Uncertain(val alternatives: List<Pair<String, Float>>, override val segment: SignSegmenter.Segment) : Event()
        data class Rejected(val reason: String, override val segment: SignSegmenter.Segment) : Event()
    }

    data class Step(
        val active: Boolean,
        val speed: Float?,
        val finished: SignSegmenter.Segment?,
        val previewFrames: List<LandmarkFrame>?,
    )

    private var lastPreviewMs: Long? = null

    /** Last committed word; the same word cannot be committed again until the hands leave or another word is committed (Senya rule). */
    private var lastWord: String? = null
    @Volatile private var handsLeft = true
    private var noHandSinceMs: Long? = null
    private val noneIndex = glosses.indexOf(NONE)

    /** schoolWordLists: the question's word list, or null (all words). Set from the UI thread, read by the model thread. */
    @Volatile var context: WordContext? = null

    /** Model thread, for the log: the top-3 before the word list of the last [decide] ("" without a list). */
    var lastUnlisted: String = ""
        private set

    /** True while a sign segment is in progress. */
    val isSigning: Boolean get() = segmenter.isActive

    fun onFrame(frame: LandmarkFrame): Step {
        val out = segmenter.onFrame(frame)
        if (frame.handCount == 0) {
            val since = noHandSinceMs ?: frame.tMs.also { noHandSinceMs = it }
            if (frame.tMs - since >= HANDS_LEFT_MS) handsLeft = true
        } else {
            noHandSinceMs = null
        }
        var preview: List<LandmarkFrame>? = null
        if (out.active && out.segment == null) {
            val current = segmenter.currentFrames()
            val span = if (current.isEmpty()) 0L else current.last().tMs - current.first().tMs
            if (span >= minPartialMs && frame.tMs - (lastPreviewMs ?: Long.MIN_VALUE / 2) >= partialEveryMs) {
                preview = current
                lastPreviewMs = frame.tMs
            }
        }
        if (!out.active) lastPreviewMs = null
        return Step(out.active, out.speed, out.segment, preview)
    }

    fun reset() {
        segmenter.reset()
        lastPreviewMs = null
        lastWord = null
        handsLeft = true
    }

    /** Call after the user edits the sentence (backspace / clear / chosen alternative). */
    fun onTranscriptEdited() {
        lastWord = null
    }

    fun decide(segment: SignSegmenter.Segment): Event {
        val raw = classifier.classify(view(segment.frames))
        val list = context
        lastUnlisted = if (list == null) "" else raw.indices.sortedByDescending { raw[it] }.take(3)
            .joinToString("|") { "${glossName(it)}${if (list.allows(it)) "" else "*"}:${"%.2f".format(raw[it])}" }
        val probs = list?.restrict(raw) ?: raw
        val r = gate.judge(segment.frames, probs, noneIndex)
        val alternatives = r.top.filter { it.first != noneIndex }.map { glossName(it.first) to it.second }
        if (r.decision == CommitGate.Decision.ACCEPT) {
            val word = glossName(r.label)
            val repeat = word == lastWord && !handsLeft
            if (repeat) return Event.Rejected("REPEAT", segment)
            lastWord = word
            handsLeft = false
            return Event.Committed(word, r.probability, alternatives, segment, probs)
        }
        return when (r.decision) {
            CommitGate.Decision.UNCERTAIN -> Event.Uncertain(alternatives, segment)
            else -> Event.Rejected(r.reason, segment)
        }
    }

    /** Best guess for the sign in progress (display only, never committed). */
    fun preview(frames: List<LandmarkFrame>): Pair<String, Float>? {
        if (frames.count { it.handCount > 0 } < 2) return null
        val p = classifier.classify(view(frames)).let { context?.restrict(it) ?: it }
        val best = p.indices.filter { it != noneIndex }.maxByOrNull { p[it] } ?: return null
        return glossName(best) to p[best]
    }

    /** At most [maxFps] and at most [maxRows] observations, so the fast 32-row model always fits. */
    fun view(frames: List<LandmarkFrame>): RecognitionV2.TemporalView {
        val kept = ArrayList<LandmarkFrame>(frames.size)
        val span = if (frames.isEmpty()) 0L else frames.last().tMs - frames.first().tMs
        val stepMs = maxOf(1000.0 / maxFps, span / (maxRows - 1.0) + 0.5)
        for (f in frames) {
            val last = kept.lastOrNull()
            if (last == null || f.tMs - last.tMs >= stepMs - 1.0) kept.add(f)
        }
        if (kept.size > maxRows) {
            val even = (0 until maxRows).map { kept[(it.toLong() * (kept.size - 1) / (maxRows - 1)).toInt()] }.distinct()
            kept.clear()
            kept.addAll(even)
        }
        return RecognitionV2.temporalView(
            RawObservationAdapter.toRawSequence(kept), RecognitionV2.TemporalCondition.DENSE,
        )
    }

    private fun glossName(index: Int): String = glosses.getOrElse(index) { "?" }

    companion object {
        const val NONE = "_none"
        const val HANDS_LEFT_MS = 400L

        /** "HELLO" from "HELLO", "EAT" from "EAT1", "BAG" from "BAG2": display form of a gloss. */
        fun displayWord(gloss: String): String = gloss.trimEnd { it.isDigit() }.ifEmpty { gloss }
    }
}

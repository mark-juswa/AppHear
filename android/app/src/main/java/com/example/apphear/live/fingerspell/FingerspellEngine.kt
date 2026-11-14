package com.example.apphear.live.fingerspell

// Copied from AppHear Live (I:/AppHearLive/repo @ 3283210); only the package changed.

import com.example.apphear.live.core.LandmarkFrame

/** What the fingerspelling engine shows after one frame. */
data class FingerspellOutput(
    val tMs: Long,
    /** Side of the signing hand (0 = signer's left, 1 = right), or null with no hand. */
    val side: Int?,
    /** Static model's top letter for this frame (null with no hand or no model). */
    val letter: String?,
    val confidence: Float,
    val status: Status,
    /** The segmenter is inside a hand movement (also true for a short dropout during a movement). */
    val moving: Boolean,
    /** 0..1 progress of the letter collecting votes towards a commit. */
    val holdProgress: Float,
    /** Letter collecting votes (may differ from [letter] on a single noisy frame). */
    val leadingLetter: String?,
    /** Motion model result when a movement just ended (J, Z or _none), else null. */
    val motionGuess: LetterGuess?,
    /** Committed events of this frame, in order: apply them to the text. */
    val events: List<FingerspellEvent>,
) {
    enum class Status { NO_MODEL, NO_HAND, MOVING, HOLDING }
}

/**
 * Senya-style ASL fingerspelling (A-Z) on AppHear Live's [LandmarkFrame]:
 * signing hand -> static letter model every frame -> hold-vote commits; hand movement -> segmenter ->
 * motion model (J, Z, _none) -> J/Z commits (replacing a just-committed I/D); space after the hand drops.
 * Thread-safe; pure Kotlin (the TFLite models come in through the two classifier interfaces).
 * Python twin: `ml/fingerspell/core.py` `Engine`.
 */
class FingerspellEngine(
    private var staticModel: StaticLetterClassifier?,
    private var motionModel: MotionLetterClassifier?,
    private var motionConfig: MotionConfig = MotionConfig(),
    private var stabilizerConfig: StabilizerConfig = StabilizerConfig(),
    /** Non-null: letters come from the streaming decoder (v2, natural + held spelling) instead of hold-vote. */
    private val streamConfig: StreamConfig? = null,
) {
    private val lock = Any()
    private var decoder = streamConfig?.let { StreamDecoder(it) }
    /** Stream path: static letters committed since the last space / motion letter. */
    private val recent = ArrayList<StreamDecoder.Letter>()
    /** Last signing-hand side (precision mode: a side switch drops the votes). */
    private var prevSide: Int? = null
    private var stabilizer = LetterStabilizer(stabilizerConfig, motionConfig)
    private var segmenter = MotionSegmenter(motionConfig)

    fun onFrame(frame: LandmarkFrame): FingerspellOutput = synchronized(lock) {
        val side = FingerspellContract.chooseHand(frame.hands)
        val hand = side?.let { frame.hands[it] }
        val static = staticModel
        if (static == null) {
            return FingerspellOutput(frame.tMs, side, null, 0f, FingerspellOutput.Status.NO_MODEL, false, 0f, null, null, emptyList())
        }
        decoder?.let { return@synchronized streamFrame(frame, side, hand, static, it) }
        if (side != null && prevSide != null && side != prevSide && stabilizerConfig.onePerHold) stabilizer.clearVotes()
        if (side != null) prevSide = side
        val guess = hand?.let {
            best(FingerspellContract.ruTiebreak(static.probabilities(it), it, stabilizerConfig.ruCross), FingerspellContract.STATIC_LABELS)
        }
        val motion = motionModel
        val seg = if (motion != null) segmenter.onFrame(frame.tMs, hand) else MotionSegmenter.Output(false, null)
        val motionGuess = seg.segment?.let { s -> motion?.let { best(it.probabilities(s.frames), FingerspellContract.MOTION_LABELS) } }
        val events = ArrayList<FingerspellEvent>(2)
        if (seg.segment != null && motionGuess != null) {
            stabilizer.onMotion(frame.tMs, seg.segment.startMs, motionGuess)?.let { events += it }
        }
        stabilizer.onFrame(frame.tMs, guess, handPresent = hand != null, moving = seg.moving, speed = segmenter.lastSpeed)?.let { events += it }
        val status = when {
            hand == null -> FingerspellOutput.Status.NO_HAND
            seg.moving -> FingerspellOutput.Status.MOVING
            else -> FingerspellOutput.Status.HOLDING
        }
        FingerspellOutput(
            frame.tMs, side, guess?.label, guess?.confidence ?: 0f, status, seg.moving,
            stabilizer.holdProgress(), stabilizer.leadingLetter(), motionGuess, events,
        )
    }

    /** Twin of `ml/fingerspell/stream.py` `StreamEngine.on_frame`. */
    private fun streamFrame(frame: LandmarkFrame, side: Int?, hand: FloatArray?, static: StaticLetterClassifier,
                            d: StreamDecoder): FingerspellOutput {
        val probs = hand?.let { static.probabilities(it) }
        val guess = probs?.let { best(it, FingerspellContract.STATIC_LABELS) }
        val motion = motionModel
        val seg = segmenter.onFrame(frame.tMs, hand)
        val speed = if (hand != null) segmenter.lastSpeed else null
        val events = ArrayList<FingerspellEvent>(2)
        fun take(raw: List<Any>) {
            for (e in raw) when (e) {
                is StreamDecoder.Letter -> { events += FingerspellEvent.Letter(e.label); recent += e; if (recent.size > 8) recent.removeAt(0) }
                else -> { events += e as FingerspellEvent; recent.clear() }
            }
        }
        take(d.onFrame(frame.tMs, probs, speed))
        var motionGuess: LetterGuess? = null
        val segment = seg.segment
        if (segment != null && motion != null) {
            motionGuess = best(motion.probabilities(segment.frames), FingerspellContract.MOTION_LABELS)
            if (motionGuess.label != FingerspellContract.NONE_LABEL && motionGuess.confidence.toDouble() >= motionConfig.minConfidence) {
                take(d.flush())
                // letters read DURING the movement were the moving hand, not letters: take them back
                var undo = 0
                while (recent.isNotEmpty() && recent.last().entryMs in segment.startMs..segment.endMs) { recent.removeAt(recent.size - 1); undo++ }
                if (undo > 0) events += FingerspellEvent.Undo(undo)
                val shapes = motionConfig.startShapes[motionGuess.label].orEmpty()
                val last = recent.lastOrNull()
                val replace = last != null && last.label in shapes && last.entryMs >= segment.startMs - motionConfig.replaceWindowMs
                events += if (replace) FingerspellEvent.ReplaceLast(motionGuess.label) else FingerspellEvent.Letter(motionGuess.label)
                d.outputEmptyOrSpace = false
                d.committedState = 0
                recent.clear()
            }
        }
        val status = when {
            hand == null -> FingerspellOutput.Status.NO_HAND
            seg.moving -> FingerspellOutput.Status.MOVING
            else -> FingerspellOutput.Status.HOLDING
        }
        return FingerspellOutput(frame.tMs, side, guess?.label, guess?.confidence ?: 0f, status, seg.moving,
            0f, d.preview().lastOrNull()?.toString(), motionGuess, events)
    }

    /** Call after the user edits the spelled text (Backspace / Clear). */
    fun onTextEdited(emptyOrEndsWithSpace: Boolean) = synchronized(lock) {
        stabilizer.syncWithText(emptyOrEndsWithSpace)
        decoder?.sync(emptyOrEndsWithSpace)
        recent.clear()
    }

    /**
     * Swap models (e.g. once they finish loading off the main thread) and start fresh. Pass the
     * configs published with the models (`FingerspellModels.motionConfig` / `.stabilizerConfig`).
     */
    fun setModels(
        static: StaticLetterClassifier?,
        motion: MotionLetterClassifier?,
        motionConfig: MotionConfig = this.motionConfig,
        stabilizerConfig: StabilizerConfig = this.stabilizerConfig,
    ) = synchronized(lock) {
        staticModel = static
        motionModel = motion
        this.motionConfig = motionConfig
        this.stabilizerConfig = stabilizerConfig
        resetLocked()
    }

    /** Start fresh (e.g. when switching into fingerspelling mode). Keeps the models. */
    fun reset() = synchronized(lock) { resetLocked() }

    private fun resetLocked() {
        stabilizer = LetterStabilizer(stabilizerConfig, motionConfig)
        segmenter = MotionSegmenter(motionConfig)
        decoder = streamConfig?.let { StreamDecoder(it) }
        recent.clear()
        prevSide = null
    }

    companion object {
        fun best(probs: FloatArray, labels: List<String>): LetterGuess {
            require(probs.size == labels.size) { "MODEL_OUTPUT_MISMATCH ${probs.size} != ${labels.size}" }
            var k = 0
            for (i in probs.indices) if (probs[i] > probs[k]) k = i
            return LetterGuess(labels[k], probs[k])
        }
    }
}

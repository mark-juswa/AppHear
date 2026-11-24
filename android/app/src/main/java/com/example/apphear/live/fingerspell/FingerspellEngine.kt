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
    // Anchored J / Z (fix 2): recent frames, the committed start letter and the movement onset.
    private val recentFrames = ArrayDeque<Pair<Long, FloatArray?>>()
    private var anchorLetter: String? = null
    private var anchorAtMs = 0L
    private var onsetMs: Long? = null
    private var attempts = 0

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
        // Anchored J / Z replace the segmenter's J / Z (fix 2).
        val segment = if (motionConfig.anchor) null else seg.segment
        var motionGuess = segment?.let { s -> motion?.let { best(it.probabilities(s.frames), FingerspellContract.MOTION_LABELS) } }
        val events = ArrayList<FingerspellEvent>(2)
        if (segment != null && motionGuess != null) {
            stabilizer.onMotion(frame.tMs, segment.startMs, motionGuess)?.let { events += it }
        }
        val shape = if (hand != null && !stabilizerConfig.releaseShape.isInfinite()) FingerspellContract.shapeOf(hand) else null
        val committed = stabilizer.onFrame(frame.tMs, guess, handPresent = hand != null, moving = seg.moving,
            speed = segmenter.lastSpeed, shape = shape)
        committed?.let { events += it }
        if (motionConfig.anchor && motion != null) {
            val (event, anchoredGuess) = anchored(frame.tMs, hand, committed, motion)
            if (anchoredGuess != null) motionGuess = anchoredGuess
            event?.let { events += it }
        }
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

    /** Fix 2, twin of `core.Engine._anchored`: watch for J / Z right after a committed start letter. */
    private fun anchored(tMs: Long, hand: FloatArray?, committed: FingerspellEvent?,
                         motion: MotionLetterClassifier): Pair<FingerspellEvent?, LetterGuess?> {
        val m = motionConfig
        recentFrames.addLast(tMs to hand)
        val keep = m.anchorPreMs + m.anchorWindowMs + m.anchorAfterMs + 500
        while (recentFrames.isNotEmpty() && tMs - recentFrames.first().first > keep) recentFrames.removeFirst()
        if (committed != null) {
            if (committed is FingerspellEvent.Letter && (m.anchorAny || committed.label in startLetters())) {
                anchorLetter = committed.label; anchorAtMs = tMs; onsetMs = null; attempts = 0
            } else {
                anchorLetter = null; onsetMs = null
            }
            return null to null
        }
        val letter = anchorLetter ?: return null to null
        val gone = stabilizer.noHandSince
        if (hand == null && gone != null && tMs - gone >= stabilizerConfig.gapMs) {
            anchorLetter = null; onsetMs = null
            return null to null
        }
        val speed = if (hand != null) segmenter.lastSpeed else null
        val onset = onsetMs
        if (onset == null) {
            if (tMs - anchorAtMs > m.anchorAfterMs) anchorLetter = null
            else if (speed != null && speed.toDouble() >= m.anchorSpeed) onsetMs = tMs
            return null to null
        }
        if (tMs < onset + m.anchorWindowMs) return null to null
        val a0 = onset - m.anchorPreMs
        val a1 = onset + m.anchorWindowMs
        val span = recentFrames.filter { it.first in a0..a1 }
        val withHand = span.mapNotNull { f -> f.second?.let { f.first to it } }
        onsetMs = null
        attempts++
        var guess: LetterGuess? = null
        if (withHand.size >= 3 && withHand.size >= (1.0 - m.maxMissing.toDouble()) * span.size) {
            guess = best(motion.probabilities(MotionSegmenter.resample(withHand, a0, a1, m.t)), FingerspellContract.MOTION_LABELS)
            val isStart = letter in m.startShapes[guess.label].orEmpty()
            if (guess.label != FingerspellContract.NONE_LABEL && guess.confidence.toDouble() >= m.minConfidence &&
                (isStart || m.anchorAny)) {
                anchorLetter = null
                return stabilizer.anchoredMotion(tMs, guess.label, isStart) to guess
            }
        }
        if (attempts >= m.anchorAttempts) anchorLetter = null
        return null to guess
    }

    private fun startLetters(): Set<String> = motionConfig.startShapes.values.flatten().toSet()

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
        recentFrames.clear()
        anchorLetter = null
        onsetMs = null
        attempts = 0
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

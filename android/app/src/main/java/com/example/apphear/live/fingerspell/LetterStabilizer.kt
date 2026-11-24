package com.example.apphear.live.fingerspell

// Copied from AppHear Live (I:/AppHearLive/repo @ 3283210); only the package changed.

/**
 * Turns noisy per-frame letter guesses into committed letters and spaces (Senya's PredictionStabilizer,
 * adapted to the phone's 8-13 fps). Python twin: `ml/fingerspell/core.py` `Stabilizer`.
 *
 * - A static letter commits when, over the last [StabilizerConfig.windowMs] of still-hand frames, one
 *   letter has >= minVotes confident votes and >= voteRatio of the frames. Movement clears the votes.
 * - The same letter is not committed twice in a row unless the hand moved (a bounce/slide, the ASL way
 *   to sign a double letter) or was gone for >= gapMs. Shorter dropouts are ignored.
 * - A motion letter (J, Z) replaces the static start letter (I, D) committed just before it.
 * - A space is added once the hand has been gone for >= spaceAfterMs (not at the start, not twice).
 */
class LetterStabilizer(
    private val config: StabilizerConfig = StabilizerConfig(),
    private val motion: MotionConfig = MotionConfig(),
) {
    private class Vote(val tMs: Long, val label: String?, val confidence: Float)
    private class Committed(val label: String, val atMs: Long, val isStatic: Boolean)

    private val window = ArrayDeque<Vote>()
    private var lastStatic: String? = null
    private var noHandSinceMs: Long? = null
    private var spaceEmitted = false
    private var outputEmptyOrSpace = true
    private var blocked: Set<String> = emptySet()
    private var lastCommit: Committed? = null
    private var wasMoving = false
    /** onePerHold: a letter was committed during this hold. */
    private var locked = false
    /** Lock v2: shape when the last static letter committed, and still frames in a row away from it. */
    private var commitShape: DoubleArray? = null
    private var changedFrames = 0

    /** When the hand went missing (null while a hand is present). */
    val noHandSince: Long? get() = noHandSinceMs

    /** The tracked signing hand switched sides: its votes are not this hand's. */
    fun clearVotes() = window.clear()

    fun onFrame(tMs: Long, guess: LetterGuess?, handPresent: Boolean, moving: Boolean, speed: Float? = 0f,
                shape: DoubleArray? = null): FingerspellEvent? {
        if (!handPresent) return onNoHand(tMs)
        noHandSinceMs = null // a dropout shorter than gapMs changed nothing (see onNoHand)
        spaceEmitted = false
        val still = config.stillSpeed == Double.POSITIVE_INFINITY || (speed != null && speed.toDouble() < config.stillSpeed)
        val lockV2 = !config.releaseShape.isInfinite()
        if (moving || (!still && !lockV2)) {
            window.clear()
            wasMoving = true
            locked = false
            changedFrames = 0
            return null
        }
        if (!still) {
            // Lock v2: a small, fast change (jitter, a finger flick) is not a new hold: no votes, lock kept.
            window.clear()
            changedFrames = 0
            return null
        }
        if (wasMoving) {
            wasMoving = false
            lastStatic = null
        }
        val committed = commitShape
        if (lockV2 && locked && committed != null && shape != null) {
            if (FingerspellContract.shapeDistance(shape, committed) >= config.releaseShape) {
                changedFrames++
                if (changedFrames >= config.releaseFrames) locked = false // shape changed: a new letter may come
            } else {
                changedFrames = 0
            }
        }
        window.addLast(Vote(tMs, guess?.takeIf { it.confidence.toDouble() >= config.minConfidence }?.label, guess?.confidence ?: 0f))
        while (window.isNotEmpty() && tMs - window.first().tMs > config.windowMs) window.removeFirst()
        val top = top() ?: return null
        if (top.second < config.minVotes || top.second < config.voteRatio * window.size) return null
        if (top.first == lastStatic || top.first in blocked) return null
        if (config.onePerHold && locked && !strictVote(top.first)) return null
        if (config.minHoldMs > 0) {
            val ts = window.filter { it.label == top.first }
            if (ts.last().tMs - ts.first().tMs < config.minHoldMs) return null
        }
        locked = true
        commitShape = shape
        changedFrames = 0
        window.clear()
        lastStatic = top.first
        blocked = emptySet()
        return emit(FingerspellEvent.Letter(top.first), tMs, isStatic = true)
    }

    /** Lock v2: a different letter opens the lock when its confident votes span [StabilizerConfig.releaseVoteMs]. */
    private fun strictVote(label: String): Boolean {
        if (config.releaseVoteMs <= 0) return false
        val ts = window.filter { it.label == label && it.confidence.toDouble() >= config.releaseVoteConf }
        return ts.size >= config.minVotes && ts.last().tMs - ts.first().tMs >= config.releaseVoteMs
    }

    /** Fix 2: an anchored J / Z replaces the start letter just committed, or follows another held letter. */
    fun anchoredMotion(nowMs: Long, label: String, replace: Boolean = true): FingerspellEvent {
        window.clear()
        lastStatic = null
        blocked = motion.startShapes[label].orEmpty().toSet()
        locked = false
        changedFrames = 0
        return emit(if (replace) FingerspellEvent.ReplaceLast(label) else FingerspellEvent.Letter(label), nowMs, isStatic = false)
    }

    /** 0..1: how close the current majority letter is to a commit (for a hold ring in the UI). */
    fun holdProgress(): Float = top()?.let { minOf(1f, it.second.toFloat() / config.minVotes) } ?: 0f

    /** The letter currently collecting votes, if any. */
    fun leadingLetter(): String? = top()?.first

    /** Call when a motion segment ended and the motion model classified it. */
    fun onMotion(nowMs: Long, segmentStartMs: Long, guess: LetterGuess): FingerspellEvent? {
        if (guess.label == FingerspellContract.NONE_LABEL || guess.confidence.toDouble() < motion.minConfidence) return null
        val shapes = motion.startShapes[guess.label].orEmpty()
        val last = lastCommit
        val replace = last != null && last.isStatic && last.label in shapes &&
            last.atMs >= segmentStartMs - motion.replaceWindowMs
        val held = last != null && last.isStatic && last.atMs >= segmentStartMs - motion.replaceWindowMs
        if (config.motionNeedsHold && !held) return null
        window.clear()
        lastStatic = null
        blocked = shapes.toSet()
        val event = if (replace) FingerspellEvent.ReplaceLast(guess.label) else FingerspellEvent.Letter(guess.label)
        return emit(event, nowMs, isStatic = false)
    }

    /** Call after the user edits the text (Backspace / Clear). */
    fun syncWithText(emptyOrEndsWithSpace: Boolean) {
        outputEmptyOrSpace = emptyOrEndsWithSpace
        lastStatic = null
        blocked = emptySet()
        lastCommit = null
        window.clear()
    }

    /** Most frequent voting label; ties go to the earlier label in STATIC_LABELS. */
    private fun top(): Pair<String, Int>? {
        var best: Pair<String, Int>? = null
        for (label in FingerspellContract.STATIC_LABELS) {
            val n = window.count { it.label == label }
            if (n > 0 && (best == null || n > best.second)) best = label to n
        }
        return best
    }

    private fun onNoHand(tMs: Long): FingerspellEvent? {
        val since = noHandSinceMs ?: tMs.also { noHandSinceMs = it }
        val gone = tMs - since
        if (gone < config.gapMs) return null
        window.clear()
        lastStatic = null
        blocked = emptySet()
        wasMoving = false
        locked = false
        changedFrames = 0
        if (spaceEmitted || outputEmptyOrSpace || gone < config.spaceAfterMs) return null
        spaceEmitted = true
        return emit(FingerspellEvent.Space, tMs, isStatic = false)
    }

    private fun emit(event: FingerspellEvent, tMs: Long, isStatic: Boolean): FingerspellEvent {
        outputEmptyOrSpace = event is FingerspellEvent.Space
        lastCommit = when (event) {
            is FingerspellEvent.Letter -> Committed(event.label, tMs, isStatic)
            is FingerspellEvent.ReplaceLast -> Committed(event.label, tMs, isStatic)
            FingerspellEvent.Space -> null
            is FingerspellEvent.Undo -> null
        }
        return event
    }
}

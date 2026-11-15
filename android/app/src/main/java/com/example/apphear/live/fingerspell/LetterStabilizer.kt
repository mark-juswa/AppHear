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
    private class Vote(val tMs: Long, val label: String?)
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

    /** The tracked signing hand switched sides: its votes are not this hand's. */
    fun clearVotes() = window.clear()

    fun onFrame(tMs: Long, guess: LetterGuess?, handPresent: Boolean, moving: Boolean, speed: Float? = 0f): FingerspellEvent? {
        if (!handPresent) return onNoHand(tMs)
        noHandSinceMs = null // a dropout shorter than gapMs changed nothing (see onNoHand)
        spaceEmitted = false
        val still = config.stillSpeed == Double.POSITIVE_INFINITY || (speed != null && speed.toDouble() < config.stillSpeed)
        if (moving || !still) {
            window.clear()
            wasMoving = true
            locked = false
            return null
        }
        if (wasMoving) {
            wasMoving = false
            lastStatic = null
        }
        window.addLast(Vote(tMs, guess?.takeIf { it.confidence.toDouble() >= config.minConfidence }?.label))
        while (window.isNotEmpty() && tMs - window.first().tMs > config.windowMs) window.removeFirst()
        val top = top() ?: return null
        if (top.second < config.minVotes || top.second < config.voteRatio * window.size) return null
        if (top.first == lastStatic || top.first in blocked) return null
        if (config.onePerHold && locked) return null
        if (config.minHoldMs > 0) {
            val ts = window.filter { it.label == top.first }
            if (ts.last().tMs - ts.first().tMs < config.minHoldMs) return null
        }
        locked = true
        window.clear()
        lastStatic = top.first
        blocked = emptySet()
        return emit(FingerspellEvent.Letter(top.first), tMs, isStatic = true)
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

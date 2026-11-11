package com.example.apphear.coordination

import com.example.apphear.fingerspelling.RecognitionMode
import java.util.Locale

/** The kind of answer a hearing question asks for; each one is usually fingerspelled. */
enum class SpellingIntent { NAME, PLACE, SPELL, PROGRAM, COLLEGE, SECTION, SUBJECT }
data class ContextModeRule(val kind: SpellingIntent, val pattern: Regex)

/**
 * Words allowed around a rule's question ("Hi, what's your name again?"). Anything else around it
 * still fails, so statements and compound questions ("What is your name and age?") stay in WORD.
 */
data class QuestionFillers(val leading: List<String> = emptyList(), val trailing: List<String> = emptyList())

data class CoordinationState(
    val mode: RecognitionMode, val hearingTurnId: Long?, val hint: SpellingIntent?,
    val automatic: Boolean, val responseStarted: Boolean, val lastConfirmedSpelling: String,
    val boundHearingTurnId: Long?,
)

/** Pure camera-executor policy. Never reads recognizer scores or supplies recognition text. */
class RecognitionCoordinator(rules: List<ContextModeRule>, initial: RecognitionMode,
                             fillers: QuestionFillers = QuestionFillers()) {
    private val matchers: List<Pair<SpellingIntent, Regex>> = rules.map { rule ->
        fun group(words: List<String>) = words.joinToString("|") { Regex.escape(it) }
        val lead = if (fillers.leading.isEmpty()) "" else "(?:(?:${group(fillers.leading)}) )*"
        val trail = if (fillers.trailing.isEmpty()) "" else "(?: (?:${group(fillers.trailing)}))*"
        rule.kind to Regex(lead + "(?:" + rule.pattern.pattern + ")" + trail)
    }
    private var mode = initial
    private var turnId: Long? = null
    private var highestTurn = 0L
    private var closedThrough = 0L
    private var consumedThrough = 0L
    private var hint: SpellingIntent? = null
    private var boundTurn: Long? = null
    private var bindInitialContext = initial == RecognitionMode.FINGERSPELL
    private var readySeen = false
    private var started = false
    private var automatic = false
    private var lastConfirmed = ""
    /** The signer picked a mode by hand during this hearing turn: nothing switches by itself until the next. */
    private var manualThisTurn = false
    @Volatile var state = snapshot(); private set

    fun classify(text: String): SpellingIntent? {
        // Punctuation from speech-to-text ("Hi, what's your name?") becomes a word break.
        val normalized = text.lowercase(Locale.ROOT).replace('’','\'')
            .replace(Regex("[?!.,;:]"), " ").replace(Regex("\\s+"), " ").trim()
        return matchers.firstOrNull { it.second.matches(normalized) }?.first
    }

    fun context(id: Long?, text: String) {
        if (id == null) {
            closedThrough = maxOf(closedThrough, highestTurn)
            turnId = null; hint = null; bindInitialContext = false; publish(); return
        }
        if (id < highestTurn || id <= closedThrough) return
        if (id != turnId) {
            highestTurn = id; turnId = id; hint = classify(text); manualThisTurn = false
            started = mode == RecognitionMode.FINGERSPELL
        }
        if (bindInitialContext) { boundTurn = id; bindInitialContext = false }
        publish()
    }

    /** Uses only existing idle state + current real input visibility, with no new timeout. */
    fun observation(wordIdle: Boolean, usableHand: Boolean): RecognitionMode? {
        if (mode != RecognitionMode.WORD) return null
        if (wordIdle) readySeen = true
        if (readySeen && (usableHand || !wordIdle)) started = true
        val id = turnId
        if (wordIdle && !usableHand && !started && hint != null && id != null && id > consumedThrough) {
            consumedThrough = id; boundTurn = id; automatic = true; mode = RecognitionMode.FINGERSPELL
            publish(); return mode
        }
        publish(); return null
    }

    fun wordActivity(committed: Boolean = false) {
        if (mode == RecognitionMode.WORD && (readySeen || committed)) { started = true; publish() }
    }

    /** Explicit override wins for the entire current turn, including delayed provider updates. */
    fun manual(next: RecognitionMode): RecognitionMode? {
        turnId?.let { consumedThrough = maxOf(consumedThrough, it) }
        bindInitialContext = false; automatic = false; manualThisTurn = true
        if (next == mode) { publish(); return null }
        mode = next; boundTurn = if (next == RecognitionMode.FINGERSPELL) turnId else null
        started = true; readySeen = false; publish(); return next
    }

    /**
     * turnInterpreter: the hands show fingerspelling while in WORD (letters held in place, see SpellingSpotter).
     * Switches unless the signer chose a mode by hand during this turn.
     */
    fun spellingSeen(): RecognitionMode? {
        if (mode != RecognitionMode.WORD || manualThisTurn) return null
        mode = RecognitionMode.FINGERSPELL; automatic = true; started = true; boundTurn = turnId
        turnId?.let { consumedThrough = maxOf(consumedThrough, it) }
        publish(); return mode
    }

    fun complete(actualConfirmedText: String): RecognitionMode {
        require(mode == RecognitionMode.FINGERSPELL && actualConfirmedText.isNotBlank())
        require(actualConfirmedText.all { it in 'A'..'Z' || it == ' ' })
        lastConfirmed = actualConfirmedText
        turnId?.let { consumedThrough = maxOf(consumedThrough, it) }
        mode = RecognitionMode.WORD; automatic = false; started = true; boundTurn = null
        readySeen = false; publish(); return mode
    }

    fun pause() { readySeen = false; started = true; publish() }
    private fun snapshot() = CoordinationState(mode,turnId,hint,automatic,started,lastConfirmed,boundTurn)
    private fun publish() { state = snapshot() }
}

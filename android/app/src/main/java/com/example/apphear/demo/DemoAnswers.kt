package com.example.apphear.demo

/**
 * Guided demo v2 (guidedDemoLlm): placeholders in signer lines ("Room {room}.") and the phone-side checks
 * every Gemini result passes before it is used. Pure Kotlin, unit-tested.
 */
enum class PlaceholderKind {
    /** Read from the fingerspelling model's letters (a name, program or section). */
    SPELLED,
    /** No model reads number signs: chosen by Gemini from the conversation, else the topic's default. */
    NUMBER,
    /** A word sign the paused word model cannot read during the answer: chosen like [NUMBER]. */
    WORD,
}

object DemoPlaceholders {
    val KINDS: Map<String, PlaceholderKind> = buildMap {
        listOf("name", "professor", "program", "section", "school", "place")
            .forEach { put(it, PlaceholderKind.SPELLED) }
        listOf("age", "year_level", "student_id", "room", "floor", "amount", "grade", "time")
            .forEach { put(it, PlaceholderKind.NUMBER) }
        listOf("day", "date", "destination", "building", "subject", "document", "event")
            .forEach { put(it, PlaceholderKind.WORD) }
    }

    private val SLOT = Regex("""\{([a-z_]+)\}""")

    /** Known placeholder names in [text], in order, each once. */
    fun names(text: String): List<String> =
        SLOT.findAll(text).map { it.groupValues[1] }.filter { it in KINDS }.distinct().toList()

    /** [text] with each known placeholder that has a value in [values] replaced by it. */
    fun fill(text: String, values: Map<String, String>): String =
        SLOT.replace(text) { m -> values[m.groupValues[1]]?.takeIf { m.groupValues[1] in KINDS } ?: m.value }

    /**
     * A signer line ready to sign: its first spelled placeholder becomes the fingerspelling reading
     * (`{spelled}`, "FS" in the gloss), every other placeholder takes its value from [values]
     * (Gemini's choice or the topic's default). Lines without placeholders come back unchanged.
     */
    fun prepare(step: DemoStep, values: Map<String, String>): DemoStep {
        val names = names(step.text + " " + (step.gloss ?: ""))
        if (names.isEmpty()) return step
        val slot = step.slot ?: names.firstOrNull { KINDS[it] == PlaceholderKind.SPELLED }
        fun line(text: String, spelledAs: String) = fill(
            if (slot == null) text else text.replace("{$slot}", spelledAs),
            values.filterKeys { it != slot },
        )
        return step.copy(
            text = line(step.text, DemoGloss.SPELLED),
            gloss = step.gloss?.let { line(it, "FS").uppercase() },
            spell = step.spell || slot != null,
            slot = slot,
        )
    }

    /** The placeholders of [step] whose value Gemini may choose (numbers and word signs). */
    fun chosen(step: DemoStep): List<String> =
        names(step.text + " " + (step.gloss ?: "")).filter { KINDS[it] != PlaceholderKind.SPELLED }
}

/** Gemini's written answer: the sentence and, unit by unit, its English words and the sign for them. */
data class WrittenUnit(val words: String, val sign: String)

sealed interface WrittenAnswer {
    data class Answer(val answer: DemoAnswer) : WrittenAnswer
    /** An inappropriate question: the signer declines. */
    data object Decline : WrittenAnswer
}

/** Phone-side checks: anything Gemini returns is used only if it passes. */
object DemoAnswerValidator {
    const val MAX_UNITS = 8
    const val MAX_WORDS = 20
    private val SIGN = Regex("""[A-Z0-9#][A-Z0-9#:\-]*""")
    private val NUMBER = Regex("""(?i)[0-9][0-9A-Za-z ,.:/\-]*""")
    private val WORD = Regex("""[A-Za-z0-9][A-Za-z0-9 .'\-]*""")

    private fun tokens(text: String) =
        text.lowercase().split(Regex("\\s+")).map { w -> w.filter { it.isLetterOrDigit() } }.filter { it.isNotEmpty() }

    /**
     * The answer to sign, or null when it breaks a rule: 1-[MAX_UNITS] units, at most [MAX_WORDS] words,
     * no empty unit, the units' words are exactly the sentence's words, each sign a plain gloss token.
     */
    fun answer(sentence: String, units: List<WrittenUnit>): DemoAnswer? {
        val text = sentence.trim().replace(Regex("\\s+"), " ")
        if (text.isEmpty() || '{' in text || '}' in text || units.size !in 1..MAX_UNITS) return null
        val words = tokens(text)
        if (words.size > MAX_WORDS) return null
        if (units.any { tokens(it.words).isEmpty() || it.sign.isBlank() }) return null
        if (units.flatMap { tokens(it.words) } != words) return null
        val signs = units.map { it.sign.trim().uppercase().replace(Regex("\\s+"), "-") }
        if (signs.any { !SIGN.matches(it) }) return null
        return DemoAnswer(text, signs.joinToString(" "))
    }

    /**
     * Whether [value] may fill a placeholder of [kind]. A spelled value must contain the letters the
     * fingerspelling model read ([reading]), in order and starting with the same letter.
     */
    fun value(kind: PlaceholderKind, value: String, reading: String = ""): Boolean {
        val v = value.trim()
        if (v.isEmpty() || v.length > 40 || '{' in v || v.split(Regex("\\s+")).size > 4) return false
        return when (kind) {
            PlaceholderKind.NUMBER -> NUMBER.matches(v)
            PlaceholderKind.WORD -> WORD.matches(v)
            PlaceholderKind.SPELLED -> WORD.matches(v) && DemoSpelledChooser.matches(listOf(v), reading).isNotEmpty()
        }
    }
}

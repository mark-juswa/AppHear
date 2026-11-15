package com.example.apphear.interpret

import com.example.apphear.coordination.SpellingIntent

/**
 * Recognition orchestrator, step 1 (turnInterpreter flag): what a fingerspelled answer most likely says,
 * given the hearing person's question and known school values. Pure Kotlin, unit-tested.
 *
 * The letters read are the evidence. A known value is offered only when it is close to those letters;
 * the sentence frame comes from the question. Nothing here invents a value.
 */
enum class AnswerKind { NAME, PROGRAM, COLLEGE, SCHOOL, PLACE, DESTINATION, SECTION, SUBJECT, SPELLED }

/** One known value from `assets/interpret/school_cn_v1.json`. */
data class KnownValue(
    val kind: String,
    val name: String,
    val full: String? = null,
    val aliases: List<String> = emptyList(),
    val schools: List<String> = emptyList(),
) {
    /** Where it comes from, for the screen: "BS Criminology · Mabini Colleges". */
    val detail: String get() = listOfNotNull(full, schools.joinToString(", ").ifEmpty { null }).joinToString(" · ")
}

class SchoolContext(val values: List<KnownValue>) {
    /** The values a spelled answer of [kind] is compared with (none for names, sections and subjects). */
    fun forKind(kind: AnswerKind): List<KnownValue> {
        val kinds = when (kind) {
            AnswerKind.PROGRAM -> setOf("PROGRAM")
            AnswerKind.COLLEGE -> setOf("COLLEGE")
            AnswerKind.SCHOOL -> setOf("SCHOOL")
            AnswerKind.PLACE -> setOf("TOWN", "SCHOOL")
            AnswerKind.DESTINATION -> setOf("CAMPUS_PLACE", "TOWN", "SCHOOL")
            AnswerKind.SUBJECT -> setOf("SUBJECT")
            else -> emptySet()
        }
        return values.filter { it.kind in kinds }
    }

    companion object {
        const val ASSET = "interpret/school_cn_v1.json"
        const val SCHEMA_VERSION = 1
    }
}

object AnswerKinds {
    private fun has(question: String, vararg words: String): Boolean {
        val tokens = question.lowercase().split(Regex("[^a-z']+")).toSet()
        return words.any { it in tokens }
    }

    /** The answer kind for a question the coordination rules classified as [intent]; null when none applies. */
    fun of(intent: SpellingIntent?, question: String): AnswerKind? = when (intent) {
        null -> null
        SpellingIntent.NAME -> AnswerKind.NAME
        SpellingIntent.PROGRAM -> AnswerKind.PROGRAM
        SpellingIntent.COLLEGE -> AnswerKind.COLLEGE
        SpellingIntent.SECTION -> AnswerKind.SECTION
        SpellingIntent.SUBJECT -> AnswerKind.SUBJECT
        SpellingIntent.SPELL -> AnswerKind.SPELLED
        SpellingIntent.PLACE -> when {
            has(question, "located", "address", "hometown") -> AnswerKind.PLACE
            has(question, "school", "study", "college", "university", "attend") -> AnswerKind.SCHOOL
            has(question, "going", "headed", "heading", "go", "meet", "meeting", "hang", "wait", "group") -> AnswerKind.DESTINATION
            else -> AnswerKind.PLACE
        }
    }
}

/** A known value that fits the letters read, with its match cost (0 = exact, lower is closer). */
data class Candidate(val value: KnownValue, val matched: String, val cost: Double, val read: String = matched) {
    /** Cost per letter of [read] (the part of the reading this match uses) against [matched]. */
    val perLetter: Double get() = SpellingResolver.perLetter(cost, read, matched)
}

/**
 * Compares the letters read with known values. Costs follow the Live fingerspelling engine's held-letter
 * errors on held-out signers (eval_engine.json): mostly swapped letters (I/J most often), extra letters
 * (often a stray first letter from the hand moving into place) and some missed letters.
 */
object SpellingResolver {
    /** Letter pairs the engine confuses (measured I/J, E/M, E/P, O/Z, N/T, A/P, D/X, E/O; the rest look alike). */
    private val CONFUSED: Set<Set<Char>> = listOf("IJ", "EM", "EP", "OZ", "NT", "AP", "DX", "EO", "MN", "AS", "AE",
        "ES", "ST", "UV", "UR", "RV", "KV", "GH", "CO", "OS", "EI", "YI")
        .map { it.toSet() }.toSet()

    const val SWAP = 1.0
    const val SWAP_CONFUSED = 0.4
    const val EXTRA = 0.7
    const val EXTRA_FIRST = 0.3
    const val MISSED = 0.8

    /** A candidate is offered only when its cost per letter is at most this. */
    const val MAX_COST_PER_LETTER = 0.34
    /** Sure: the best match is this close and leads the next value by [SURE_LEAD]. */
    const val SURE_COST_PER_LETTER = 0.2
    const val SURE_LEAD = 0.12
    /** Codes this short (IT, HM, BSA) are never sure: one wrong letter makes another valid code. */
    const val SURE_MIN_LETTERS = 4

    fun letters(text: String): String = text.uppercase().filter { it in 'A'..'Z' }

    /** Weighted edit cost of reading [read] when [target] was signed. */
    fun cost(read: String, target: String): Double {
        val r = letters(read)
        val t = letters(target)
        val d = Array(t.length + 1) { DoubleArray(r.length + 1) }
        for (i in 1..t.length) d[i][0] = d[i - 1][0] + MISSED
        for (j in 1..r.length) d[0][j] = d[0][j - 1] + if (j == 1) EXTRA_FIRST else EXTRA
        for (i in 1..t.length) for (j in 1..r.length) {
            val swap = when {
                t[i - 1] == r[j - 1] -> 0.0
                setOf(t[i - 1], r[j - 1]) in CONFUSED -> SWAP_CONFUSED
                else -> SWAP
            }
            d[i][j] = minOf(d[i - 1][j - 1] + swap, d[i - 1][j] + MISSED,
                d[i][j - 1] + if (i == 0 && j == 1) EXTRA_FIRST else EXTRA)
        }
        return d[t.length][r.length]
    }

    fun perLetter(cost: Double, read: String, target: String): Double =
        cost / maxOf(letters(read).length, letters(target).length, 1)

    /**
     * The parts of a reading worth matching: the whole reading and, when the hand dropped between parts
     * (a space), each part of 3+ letters on its own. On the phone (2026-11-11) a re-spelled or stray part
     * after a pause ("DSES ER") made the whole reading match nothing.
     */
    fun parts(reading: String): List<String> {
        val words = reading.trim().split(Regex("\\s+")).filter { letters(it).isNotEmpty() }
        val single = if (words.size > 1) words.filter { letters(it).length >= 3 } else emptyList()
        return (listOf(reading.trim()) + single).distinctBy(::letters)
    }

    /** Known values that fit [reading] or one of its [parts], best first (one entry per value). */
    fun rank(reading: String, values: List<KnownValue>, limit: Int = 3): List<Candidate> {
        if (letters(reading).length < 2) return emptyList()
        val reads = parts(reading)
        return values.mapNotNull { value ->
            (listOf(value.name) + listOfNotNull(value.full) + value.aliases)
                .filter { letters(it).isNotEmpty() }
                .flatMap { name -> reads.map { read -> Candidate(value, name, cost(read, name), read) } }
                .minByOrNull { it.perLetter }
                ?.takeIf { it.perLetter <= MAX_COST_PER_LETTER }
        }.sortedBy { it.perLetter }.take(limit)
    }

    /** True when the best candidate is clear enough to show without asking the AI. */
    fun sure(reading: String, ranked: List<Candidate>): Boolean {
        val best = ranked.firstOrNull() ?: return false
        if (letters(best.matched).length < SURE_MIN_LETTERS) return false
        val next = ranked.getOrNull(1)?.perLetter ?: Double.MAX_VALUE
        return best.perLetter <= SURE_COST_PER_LETTER && next - best.perLetter >= SURE_LEAD
    }

    /**
     * A spelling the AI cleaned up may be used only if it stays close to the letters read: the same budget
     * as a known value, so CRIMNOLGY may become Criminology but not Chemistry.
     */
    fun acceptsCleaned(reading: String, cleaned: String): Boolean {
        val c = letters(cleaned)
        if (c.length < 2 || cleaned.length > 40 || cleaned.split(Regex("\\s+")).size > 5) return false
        if (!cleaned.all { it.isLetter() || it == ' ' || it == '-' || it == '\'' || it == '.' }) return false
        return perLetter(cost(reading, cleaned), reading, cleaned) <= MAX_COST_PER_LETTER
    }
}

/** How a spelled answer was read: as the letters, matched on the phone, or chosen / cleaned by the AI. */
enum class SpelledSource { LETTERS, MATCHED, AI_MATCHED, AI_CLEANED }

/** One way to say the answer, for the SAY IT confirm step. */
data class SpelledOption(val label: String, val sentence: String)

data class SpelledInterpretation(
    /** Letters as read, e.g. "CRIMNOLGY". */
    val reading: String,
    val kind: AnswerKind,
    /** The value used in the sentence, e.g. "Criminology". */
    val value: String,
    val sentence: String,
    val source: SpelledSource,
    /** Where the value comes from ("BS Criminology · Mabini Colleges"), when known. */
    val detail: String?,
    /** The signer should check it at SAY IT. */
    val unsure: Boolean,
    /** Choices for the confirm step: the suggestion first, other matches, then the letters as signed. */
    val options: List<SpelledOption>,
) {
    /** The signer must pick at SAY IT (other readings fit); otherwise it may be said automatically. */
    val needsChoice: Boolean get() = unsure && options.size > 1
}

object SpelledAnswers {
    /** "CRIMNOLGY" -> "Crimnolgy"; "SAN VICENTE" -> "San Vicente". */
    fun titleCase(reading: String): String = reading.trim().split(Regex("\\s+")).filter { it.isNotEmpty() }
        .joinToString(" ") { it.lowercase().replaceFirstChar(Char::titlecase) }

    /** "CRIMNOLGY" -> "C-R-I-M-N-O-L-G-Y". */
    fun spelledOut(reading: String): String = reading.trim().split(Regex("\\s+")).filter { it.isNotEmpty() }
        .joinToString("  ") { it.toCharArray().joinToString("-") }

    /** The answer as a sentence; the frame follows the question, the value is what was spelled. */
    fun sentence(kind: AnswerKind, question: String, value: String, valueKind: String? = null): String {
        val q = question.lowercase()
        fun asks(pattern: String) = Regex(pattern).containsMatchIn(q)
        return when (kind) {
            AnswerKind.NAME -> nameSentence(q, value)
            AnswerKind.PROGRAM -> "I'm taking $value."
            AnswerKind.COLLEGE -> if (value.startsWith("College", true) || value.startsWith("Graduate", true))
                "I'm in the $value." else "I'm in $value."
            AnswerKind.SCHOOL -> if (asks("\\bname\\b")) "$value." else "I study at $value."
            AnswerKind.SECTION -> "My section is ${value.uppercase()}."
            AnswerKind.DESTINATION -> {
                val place = if (valueKind == "CAMPUS_PLACE") "the $value" else value
                if (asks("\\b(going|go|headed|heading)\\b")) "I'm going to $place." else "At $place."
            }
            AnswerKind.PLACE -> when {
                asks("\\bborn\\b") -> "I was born in $value."
                asks("\\bfrom\\b") -> "I'm from $value."
                asks("\\b(live|living|stay|staying)\\b") -> "I live in $value."
                asks("\\bwork\\b") -> "I work in $value."
                asks("\\blocated\\b") -> "In $value."
                else -> "$value."
            }
            AnswerKind.SUBJECT -> when {
                asks("\\btaking\\b") -> "I'm taking $value."
                asks("\\bfavorite\\b") -> "My favorite subject is $value."
                asks("\\bnext class\\b") -> "My next class is $value."
                else -> "${value.replaceFirstChar(Char::titlecase)}."
            }
            AnswerKind.SPELLED -> "${value.replaceFirstChar(Char::titlecase)}."
        }
    }

    /**
     * A spelled name answers different questions: "What is your name?" -> "My name is Ana.", "Who is your
     * adviser?" -> "My adviser is Ana.", "Who is the registrar?" -> "The registrar is Ana.". The words around
     * the name come from the question; only the name comes from the signer.
     */
    private fun nameSentence(q: String, value: String): String {
        val text = q.replace(Regex("[?!.]"), "").trim()
        if (Regex("\\bnickname\\b").containsMatchIn(text)) return "Call me $value."
        if (Regex("\\b(name|call you|who are you)\\b").containsMatchIn(text)) return "My name is $value."
        Regex("\\bwho is (your|our|the) (?:current )?(.+)$").find(text)?.let { m ->
            val owner = when (m.groupValues[1]) { "your" -> "My"; "our" -> "Our"; else -> "The" }
            return "$owner ${m.groupValues[2]} is $value."
        }
        return "$value."
    }

    /**
     * The letters exactly as read, in the question's sentence ("I'm taking Crimnolgy."): no known value, no AI.
     * Default since 2026-11-15 (the user wants the signer's literal answer); nothing is left to choose.
     */
    fun literal(reading: String, kind: AnswerKind, question: String): SpelledInterpretation =
        build(reading, kind, question, emptyList(), null, SpelledSource.LETTERS, unsure = false)

    /**
     * The phone-only reading (no AI): the closest known value (marked unsure unless it is clear), else the
     * letters as signed.
     */
    fun local(reading: String, kind: AnswerKind, question: String, context: SchoolContext): SpelledInterpretation {
        val ranked = SpellingResolver.rank(reading, context.forKind(kind))
        return if (ranked.isEmpty()) build(reading, kind, question, ranked, null, SpelledSource.LETTERS, true)
        else build(reading, kind, question, ranked, 0, SpelledSource.MATCHED, !SpellingResolver.sure(reading, ranked))
    }

    /**
     * The interpretation with [chosen] (an index into [ranked]) or [cleaned] as the value, else the letters.
     * Options always end with the letters as signed, so the signer can say exactly what they spelled.
     */
    fun build(
        reading: String, kind: AnswerKind, question: String, ranked: List<Candidate>, chosen: Int?,
        source: SpelledSource, unsure: Boolean, cleaned: String? = null,
    ): SpelledInterpretation {
        val letters = when (kind) {
            AnswerKind.SECTION -> reading.trim().uppercase()
            AnswerKind.NAME, AnswerKind.PLACE, AnswerKind.DESTINATION, AnswerKind.SCHOOL -> titleCase(reading)
            // Short words are codes (IT, BSA, BSIT): keep them in capitals.
            else -> titleCase(reading).split(" ").joinToString(" ") { if (it.length <= 4) it.uppercase() else it }
        }
        val pick = chosen?.let(ranked::getOrNull)
        val value = pick?.value?.name ?: cleaned ?: letters
        val valueKind = pick?.value?.kind
        val sentence = sentence(kind, question, value, valueKind)
        val others = ranked.filter { it !== pick }.map {
            SpelledOption("${it.value.name} (${it.value.detail.ifEmpty { "known value" }})", sentence(kind, question, it.value.name, it.value.kind))
        }
        val asSigned = SpelledOption("${spelledOut(reading)} (as signed)", sentence(kind, question, letters))
        val first = SpelledOption(when (source) {
            SpelledSource.LETTERS -> "${spelledOut(reading)} (as signed)"
            SpelledSource.AI_CLEANED -> "$value (AI spelling)"
            else -> "$value (${pick?.value?.detail?.ifEmpty { null } ?: "known value"})"
        }, sentence)
        val options = (listOf(first) + others + asSigned).distinctBy { it.sentence }
        return SpelledInterpretation(reading.trim().uppercase(), kind, value, sentence, source,
            pick?.value?.detail?.ifEmpty { null }, unsure, options)
    }

    /** The line under the sentence: what was detected and what was inferred. */
    fun note(i: SpelledInterpretation): String = when (i.source) {
        SpelledSource.LETTERS -> "Signed: ${spelledOut(i.reading)}"
        SpelledSource.MATCHED -> "Signed: ${spelledOut(i.reading)} · " +
            if (i.unsure) "closest match: ${i.value} (check at SAY IT)" else "matched: ${i.value}"
        SpelledSource.AI_MATCHED -> "Signed: ${spelledOut(i.reading)} · AI read it as ${i.value}" +
            if (i.unsure) " (check at SAY IT)" else ""
        SpelledSource.AI_CLEANED -> "Signed: ${spelledOut(i.reading)} · AI spelling ${i.value} (check at SAY IT)"
    } + (i.detail?.let { " · $it" } ?: "")
}

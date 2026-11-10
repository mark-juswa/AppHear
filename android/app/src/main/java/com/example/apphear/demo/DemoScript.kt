package com.example.apphear.demo

/**
 * Guided conversation demo (guidedDemo flag): a prepared conversation the Recognition screen plays
 * through. The script, never the recognizer, decides every message. Pure Kotlin, unit-tested.
 * Scenarios live in `assets/guided_demo/scenarios_v1.json`.
 */
enum class DemoSpeaker { HEARING, SIGNER }

data class DemoStep(
    val speaker: DemoSpeaker,
    /** English sentence: shown and spoken for the signer, shown as the reply for the hearing person. */
    val text: String,
    /** Signer steps: what the signer is cued to sign (draft gloss; `FS:` marks fingerspelling). */
    val gloss: String? = null,
    /** Hearing steps: a simpler wording for the avatar when [text] has words it cannot sign. */
    val avatar: String? = null,
    /** Question-based demo, hearing step: any question may be asked (no scripted line). */
    val open: Boolean = false,
    /** Signer step whose `{spelled}` part is the fingerspelling model's reading (a name or place). */
    val spell: Boolean = false,
    /** Signer step of a question-based demo: every possible answer ([text]/[gloss] is the first). */
    val answers: List<DemoAnswer> = emptyList(),
    /** Hearing step: the question as it was asked (for the AI helper). Signer step: the question answered. */
    val question: String = "",
    /** Spelled answer: the expected names or places (the letters read pick one). */
    val known: List<String> = emptyList(),
    /** Hearing step (v2): show what was actually said, not [text] (the line has values only the speaker knows). */
    val heard: Boolean = false,
    /** Spelled answer (v2): the placeholder the reading fills ("name", "program"), for the AI helper. */
    val slot: String? = null,
)

/** One possible answer: the English sentence and the signs that cue it. */
data class DemoAnswer(val text: String, val gloss: String)

data class DemoScenario(
    val id: String, val title: String, val category: String, val steps: List<DemoStep>,
    /** v2: the topic whose signer description and default values fill this scenario's placeholders. */
    val topic: String? = null,
)

/** Draft glosses as the signer's individual signs; `FS:WORD` is shown letter by letter. */
object DemoGloss {
    const val SPELLED = "{spelled}"

    fun signs(gloss: String): List<String> = gloss.trim().split(Regex("\\s+")).filter { it.isNotBlank() }.map { token ->
        if (!token.startsWith("FS:")) token
        else token.removePrefix("FS:").filter { it.isLetterOrDigit() }.uppercase().toCharArray().joinToString("-")
    }
}

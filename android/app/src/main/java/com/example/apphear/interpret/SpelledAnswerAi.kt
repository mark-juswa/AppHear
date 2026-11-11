package com.example.apphear.interpret

import android.util.Log
import com.example.apphear.BuildConfig
import com.example.apphear.llm.GeminiInteractions
import com.example.apphear.llm.HedgedCall
import com.example.apphear.llm.LlmFallback
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject

/** What the AI said about a spelled answer, before the phone checks it. */
data class AiChoice(val choice: String, val cleaned: String, val confirm: Boolean)

/** Phone-side checks for [AiChoice]; anything that fails falls back to the phone-only reading. Pure. */
object SpelledAnswerCheck {
    const val LETTERS = "letters"
    const val CLEANED = "cleaned"

    fun ids(ranked: List<Candidate>): List<String> = ranked.indices.map { "c$it" } + LETTERS + CLEANED

    /** The interpretation the AI's [reply] supports, or null when the reply breaks a rule. */
    fun apply(reply: AiChoice, reading: String, kind: AnswerKind, question: String, ranked: List<Candidate>): SpelledInterpretation? {
        if (reply.choice !in ids(ranked)) return null
        return when (reply.choice) {
            LETTERS -> SpelledAnswers.build(reading, kind, question, ranked, null, SpelledSource.LETTERS, true)
            CLEANED -> reply.cleaned.trim().takeIf { SpellingResolver.acceptsCleaned(reading, it) }?.let { cleaned ->
                SpelledAnswers.build(reading, kind, question, ranked, null, SpelledSource.AI_CLEANED, true,
                    cleaned = SpelledAnswers.titleCase(cleaned))
            }
            else -> SpelledAnswers.build(reading, kind, question, ranked, reply.choice.removePrefix("c").toInt(),
                SpelledSource.AI_MATCHED, reply.confirm)
        }
    }

    /** Names and section letters are never sent to the AI; very short readings are not worth a call. */
    fun asksAi(kind: AnswerKind, reading: String): Boolean =
        kind != AnswerKind.NAME && kind != AnswerKind.SECTION && SpellingResolver.letters(reading).length >= 3
}

/**
 * The one AI call per spelled answer: Gemini (the `llmFallback` model joins after the hedge delay) picks which
 * known value the letters most likely spell, using the question and the conversation. Its reply is limited
 * to the listed ids by the schema and checked by [SpelledAnswerCheck].
 */
object SpelledAnswerAi {
    private const val TAG = "AppHearInterpret"
    private const val TIMEOUT_MS = 4_000
    /**
     * The signer is waiting for this answer: the backup model joins after 1 s, not the shared 2.5 s. On the
     * phone (2026-11-11) Gemini was overloaded (503 / 10-15 s) and every answer came from the backup.
     */
    private const val HEDGE_AFTER_MS = 1_000L
    private val hedge by lazy { HedgedCall(HEDGE_AFTER_MS, android.os.SystemClock::elapsedRealtime) }

    val available: Boolean get() = BuildConfig.CONTEXT_PHRASE_ASSIST_GEMINI_API_KEY.isNotBlank() || LlmFallback.enabled

    private const val INSTRUCTION = "A Deaf student answered a hearing person's question by fingerspelling, in a " +
        "Philippine school setting (Camarines Norte). A fingerspelling reader caught the letters below. It often " +
        "swaps similar handshapes (I/J, M/N, E/S/A/T, U/V/R), adds a stray letter at the start, or misses a letter. " +
        "Decide what the student spelled. Choose a listed value (c0, c1, ...) only if the letters support it; the " +
        "conversation helps choose between values the letters fit, never on its own. If no listed value fits, choose " +
        "\"cleaned\" with the word or name the letters spell after fixing a few reading errors, keeping close to the " +
        "letters, or \"letters\" to keep what was read. Set confirm to true unless the letters clearly point to your " +
        "choice. Never add information."

    private fun schema(ids: List<String>): JSONObject = JSONObject().put("type", "object")
        .put("properties", JSONObject()
            .put("choice", JSONObject().put("type", "string").put("enum", JSONArray(ids)))
            .put("cleaned", JSONObject().put("type", "string").put("description", "Only for choice \"cleaned\"; else empty."))
            .put("confirm", JSONObject().put("type", "boolean")))
        .put("required", JSONArray(listOf("choice", "cleaned", "confirm")))
        .put("additionalProperties", false)

    private fun input(reading: String, kind: AnswerKind, question: String, conversation: List<String>, ranked: List<Candidate>): String =
        "Question asked (${kind.name.lowercase()}): \"${question.take(200)}\"\n" +
            "Conversation so far:\n" + conversation.takeLast(6).joinToString("\n") { it.take(160) }.ifEmpty { "(none)" } +
            "\nLetters read: ${SpelledAnswers.spelledOut(reading)}\nListed values that fit the letters:\n" +
            ranked.withIndex().joinToString("\n") { (i, c) ->
                "c$i: ${c.value.name}" + (c.value.detail.ifEmpty { null }?.let { " ($it)" } ?: "") + ", closest form \"${c.matched}\""
            }.ifEmpty { "(none)" }

    private fun parse(json: JSONObject?): AiChoice? = json?.let {
        AiChoice(it.optString("choice"), it.optString("cleaned"), it.optBoolean("confirm", true))
    }

    /** The checked AI interpretation, or null when the AI is unavailable, slow or its reply fails a check. */
    suspend fun interpret(
        reading: String, kind: AnswerKind, question: String, conversation: List<String>, ranked: List<Candidate>,
    ): SpelledInterpretation? {
        if (!available || !SpelledAnswerCheck.asksAi(kind, reading)) return null
        val ids = SpelledAnswerCheck.ids(ranked)
        val schema = schema(ids)
        val text = input(reading, kind, question, conversation, ranked)
        return try {
            withContext(Dispatchers.IO) {
                val gemini = HedgedCall.Attempt(LlmFallback.PRIMARY_SOURCE) {
                    parse(GeminiInteractions.postJson(BuildConfig.CONTEXT_PHRASE_ASSIST_GEMINI_API_KEY, INSTRUCTION, text, schema, TIMEOUT_MS))
                }
                val backup = LlmFallback.client()?.let { client ->
                    HedgedCall.Attempt(LlmFallback.SECONDARY_SOURCE) {
                        client.completeJson(INSTRUCTION, text, "apphear_spelled_answer", schema, TIMEOUT_MS.toLong())
                            ?.let { parse(JSONObject(it)) }
                    }
                }
                val answer = hedge.run(gemini, backup) ?: return@withContext null
                val checked = SpelledAnswerCheck.apply(answer.value, reading, kind, question, ranked)
                Log.i(TAG, "spelled kind=$kind candidates=${ranked.size} choice=${answer.value.choice} " +
                    "confirm=${answer.value.confirm} accepted=${checked != null} source=${answer.source} ms=${answer.latencyMs}")
                checked
            }
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            Log.w(TAG, "spelled answer AI unavailable: ${error.javaClass.simpleName}")
            null
        }
    }
}

package com.example.apphear.demo

import android.util.Log
import com.example.apphear.BuildConfig
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

/**
 * Question-based demo: when the on-device matcher is unsure, asks Gemini (same endpoint and key as
 * Context Assist) which listed question was asked. It may only pick one of the listed ids or "none",
 * so it can never invent an answer; any failure returns null and the on-device result is used.
 */
object GeminiQuestionPicker {
    private const val TAG = "AppHearDemo"
    private const val ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/interactions"
    private const val MODEL = "gemini-3.5-flash-lite"
    private const val TIMEOUT_MS = 4_000
    /** Lines of the conversation so far sent with each written answer or value (keeps them consistent). */
    private const val HISTORY = 12

    val available: Boolean get() = BuildConfig.CONTEXT_PHRASE_ASSIST_GEMINI_API_KEY.isNotBlank()

    /** The id of the question [spoken] asks, "none", or null when the helper could not answer. */
    suspend fun pick(spoken: String, topic: DemoTopic): String? {
        if (!available) return null
        return try {
            withContext(Dispatchers.IO) { request(spoken, topic) }
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            Log.w(TAG, "[demo/gemini] question match unavailable: ${error.javaClass.simpleName}")
            null
        }
    }

    private fun request(spoken: String, topic: DemoTopic): String? {
        val ids = topic.questions.map { it.id } + "none"
        val list = topic.questions.joinToString("\n") { q -> "${q.id}: ${q.phrasings.joinToString(" / ")}" }
        val instruction = "You match a question someone said aloud (speech recognition, may be imperfect, " +
            "English or Filipino) to one question from a fixed list about ${topic.title}. Answer with the id of " +
            "the listed question that asks the same thing, or \"none\" if none does. Never answer the question."
        val input = "Listed questions:\n$list\n\nSaid aloud: \"${spoken.take(300)}\""
        return ask(instruction, input, ids)
    }

    /**
     * Which listed answer the signer gave, from the question and the signs the recognizer caught (fast
     * signing at the phone's frame rate catches only some). Returns its index, or null when the helper is
     * unavailable or none fits. It can only pick a listed answer.
     */
    suspend fun pickAnswer(question: String, recognized: List<String>, answers: List<DemoAnswer>): Int? {
        if (!available || answers.size < 2) return null
        return try {
            withContext(Dispatchers.IO) {
                val ids = answers.indices.map { "a$it" } + "none"
                val list = answers.withIndex().joinToString("\n") { (i, a) -> "a$i: ${a.text} (signs: ${a.gloss})" }
                val instruction = "A Deaf student answered a school question in sign language. A recognizer caught only " +
                    "some of their signs, in order. Choose the listed answer those signs belong to, or \"none\" if the " +
                    "caught signs do not point to one. Never write a new answer."
                val input = "Question: \"${question.take(200)}\"\nSigns caught: ${recognized.joinToString(" ").take(200)}" +
                    "\n\nListed answers:\n$list"
                ask(instruction, input, ids)?.takeIf { it != "none" }?.removePrefix("a")?.toIntOrNull()
                    ?.takeIf { it in answers.indices }
            }
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            Log.w(TAG, "[demo/gemini] answer choice unavailable: ${error.javaClass.simpleName}")
            null
        }
    }

    /** One structured request; the reply must be one of [ids]. */
    private fun ask(instruction: String, input: String, ids: List<String>): String? {
        val schema = JSONObject().put("type", "object")
            .put("properties", JSONObject().put("id", JSONObject().put("type", "string").put("enum", JSONArray(ids))))
            .put("required", JSONArray().put("id"))
        return post(instruction, input, schema)?.optString("id")?.takeIf { it in ids }
    }

    // ---- guided demo v2 (guidedDemoLlm): Gemini writes answers and placeholder values ----

    /** The AI helper may write answers and values (v2 files and a key). */
    val writes: Boolean get() = available && BuildConfig.GUIDED_DEMO_LLM_ENABLED

    private const val RULES = "You play the Deaf signer in a live classroom demo of AppHear, a sign-language " +
        "conversation app made by Filipino university students. Speak in first person as the signer described below. " +
        "Use short, simple, everyday English (at most 12 words) that a signer can sign word by word. Never contradict " +
        "the signer description, the known details or anything said earlier in the conversation; when something is " +
        "not given, choose a plausible, ordinary detail. Never give real people's names, phone numbers, addresses, " +
        "passwords or other private data."

    private fun background(topic: DemoTopic, history: List<Pair<String, String>>): String =
        "Topic: ${topic.title}\nSigner description: ${topic.persona.take(800)}\n" +
            "Known details: ${topic.details.entries.joinToString("; ") { "${it.key} = ${it.value}" }.take(800)}\n" +
            "Conversation so far (H = hearing person, D = signer):\n" +
            history.takeLast(HISTORY).joinToString("\n") { (who, text) -> "$who: ${text.take(200)}" }.ifEmpty { "(none)" }

    /**
     * The signer's answer to [question], written by Gemini in sign units and checked on the phone
     * ([DemoAnswerValidator]); [WrittenAnswer.Decline] for an inappropriate question; null when the
     * helper is unavailable or its answer fails the checks (the caller falls back to prepared answers).
     */
    suspend fun writeAnswer(question: String, topic: DemoTopic, history: List<Pair<String, String>>): WrittenAnswer? {
        if (!writes || question.isBlank()) return null
        return try {
            withContext(Dispatchers.IO) {
                val unit = JSONObject().put("type", "object")
                    .put("properties", JSONObject().put("words", JSONObject().put("type", "string"))
                        .put("sign", JSONObject().put("type", "string")))
                    .put("required", JSONArray().put("words").put("sign"))
                val schema = JSONObject().put("type", "object")
                    .put("properties", JSONObject()
                        .put("status", JSONObject().put("type", "string").put("enum", JSONArray().put("answer").put("decline")))
                        .put("sentence", JSONObject().put("type", "string"))
                        .put("units", JSONObject().put("type", "array").put("items", unit)))
                    .put("required", JSONArray().put("status").put("sentence").put("units"))
                val instruction = RULES + " Answer the hearing person's question. Everyday questions outside the topic " +
                    "get a natural, friendly answer. If the question is inappropriate (sexual, hateful, harassing, " +
                    "violent, about illegal acts or asking for private data), set status to \"decline\" and leave " +
                    "sentence empty. Otherwise give the sentence and split it, in order, into units: each unit is the " +
                    "exact English words of ONE sign (usually one word) and that sign as an uppercase ASL gloss " +
                    "(FS:WORD for a fingerspelled word). The units' words joined must be exactly the sentence's words."
                val input = background(topic, history) + "\n\nThe hearing person asks: \"${question.take(300)}\""
                val reply = post(instruction, input, schema) ?: return@withContext null
                if (reply.optString("status") == "decline") return@withContext WrittenAnswer.Decline
                val list = reply.optJSONArray("units") ?: return@withContext null
                val units = (0 until list.length()).mapNotNull { i ->
                    list.optJSONObject(i)?.let { WrittenUnit(it.optString("words"), it.optString("sign")) }
                }
                DemoAnswerValidator.answer(reply.optString("sentence"), units)?.let { WrittenAnswer.Answer(it) }
            }
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            Log.w(TAG, "[demo/gemini] answer writing unavailable: ${error.javaClass.simpleName}")
            null
        }
    }

    /**
     * Values for the placeholders [names] of the signer's next [line] (e.g. "room", "time"), chosen to fit
     * the conversation. A spelled placeholder ([reading] = the letters the fingerspelling model read) gets
     * the word those letters spell. Only values that pass [DemoAnswerValidator.value] are returned; null
     * when the helper is unavailable.
     */
    suspend fun fillValues(
        line: String, names: List<String>, topic: DemoTopic, history: List<Pair<String, String>>, reading: String = "",
    ): Map<String, String>? {
        if (!writes || names.isEmpty()) return null
        return try {
            withContext(Dispatchers.IO) {
                val properties = JSONObject()
                names.forEach { properties.put(it, JSONObject().put("type", "string")) }
                val schema = JSONObject().put("type", "object").put("properties", properties)
                    .put("required", JSONArray(names))
                val spelled = if (reading.isBlank()) "" else " The signer fingerspelled the {${names.first()}} part and " +
                    "the fingerspelling reader caught the letters \"$reading\" (some letters may be missing): give the " +
                    "word or name those letters most likely spell, keeping every caught letter in order."
                val instruction = RULES + " Fill in the placeholders of the signer's next line so it fits the " +
                    "conversation (for example a time or room the hearing person already mentioned). Numbers are " +
                    "written as digits (\"204\", \"8:00 AM\", \"3rd year\"). Each value is at most four words." + spelled
                val input = background(topic, history) + "\n\nThe signer's next line: \"${line.take(200)}\""
                val reply = post(instruction, input, schema) ?: return@withContext null
                names.mapNotNull { name ->
                    val kind = DemoPlaceholders.KINDS[name] ?: return@mapNotNull null
                    reply.optString(name).trim().takeIf { DemoAnswerValidator.value(kind, it, reading) }?.let { name to it }
                }.toMap()
            }
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            Log.w(TAG, "[demo/gemini] values unavailable: ${error.javaClass.simpleName}")
            null
        }
    }

    /** One structured request: the model's JSON object, or null on any HTTP or format problem. */
    private fun post(instruction: String, input: String, schema: JSONObject): JSONObject? {
        val connection = (URL(ENDPOINT).openConnection() as HttpURLConnection).apply {
            requestMethod = "POST"
            connectTimeout = TIMEOUT_MS
            readTimeout = TIMEOUT_MS
            doOutput = true
            setRequestProperty("x-goog-api-key", BuildConfig.CONTEXT_PHRASE_ASSIST_GEMINI_API_KEY)
            setRequestProperty("Content-Type", "application/json")
        }
        try {
            val body = JSONObject().put("model", MODEL).put("store", false)
                .put("system_instruction", instruction).put("input", input)
                .put("response_format", JSONObject().put("type", "text").put("mime_type", "application/json").put("schema", schema))
            connection.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            if (connection.responseCode !in 200..299) return null
            val response = JSONObject(connection.inputStream.bufferedReader().use { it.readText() })
            val steps = response.optJSONArray("steps") ?: return null
            for (i in 0 until steps.length()) {
                val step = steps.optJSONObject(i)?.takeIf { it.optString("type") == "model_output" } ?: continue
                val content = step.optJSONArray("content") ?: continue
                for (j in 0 until content.length()) {
                    val item = content.optJSONObject(j)?.takeIf { it.optString("type") == "text" } ?: continue
                    return JSONObject(item.getString("text"))
                }
            }
            return null
        } finally {
            connection.disconnect()
        }
    }
}

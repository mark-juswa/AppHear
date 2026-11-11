package com.example.apphear.llm

import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

/** One structured-output request to Gemini's Interactions endpoint (the guided demo and the turn interpreter). */
object GeminiInteractions {
    const val ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/interactions"
    const val MODEL = "gemini-3.5-flash-lite"

    /** The model's JSON object, or null on any HTTP or format problem. Blocking: call off the main thread. */
    fun postJson(apiKey: String, instruction: String, input: String, schema: JSONObject, timeoutMs: Int): JSONObject? {
        if (apiKey.isBlank()) return null
        val connection = (URL(ENDPOINT).openConnection() as HttpURLConnection).apply {
            requestMethod = "POST"
            connectTimeout = timeoutMs
            readTimeout = timeoutMs
            doOutput = true
            setRequestProperty("x-goog-api-key", apiKey)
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

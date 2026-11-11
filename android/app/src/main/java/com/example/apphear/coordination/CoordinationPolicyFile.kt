package com.example.apphear.coordination

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject

/** Reads and checks `recognition_coordination_policy.json` (the bridge and the turn interpreter use it). */
internal object CoordinationPolicyFile {
    const val ASSET = "recognition_coordination_policy.json"

    fun read(context: Context): Pair<List<ContextModeRule>, QuestionFillers> {
        val config = context.assets.open(ASSET).bufferedReader().use { JSONObject(it.readText()) }
        require(config.getString("schema_version")=="apphear.recognition.coordination.v2")
        require(config.getString("matching")=="WHOLE_QUESTION_WITH_FILLERS")
        require(config.getString("automatic_entry")=="IDLE_BEFORE_RESPONSE_WITHOUT_USABLE_HAND")
        require(config.getString("completion")=="EXPLICIT_CONFIRMATION")
        val rules = config.getJSONArray("rules")
        return (0 until rules.length()).map {
            val r = rules.getJSONObject(it)
            ContextModeRule(SpellingIntent.valueOf(r.getString("kind")), Regex(r.getString("pattern")))
        } to QuestionFillers(strings(config.getJSONArray("leading_fillers")), strings(config.getJSONArray("trailing_fillers")))
    }

    private fun strings(array: JSONArray) = (0 until array.length()).map { array.getString(it) }
}

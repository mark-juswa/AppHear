package com.example.apphear.interpret

import android.content.Context
import org.json.JSONObject

/**
 * schoolWordLists: which word signs may be committed while the signer answers the hearing person's question.
 *
 * The question is matched to the team's Q&A bank (`assets/guided_demo/question_bank_v1.json`, 23 sections);
 * the section's list (`assets/interpret/school_word_lists_v1.json`) is the courtesy/yes-no core plus the word
 * signs of that section's answers and questions. A question that matches no section, or no question yet,
 * gets no list (every word): on DEV the global school list (all sections) gained only 1 point and turned 29 %
 * of off-list signs into school words (eval/school_eval_dev.json). The lists come from the bank's text only.
 * Offline measurement and the list builder: I:/AppHearLive/school_vocab (tools/school_lists.py, school_eval.py).
 */
class SchoolWordLists(private val sections: List<Section>) {

    data class Section(val id: String, val title: String, val glosses: List<String>, val questions: List<String>)

    /** [name] is shown in logs; [glosses] go to the word engine. */
    data class Pick(val name: String, val glosses: List<String>, val sectionId: String, val score: Double)

    private val indexed = sections.map { s -> s to s.questions.map(::tokens).filter { it.isNotEmpty() } }

    fun forQuestion(question: String?): Pick? {
        if (question.isNullOrBlank()) return null
        val q = tokens(question)
        var best: Section? = null
        var bestScore = 0.0
        for ((section, questions) in indexed) {
            for (t in questions) {
                val score = jaccard(q, t)
                if (score > bestScore) {
                    bestScore = score
                    best = section
                }
            }
        }
        val section = best ?: return null
        if (bestScore < MIN_SCORE) return null
        return Pick("${section.id} ${section.title}", section.glosses, section.id, bestScore)
    }

    companion object {
        const val ASSET = "interpret/school_word_lists_v1.json"
        const val BANK_ASSET = "guided_demo/question_bank_v1.json"
        const val SCHEMA_VERSION = 1

        /** A bank question this close (shared content words / all content words) decides the section. */
        const val MIN_SCORE = 0.5

        private val STOP = setOf(
            "a", "an", "the", "is", "are", "am", "was", "were", "be", "to", "of", "it", "in", "on", "at", "for",
            "and", "or", "do", "does", "did", "i", "you", "your", "my", "me", "we", "our", "this", "that", "there",
            "can", "will", "please", "what", "where", "when", "who", "which", "how", "why",
        )

        fun tokens(text: String): Set<String> =
            Regex("[a-z0-9']+").findAll(text.lowercase()).map { it.value.trim('\'') }
                .filter { it.isNotEmpty() && it !in STOP }.toSet()

        private fun jaccard(a: Set<String>, b: Set<String>): Double {
            if (a.isEmpty() || b.isEmpty()) return 0.0
            val shared = a.count { it in b }
            return shared.toDouble() / (a.size + b.size - shared)
        }

        /** Builds the lists from the two JSON texts (pure; the asset loader and the JVM tests share it). */
        fun parse(listsJson: Map<String, Any?>, bankJson: Map<String, Any?>): SchoolWordLists {
            require((listsJson["schemaVersion"] as Number).toInt() == SCHEMA_VERSION) { "school word lists schema" }
            @Suppress("UNCHECKED_CAST")
            val questions = (bankJson["sections"] as List<Map<String, Any?>>).associate { s ->
                s["id"] as String to (s["questions"] as List<Map<String, Any?>>).map { it["text"] as String }
            }
            @Suppress("UNCHECKED_CAST")
            val sections = (listsJson["sections"] as List<Map<String, Any?>>).map { s ->
                val id = s["id"] as String
                Section(id, s["title"] as String, s["glosses"] as List<String>, questions[id].orEmpty())
            }
            return SchoolWordLists(sections)
        }

        fun load(context: Context): SchoolWordLists {
            fun read(asset: String) = context.assets.open(asset).bufferedReader().use { JSONObject(it.readText()) }
            return parse(toMap(read(ASSET)), toMap(read(BANK_ASSET)))
        }

        private fun toMap(o: JSONObject): Map<String, Any?> = o.keys().asSequence().associateWith { toValue(o.get(it)) }

        private fun toValue(v: Any?): Any? = when (v) {
            is JSONObject -> toMap(v)
            is org.json.JSONArray -> (0 until v.length()).map { toValue(v.get(it)) }
            JSONObject.NULL -> null
            else -> v
        }
    }
}

package com.example.apphear.domain.texttoasl

import java.util.Locale

/**
 * Avatar vocabulary v4 text rules (flag `avatarVocabV4`): English words ASL does not sign are not fingerspelled.
 * - contractions: I'm -> I, you're -> YOU, that's -> THAT, I'll -> I, let's -> (nothing); "can't", "don't" stay whole;
 * - dropped: articles (a, an, the), forms of "be", "to", "of", "at", "and", "on" (Lifeprint on.htm: "most of the time
 *   you do NOT need" the ON sign; phase 6); do / does / did right before a subject
 *   pronoun ("Do you want ..." -> YOU WANT);
 * - word forms: books -> BOOK, learning -> LEARN, went -> GO, only when the base word has a sign.
 * Never dropped: negation, question words, anything a multi-word sign matches ("play a game"), names after
 * "my name is" (the planner stops the rules there). The order of the remaining signs is the English order, except:
 * - phrase table (phase 5c, [PHRASES]): a few whole questions in the ASL order a written source gives (WH sign at the
 *   end: "where do you live" -> YOU LIVE WHERE); used only when every sign of the phrase is in the catalog;
 * - yes/no questions (phase 5b): the last sign is swapped for its copy with raised brows (`<id>_q`), when it has one.
 */
class AslGlossRules {
    /** A whole English phrase signed as [signIds] in this order. [reference]: the written source of the order. */
    data class Phrase(val id: String, val english: List<String>, val signIds: List<String>, val reference: String)

    val phrases: List<Phrase> get() = PHRASES

    /** Contractions, on the raw text (apostrophes are still there, so "we're" is not "were", "I'll" is not "ill"). */
    fun prepare(input: String): String {
        var text = input.replace('’', '\'')
        text = Regex("\\blet's\\b", RegexOption.IGNORE_CASE).replace(text, " ")
        text = Regex("\\b([A-Za-z]+)'(m|re|s|ll|ve|d)\\b", RegexOption.IGNORE_CASE).replace(text) { it.groupValues[1] }
        return text.split(Regex("(?<=\\s)|(?=\\s)")).joinToString("") { part ->
            val bare = part.lowercase(Locale.US).trim('.', ',', '!', '?', ';', ':', '"')
            val expansion = PLAIN_CONTRACTIONS[bare] ?: return@joinToString part
            part.lowercase(Locale.US).replace(bare, expansion)
        }
    }

    fun isDropped(word: String): Boolean = word in DROPPED

    fun isQuestionAuxiliary(word: String, next: String?): Boolean = word in AUXILIARIES && next in SUBJECTS

    /** The base form of [word] when it has a sign ([hasSign]); null when there is none. */
    fun baseForm(word: String, hasSign: (String) -> Boolean): String? {
        fun ok(base: String) = base.length >= 2 && base != word && !isDropped(base) && hasSign(base)
        IRREGULAR[word]?.let { return it.takeIf(::ok) }
        if (word in NO_BASE_FORM || word.length < 4) return null
        val candidates = buildList {
            fun strip(suffix: String, vararg ends: String) {
                if (word.endsWith(suffix) && word.length >= suffix.length + 2) {
                    val stem = word.dropLast(suffix.length)
                    for (end in ends) add(stem + end)
                    if (stem.length >= 3 && stem.last() == stem[stem.length - 2] && stem.last() !in "aeiouls") add(stem.dropLast(1))
                }
            }
            if (!word.endsWith("ss") && !word.endsWith("us") && !word.endsWith("is")) {
                strip("ies", "y"); strip("es", ""); strip("s", "")
            }
            strip("ing", "e", ""); strip("ied", "y"); strip("ed", "e", "")
        }
        return candidates.firstOrNull(::ok)
    }

    companion object {
        private const val L1 = "https://www.lifeprint.com/asl101/lessons/lesson01.htm"
        private const val L2 = "https://www.lifeprint.com/asl101/lessons/lesson02.htm"
        private const val L4 = "https://www.lifeprint.com/asl101/lessons/lesson04.htm"
        private const val L5 = "https://www.lifeprint.com/asl101/lessons/lesson05.htm"
        /** Lifeprint lessons 1-5 practice sentences (longer WH questions put the WH sign at the end) and HandSpeak
         *  topic 73 ("you name what?"). WH-first English order is also correct ASL, so only sourced phrases change. */
        val PHRASES = listOf(
            Phrase("p_your_name", listOf("what is your name", "what's your name", "whats your name"),
                listOf("you", "name", "what"), "https://www.handspeak.com/topic/73/"),
            Phrase("p_where_live", listOf("where do you live"), listOf("you", "live", "where"), L2),
            Phrase("p_where_work", listOf("where do you work"), listOf("you", "work", "where"), L2),
            Phrase("p_where_learn_sign", listOf("where did you learn sign language", "where did you learn to sign",
                "where did you learn sign"), listOf("you", "learn", "sign", "where"), L1),
            Phrase("p_why_learn_sign", listOf("why are you learning sign language", "why are you learning sign",
                "why do you learn sign language", "why are you learning asl"), listOf("you", "learn", "sign", "why"), L1),
            Phrase("p_why_sad", listOf("why are you sad"), listOf("you", "sad", "why"), L4),
            Phrase("p_where_hurt", listOf("where does it hurt", "where do you hurt", "where are you hurt"),
                listOf("you", "hurt", "where"), L4),
            Phrase("p_where_want_go", listOf("where do you want to go"), listOf("you", "want", "go", "where"), L5),
            Phrase("p_how_come_school", listOf("how do you get to school", "how do you come to school"),
                listOf("you", "come", "school", "how"), L5),
            Phrase("p_who_love", listOf("who do you love"), listOf("you", "love", "who"), L4),
        )
        private val DROPPED = setOf("a", "an", "the", "am", "is", "are", "was", "were", "be", "been", "being",
            "to", "of", "at", "and", "on")
        private val AUXILIARIES = setOf("do", "does", "did")
        private val SUBJECTS = setOf("i", "you", "we", "they", "he", "she", "it")
        // Typed without an apostrophe; only forms that are not also ordinary words ("ill", "were", "id" are).
        private val PLAIN_CONTRACTIONS = mapOf("im" to "i", "youre" to "you", "theyre" to "they", "thats" to "that",
            "whats" to "what", "wheres" to "where", "hows" to "how", "whos" to "who", "hes" to "he", "shes" to "she",
            "ive" to "i", "youve" to "you", "weve" to "we", "youll" to "you", "itll" to "it", "lets" to "")
        // A plural or -ing form whose meaning differs from the base sign, or a word that only looks inflected.
        private val NO_BASE_FORM = setOf("news", "times", "meeting", "meetings", "this", "his", "was", "its", "thus",
            "always", "sometimes", "perhaps", "series", "species", "thing", "things", "nothing", "something",
            "anything", "everything", "morning", "evening", "during", "being", "left")
        private val IRREGULAR = mapOf("went" to "go", "gone" to "go", "ate" to "eat", "eaten" to "eat", "saw" to "see",
            "seen" to "see", "made" to "make", "gave" to "give", "given" to "give", "took" to "take", "taken" to "take",
            "told" to "tell", "wrote" to "write", "written" to "write", "came" to "come", "got" to "get",
            "gotten" to "get", "had" to "have", "knew" to "know", "known" to "know", "felt" to "feel", "sat" to "sit",
            "slept" to "sleep", "met" to "meet", "bought" to "buy", "sold" to "sell", "sent" to "send", "ran" to "run",
            "drove" to "drive", "driven" to "drive", "understood" to "understand", "thought" to "think",
            "found" to "find", "kept" to "keep", "did" to "do", "lost" to "lose", "spoke" to "speak",
            "spoken" to "speak", "woke" to "wake", "began" to "begin", "begun" to "begin", "paid" to "pay", "has" to "have",
            "men" to "man", "women" to "woman")
    }
}

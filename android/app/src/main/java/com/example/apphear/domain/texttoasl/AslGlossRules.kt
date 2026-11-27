package com.example.apphear.domain.texttoasl

import java.util.Locale

/**
 * Avatar vocabulary v4 text rules (flag `avatarVocabV4`): English words ASL does not sign are not fingerspelled.
 * - contractions: I'm -> I, you're -> YOU, that's -> THAT, I'll -> I, let's -> (nothing); "can't", "don't" stay whole;
 * - dropped: articles (a, an, the), forms of "be", "to", "of", "at", "and"; do / does / did right before a subject
 *   pronoun ("Do you want ..." -> YOU WANT);
 * - word forms: books -> BOOK, learning -> LEARN, went -> GO, only when the base word has a sign.
 * Never dropped: negation, question words, anything a multi-word sign matches ("play a game"), names after
 * "my name is" (the planner stops the rules there). The order of the remaining signs is the English order.
 */
class AslGlossRules {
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

    private companion object {
        val DROPPED = setOf("a", "an", "the", "am", "is", "are", "was", "were", "be", "been", "being",
            "to", "of", "at", "and")
        val AUXILIARIES = setOf("do", "does", "did")
        val SUBJECTS = setOf("i", "you", "we", "they", "he", "she", "it")
        // Typed without an apostrophe; only forms that are not also ordinary words ("ill", "were", "id" are).
        val PLAIN_CONTRACTIONS = mapOf("im" to "i", "youre" to "you", "theyre" to "they", "thats" to "that",
            "whats" to "what", "wheres" to "where", "hows" to "how", "whos" to "who", "hes" to "he", "shes" to "she",
            "ive" to "i", "youve" to "you", "weve" to "we", "youll" to "you", "itll" to "it", "lets" to "")
        // A plural or -ing form whose meaning differs from the base sign, or a word that only looks inflected.
        val NO_BASE_FORM = setOf("news", "times", "meeting", "meetings", "this", "his", "was", "its", "thus",
            "always", "sometimes", "perhaps", "series", "species", "thing", "things", "nothing", "something",
            "anything", "everything", "morning", "evening", "during", "being", "left")
        val IRREGULAR = mapOf("went" to "go", "gone" to "go", "ate" to "eat", "eaten" to "eat", "saw" to "see",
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

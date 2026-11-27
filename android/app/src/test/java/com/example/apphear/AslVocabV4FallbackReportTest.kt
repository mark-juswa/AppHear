package com.example.apphear

import com.example.apphear.domain.texttoasl.*
import com.google.gson.JsonElement
import com.google.gson.JsonParser
import java.nio.file.Files
import java.nio.file.Path
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * How often Text-to-ASL fingerspells, measured with the real planner on the Original character's word list
 * (committed manifests; the GLB is not needed): an everyday / school / classroom sentence set, and the guided-demo
 * sentences already in the app (held out: not used to choose vocabulary). Prints the table in docs/avatar-vocab-v4.md.
 */
class AslVocabV4FallbackReportTest {
    private val src = Path.of("src")
    private fun json(path: Path) = JsonParser.parseString(String(Files.readAllBytes(path))).asJsonObject
    private val v1 = src.resolve("aslOriginalWords/assets")
    private val spelling = json(v1.resolve(AslFingerspellingBundle.MANIFEST))
    private val letters = AslFingerspellingBundle.letters(spelling.getAsJsonArray("letters").map {
        val e = it.asJsonObject
        AslFingerspellingBundle.Letter(e.get("letter").asString.single(), e.get("animationName").asString, e.get("durationMs").asLong)
    })

    /** Sign id -> English forms, as the Original catalog builds them (main manifest, word batch, additions, aliases). */
    private fun originalWords(): List<AslAnimationAsset> {
        val forms = linkedMapOf<String, MutableList<String>>()
        val owner = mutableMapOf<String, String>()
        // First owner wins (the app's merge order); a later duplicate form is skipped.
        fun add(id: String, english: List<String>) = english.forEach { form ->
            val key = AslTextNormalizer().normalizeSequence(form)
            if (owner.getOrPut(key) { id } == id) forms.getOrPut(id) { mutableListOf() }.add(form)
        }
        json(src.resolve("main/assets/asl_animations/manifest.json")).getAsJsonArray("clips").map { it.asJsonObject }
            .filter { it.get("type").asString == "word" || it.get("type").asString == "phrase" }
            .forEach { c -> add(c.get("id").asString, c.getAsJsonArray("aliases").map { it.asString }) }
        json(v1.resolve(OriginalWordBatchCatalog.MANIFEST)).getAsJsonArray("newClips").map { it.asJsonObject }
            .forEach { c -> add(c.get("id").asString, c.getAsJsonArray("aliases").map { it.asString }) }
        spelling.getAsJsonArray("wordAdditions").map { it.asJsonObject }
            .forEach { c -> add(c.get("id").asString, c.getAsJsonArray("english").map { it.asString }) }
        json(src.resolve("main/assets/asl_animations/existing_aliases_asl.json")).getAsJsonArray("aliases").map { it.asJsonObject }
            .forEach { c -> add(c.get("signId").asString, c.getAsJsonArray("english").map { it.asString }) }
        return forms.map { (id, english) -> AslAnimationAsset(id, id, AslFingerspellingBundle.PATH, AslAnimationAsset.Type.WORD,
            english.distinct(), AslAnimationAsset.Replacement(null, "SIGN_$id", 1500),
            SignDictionaryMetadata(avatarProfile = AslSingleAvatarPolicy.profile)) }
    }

    private fun withV4(words: List<AslAnimationAsset>): List<AslAnimationAsset> {
        val root = json(src.resolve("avatarVocabV4/assets").resolve(AslAvatarVocabV4.MANIFEST))
        fun changes(key: String) = root.getAsJsonArray(key).map { it.asJsonObject }.map { e ->
            AslAvatarVocabV4.AliasChange(e.get("signId").asString, e.getAsJsonArray("english").map { it.asString }, e.get("reference").asString)
        }
        return AslAvatarVocabV4.apply(words, changes("synonyms"), changes("removedAliases"))
    }

    private fun everydaySentences() = Files.readAllLines(Path.of("src/test/resources/avatar_vocab_v4/everyday_school_sentences.txt"))
        .map { it.trim() }.filter { it.isNotEmpty() && !it.startsWith("#") }

    private fun demoSentences(): List<String> {
        val out = sortedSetOf<String>()
        val keys = setOf("text", "phrasings", "alternatives", "answer", "questions", "heard")
        fun walk(e: JsonElement, key: String) {
            when {
                e.isJsonObject -> e.asJsonObject.entrySet().forEach { (k, v) -> walk(v, k) }
                e.isJsonArray -> e.asJsonArray.forEach { walk(it, key) }
                e.isJsonPrimitive && e.asJsonPrimitive.isString && key in keys -> {
                    val s = e.asString
                    if (' ' in s && s.split(' ').size in 2..18 && s.first().isLetter())
                        out += s.replace(Regex("\\{[^}]*\\}"), "").trim()
                }
            }
        }
        for (f in listOf("question_bank_v1", "scenarios_v1", "scenarios_v2", "topics_v1", "topics_v2"))
            walk(JsonParser.parseString(String(Files.readAllBytes(src.resolve("main/assets/guided_demo/$f.json")))), "")
        return out.toList()
    }

    private data class Rate(val sentences: Int, val anySpelled: Int, val words: Int, val spelledWords: Int, val top: List<Pair<String, Int>>) {
        override fun toString() = "%d sentences: %.1f %% with fingerspelling, %.1f %% of words fingerspelled; top: %s".format(
            sentences, 100.0 * anySpelled / sentences, 100.0 * spelledWords / words, top.joinToString { "${it.first} ${it.second}" })
    }

    private fun rate(planner: AslTranslationPlanner, sentences: List<String>): Rate {
        val normalizer = AslTextNormalizer()
        var any = 0; var words = 0; var spelled = 0
        val missing = mutableMapOf<String, Int>()
        for (s in sentences) {
            val plan = planner.plan(s)
            words += normalizer.normalizeSequence(s).split(' ').count { it.isNotBlank() }
            spelled += plan.fingerspelledWords.size
            if (plan.fingerspelledWords.isNotEmpty()) any++
            plan.fingerspelledWords.forEach { missing.merge(it, 1, Int::plus) }
        }
        return Rate(sentences.size, any, words, spelled, missing.entries.sortedByDescending { it.value }.take(25).map { it.key to it.value })
    }

    @Test fun phaseZeroCutsFingerspelling() {
        val base = originalWords()
        fun planner(words: List<AslAnimationAsset>, rules: AslGlossRules?) = AslAnimationCatalog.fromAssets(words, letters).let {
            AslTranslationPlanner(it, AslGrammarRegistry(), AslPhrasePlanner(it, completeWordFallback = true,
                dictionarySequenceMode = true, glossRules = rules))
        }
        val before = planner(base, null)
        val after = planner(withV4(base), AslGlossRules())
        for ((name, sentences) in listOf("everyday/school" to everydaySentences(), "guided demo (held out)" to demoSentences())) {
            val b = rate(before, sentences)
            val a = rate(after, sentences)
            println("[vocab-v4] $name BEFORE $b")
            println("[vocab-v4] $name PHASE0 $a")
            assertTrue("$name: $a vs $b", a.spelledWords < b.spelledWords * 0.85)
        }
    }
}

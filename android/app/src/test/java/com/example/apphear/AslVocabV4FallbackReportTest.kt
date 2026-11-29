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
        // Original character = clips on its own rig (AslAvatarCatalogPolicy.originalHuman): the batch replacements of
        // main-manifest clips, the batch's new clips and the resident additions; legacy standalone clips are left out.
        val batch = json(v1.resolve(OriginalWordBatchCatalog.MANIFEST))
        val replaced = batch.getAsJsonArray("replacements").map { it.asJsonObject.get("id").asString }.toSet()
        json(src.resolve("main/assets/asl_animations/manifest.json")).getAsJsonArray("clips").map { it.asJsonObject }
            .filter { (it.get("type").asString == "word" || it.get("type").asString == "phrase") && it.get("id").asString in replaced }
            .forEach { c -> add(c.get("id").asString, c.getAsJsonArray("aliases").map { it.asString }) }
        batch.getAsJsonArray("newClips").map { it.asJsonObject }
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
        // Phase 0 alone: only the synonyms of signs that existed before v4 (later ones name v4 signs, e.g. WITH).
        val ids = words.map { it.id }.toSet()
        return AslAvatarVocabV4.apply(words, changes("synonyms").filter { it.signId in ids },
            changes("removedAliases").filter { it.signId in ids })
    }

    /** The new authored signs from the built v2 manifest (git-ignored); empty when it is not built here. */
    private fun builtWords(): List<AslAvatarVocabV4.Word> {
        val manifest = src.resolve("avatarSignsV2/assets").resolve(AslAvatarSignsV2.MANIFEST)
        if (!Files.exists(manifest)) return emptyList()
        val root = json(manifest)
        if (!root.has("wordsV4")) return emptyList()
        return root.getAsJsonArray("wordsV4").map { it.asJsonObject }.map { e -> AslAvatarVocabV4.Word(e.get("id").asString,
            e.getAsJsonArray("english").map { it.asString }, e.getAsJsonArray("gloss").map { it.asString },
            e.get("animationName").asString, e.get("durationMs").asLong, e.get("reference").asString, e.get("meaning").asString,
            if (e.has("questionOf")) e.get("questionOf").asString else null) }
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

    /** Phase 5a: a directional phrase plays as one clip inside a sentence ("help me" is one HELP toward the signer,
     *  not HELP + ME); the words around it still plan as before. */
    @Test fun directionalPhrasesPlayAsOneClipInsideASentence() {
        val words = builtWords()
        if (words.none { it.id == "help_me" }) return   // phase-5 build not present here
        val root = json(src.resolve("avatarVocabV4/assets").resolve(AslAvatarVocabV4.MANIFEST))
        fun changes(key: String) = root.getAsJsonArray(key).map { it.asJsonObject }.map { e ->
            AslAvatarVocabV4.AliasChange(e.get("signId").asString, e.getAsJsonArray("english").map { it.asString }, e.get("reference").asString)
        }
        val catalog = AslAnimationCatalog.fromAssets(
            AslAvatarVocabV4.apply(originalWords(), changes("synonyms"), changes("removedAliases"), words), letters)
        val planner = AslTranslationPlanner(catalog, AslGrammarRegistry(), AslPhrasePlanner(catalog, completeWordFallback = true,
            dictionarySequenceMode = true, glossRules = AslGlossRules()))
        for ((text, id) in listOf("Can you help me with my homework?" to "help_me", "Please show me the library" to "show_me",
                "Give it to me" to "give_me", "Can I ask you a question?" to "ask_you", "You ask me" to "ask_me")) {
            val ids = planner.plan(text).queue.map { it.id }
            assertTrue("$text -> $ids", id in ids)
        }
        val ids = planner.plan("Can you help me with my homework?").queue.map { it.id }
        assertTrue("help me must not split: $ids", "me" !in ids && ids.indexOf("help_me") == ids.lastIndexOf("help_me"))
    }

    private fun v4Planner(): AslTranslationPlanner {
        val root = json(src.resolve("avatarVocabV4/assets").resolve(AslAvatarVocabV4.MANIFEST))
        fun changes(key: String) = root.getAsJsonArray(key).map { it.asJsonObject }.map { e ->
            AslAvatarVocabV4.AliasChange(e.get("signId").asString, e.getAsJsonArray("english").map { it.asString }, e.get("reference").asString)
        }
        val catalog = AslAnimationCatalog.fromAssets(
            AslAvatarVocabV4.apply(originalWords(), changes("synonyms"), changes("removedAliases"), builtWords()), letters)
        return AslTranslationPlanner(catalog, AslGrammarRegistry(), AslPhrasePlanner(catalog, completeWordFallback = true,
            dictionarySequenceMode = true, glossRules = AslGlossRules()))
    }

    /** Phase 5b: a yes/no question ends on the last sign's copy with raised brows; WH questions and statements keep
     *  the plain sign. */
    @Test fun yesNoQuestionsEndWithRaisedBrows() {
        if (builtWords().none { it.questionOf != null }) return   // phase-5b build not present here
        val planner = v4Planner()
        fun ids(text: String) = planner.plan(text).queue.map { it.id }
        assertTrue(ids("Do you understand?").toString(), ids("Do you understand?").last() == "understand_q")
        assertTrue(ids("Are you hungry?").toString(), ids("Are you hungry?").last() == "hungry_q")
        assertTrue(ids("Are you ready").toString(), ids("Are you ready").last() == "ready_q")
        assertTrue(ids("I understand.").toString(), ids("I understand.").last() == "understand")
        assertTrue(ids("What do you understand?").toString(), "understand_q" !in ids("What do you understand?"))
        assertTrue(ids("Can you help me?").toString(), ids("Can you help me?").last() == "help_me")
    }

    /** Phase 5c: sourced phrases play in ASL order (WH sign at the end); other sentences keep English order. */
    @Test fun phraseTablePlaysAslOrder() {
        if (builtWords().none { it.id == "help_me" }) return
        val planner = v4Planner()
        fun ids(text: String) = planner.plan(text).queue.map { it.id }
        assertTrue(ids("Where do you live?").toString(), ids("Where do you live?") == listOf("you", "live", "where"))
        assertTrue(ids("What's your name?").toString(), ids("What's your name?") == listOf("you", "name", "what"))
        assertTrue(ids("Hi, where do you work?").toString(), ids("Hi, where do you work?").takeLast(3) == listOf("you", "work", "where"))
        assertTrue(ids("Where is the library?").toString(), ids("Where is the library?") == listOf("where", "library"))
        // every phrase's signs exist in the Original's catalog
        val known = withV4(originalWords()).map { it.id }.toSet() + builtWords().map { it.id }
        for (p in AslGlossRules.PHRASES) assertTrue("${p.id}: ${p.signIds - known}", known.containsAll(p.signIds))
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
        return Rate(sentences.size, any, words, spelled, missing.entries.sortedByDescending { it.value }.take(60).map { it.key to it.value })
    }

    @Test fun phaseZeroCutsFingerspelling() {
        val base = originalWords()
        fun planner(words: List<AslAnimationAsset>, rules: AslGlossRules?) = AslAnimationCatalog.fromAssets(words, letters).let {
            AslTranslationPlanner(it, AslGrammarRegistry(), AslPhrasePlanner(it, completeWordFallback = true,
                dictionarySequenceMode = true, glossRules = rules))
        }
        val before = planner(base, null)
        val after = planner(withV4(base), AslGlossRules())
        val words = builtWords()
        val phase1 = if (words.isEmpty()) null else {
            val root = json(src.resolve("avatarVocabV4/assets").resolve(AslAvatarVocabV4.MANIFEST))
            fun changes(key: String) = root.getAsJsonArray(key).map { it.asJsonObject }.map { e ->
                AslAvatarVocabV4.AliasChange(e.get("signId").asString, e.getAsJsonArray("english").map { it.asString }, e.get("reference").asString)
            }
            planner(AslAvatarVocabV4.apply(base, changes("synonyms"), changes("removedAliases"), words), AslGlossRules())
        }
        for ((name, sentences) in listOf("everyday/school" to everydaySentences(), "guided demo (held out)" to demoSentences())) {
            val b = rate(before, sentences)
            val a = rate(after, sentences)
            println("[vocab-v4] $name BEFORE $b")
            println("[vocab-v4] $name PHASE0 $a")
            assertTrue("$name: $a vs $b", a.spelledWords < b.spelledWords * 0.85)
            if (phase1 != null) {
                val c = rate(phase1, sentences)
                println("[vocab-v4] $name PHASE1 (${words.size} signs) $c")
                assertTrue("$name: $c vs $a", c.spelledWords < a.spelledWords)
            }
        }
    }
}

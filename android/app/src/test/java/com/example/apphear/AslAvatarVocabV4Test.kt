package com.example.apphear

import com.example.apphear.domain.texttoasl.*
import com.google.gson.JsonObject
import com.google.gson.JsonParser
import java.nio.file.Files
import java.nio.file.Path
import org.junit.Assert.*
import org.junit.Test

/** Avatar vocabulary v4, phase 0: synonyms onto existing signs, the wrong "for" alias removed, and the text rules. */
class AslAvatarVocabV4Test {
    private val v1Root = Path.of("src/aslOriginalWords/assets")
    private val registry = JsonParser.parseString(String(Files.readAllBytes(v1Root.resolve(AslFingerspellingBundle.MANIFEST)))).asJsonObject
    private val letters = AslFingerspellingBundle.letters(registry.getAsJsonArray("letters").map {
        val e = it.asJsonObject
        AslFingerspellingBundle.Letter(e.get("letter").asString.single(), e.get("animationName").asString, e.get("durationMs").asLong)
    })
    private fun word(id: String, vararg aliases: String) = AslAnimationAsset(id, id, AslFingerspellingBundle.PATH,
        AslAnimationAsset.Type.WORD, if (aliases.isEmpty()) listOf(id.replace('_', ' ')) else aliases.toList(),
        AslAnimationAsset.Replacement(null, "SIGN_${id.uppercase()}", 1500),
        SignDictionaryMetadata(avatarProfile = AslSingleAvatarPolicy.profile))
    private val words = listOf(word("i_me", "i", "me"), word("you"), word("hungry"), word("want"), word("eat"),
        word("student"), word("hello", "hello", "hi", "hey"), word("how"), word("my"), word("name"), word("hope"),
        word("book"), word("go"), word("new"), word("understand"), word("play_game", "play a game"), word("be"),
        word("clean"), word("finish"), word("like_affection_for", "like", "affection", "for"), word("thank_you", "thank you"),
        word("help"), word("your"), word("do"), word("same"))
    private val v4 = AslAvatarVocabV4.apply(words,
        listOf(AslAvatarVocabV4.AliasChange("clean", listOf("nice"), "https://www.lifeprint.com/asl101/pages-signs/n/nice.htm"),
            AslAvatarVocabV4.AliasChange("finish", listOf("done", "already"), "https://www.lifeprint.com/asl101/pages-signs/f/finish.htm"),
            AslAvatarVocabV4.AliasChange("same", listOf("me too"), "https://www.lifeprint.com/asl101/pages-signs/s/same.htm")),
        listOf(AslAvatarVocabV4.AliasChange("like_affection_for", listOf("for"), "https://www.lifeprint.com/asl101/pages-signs/f/for.htm")))
    private val catalog = AslAnimationCatalog.fromAssets(v4, letters)
    private val namePrefix = EverydayAslExpression("everyday_my_name", listOf("My name is", "My name"), "Introduce yourself",
        listOf(EverydayAslExpression.RequiredSign("NAME", listOf("name"))), listOf("https://www.lifeprint.com/"),
        "review", namePrefixes = listOf("My name"))
    private val rules = AslTranslationPlanner(catalog, AslGrammarRegistry(everydayExpressions = listOf(namePrefix)),
        AslPhrasePlanner(catalog, completeWordFallback = true, dictionarySequenceMode = true, glossRules = AslGlossRules()))
    private val noRules = AslTranslationPlanner(catalog, AslGrammarRegistry(everydayExpressions = listOf(namePrefix)))

    /** Signs played, with each fingerspelled word shown as "#WORD". */
    private fun AslTranslationPlanner.signs(text: String): List<String> {
        val out = mutableListOf<String>()
        for (asset in plan(text).queue) {
            if (asset.type == AslAnimationAsset.Type.LETTER) {
                val spelled = Regex("Fingerspelling (\\w+):").find(asset.displayText)!!.groupValues[1]
                if (out.lastOrNull() != "#$spelled" || asset.displayText.contains("(1/")) out += "#$spelled"
            } else out += asset.id
        }
        return out
    }

    @Test fun synonymsPlayTheExistingSignAndForIsNoLongerLike() {
        assertEquals(listOf("clean"), rules.signs("nice"))
        assertEquals(listOf("i_me", "finish"), rules.signs("I'm done"))
        assertEquals(listOf("same"), rules.signs("Me too!"))
        assertEquals(listOf("thank_you", "#FOR", "your", "help"), rules.signs("Thank you for your help"))
        assertEquals(listOf("like_affection_for"), rules.signs("like"))
    }

    @Test fun englishFillerIsNotFingerspelled() {
        assertEquals(listOf("i_me", "hungry"), rules.signs("I am hungry."))
        assertEquals(listOf("i_me", "hungry"), rules.signs("I'm hungry"))
        assertEquals(listOf("i_me", "hungry"), rules.signs("Im hungry"))
        assertEquals(listOf("you", "want", "eat"), rules.signs("Do you want to eat?"))
        assertEquals(listOf("i_me", "student"), rules.signs("I am a student"))
        assertEquals(listOf("hello", "how", "you"), rules.signs("Hi, how are you?"))
        assertEquals(listOf("eat"), rules.signs("Let's eat"))
        assertEquals(listOf("i_me", "understand"), rules.signs("I'll understand"))
    }

    @Test fun multiWordSignsAndNegationAreKept() {
        assertEquals(listOf("play_game"), rules.signs("play a game"))
        assertEquals(listOf("i_me", "#DONT", "understand"), rules.signs("I don't understand"))
        assertEquals(listOf("#NOT", "hungry"), rules.signs("not hungry"))
        assertEquals(listOf("i_me", "do", "my", "book"), rules.signs("I do my book"))
    }

    @Test fun wordFormsUseTheBaseSignOnlyWhenItExists() {
        assertEquals(listOf("i_me", "want", "book"), rules.signs("I wanted the books"))
        assertEquals(listOf("i_me", "go"), rules.signs("I went"))
        assertEquals(listOf("#NEWS"), rules.signs("news"))
        assertEquals(listOf("#TABLES"), rules.signs("tables"))
    }

    @Test fun namesAreSpelledEvenWhenTheyAreSigns() {
        assertEquals(listOf("my", "name", "#HOPE"), rules.signs("My name is Hope"))
        assertEquals(listOf("my", "name", "#BE"), rules.signs("My name is Be"))
    }

    @Test fun onlyFillerIsStillShownAndFlagOffIsUnchanged() {
        assertEquals(listOf("#THE"), rules.signs("the"))
        assertEquals(listOf("i_me", "#AM", "hungry"), noRules.signs("I am hungry"))
        assertEquals(listOf("be"), noRules.signs("be"))
    }

    @Test fun badOverlaysAreRejected() {
        fun change(id: String, vararg english: String) = AslAvatarVocabV4.AliasChange(id, english.toList(), "https://www.lifeprint.com/")
        assertThrows(IllegalArgumentException::class.java) { AslAvatarVocabV4.apply(words, listOf(change("missing", "x")), emptyList()) }
        assertThrows(IllegalArgumentException::class.java) { AslAvatarVocabV4.apply(words, listOf(change("clean", "hungry")), emptyList()) }
        assertThrows(IllegalArgumentException::class.java) { AslAvatarVocabV4.apply(words, emptyList(), listOf(change("clean", "nice"))) }
        assertThrows(IllegalArgumentException::class.java) {
            AslAvatarVocabV4.apply(words, listOf(AslAvatarVocabV4.AliasChange("clean", listOf("nice"), "http://x")), emptyList())
        }
    }

    private fun v4word(id: String, vararg english: String) = AslAvatarVocabV4.Word(id, english.toList(),
        listOf(id.uppercase()), "SIGN_${id.uppercase()}_V4", 1700, "https://www.lifeprint.com/asl101/", "meaning of $id")

    @Test fun newSignsAreAddedAsWordsOnTheV2Glb() {
        val withWords = AslAvatarVocabV4.apply(words, emptyList(),
            listOf(AslAvatarVocabV4.AliasChange("like_affection_for", listOf("for"), "https://www.lifeprint.com/")),
            listOf(v4word("for", "for"), v4word("cant", "can't", "cannot"), v4word("ix", "it", "this")))
        val catalog = AslAnimationCatalog.fromAssets(withWords, letters)
        val planner = AslTranslationPlanner(catalog, AslGrammarRegistry(),
            AslPhrasePlanner(catalog, completeWordFallback = true, dictionarySequenceMode = true, glossRules = AslGlossRules()))
        assertEquals(listOf("thank_you", "for", "your", "help"), planner.signs("Thank you for your help"))
        assertEquals(listOf("i_me", "cant", "understand"), planner.signs("I can't understand"))
        assertEquals(listOf("ix", "hungry"), planner.signs("It is hungry"))
        val cant = withWords.single { it.id == "cant" }
        assertEquals(AslAvatarSignsV2.PATH, cant.assetPath)
        assertEquals("SIGN_CANT_V4", cant.replacement?.animationName)
        assertEquals(listOf("CANT"), cant.metadata.gloss)
    }

    @Test fun badNewSignsAreRejected() {
        fun bad(w: AslAvatarVocabV4.Word) = assertThrows(IllegalArgumentException::class.java) {
            AslAvatarVocabV4.apply(words, emptyList(), emptyList(), listOf(w))
        }
        bad(v4word("hungry", "starving"))                             // id already a sign
        bad(v4word("nice2", "hungry"))                                // form already owned
        bad(v4word("x", "x").copy(animationName = "SIGN_X_V3"))
        bad(v4word("x", "x").copy(durationMs = 100))
        bad(v4word("x", "x").copy(reference = "http://x"))
    }

    /** The built v2 manifest (git-ignored, present after vocab_v4.py build) adds wordsV4 that fit the catalog. */
    @Test fun builtManifestWordsV4AreValid() {
        val manifest = Path.of("src/avatarSignsV2/assets").resolve(AslAvatarSignsV2.MANIFEST)
        org.junit.Assume.assumeTrue(Files.exists(manifest))
        val root = JsonParser.parseString(String(Files.readAllBytes(manifest))).asJsonObject
        org.junit.Assume.assumeTrue(root.has("wordsV4"))
        val entries = root.getAsJsonArray("wordsV4").map { it.asJsonObject }
        assertTrue(entries.size >= 40)
        val parsed = entries.map { e -> AslAvatarVocabV4.Word(e.get("id").asString,
            e.getAsJsonArray("english").map { it.asString }, e.getAsJsonArray("gloss").map { it.asString },
            e.get("animationName").asString, e.get("durationMs").asLong, e.get("reference").asString, e.get("meaning").asString,
            if (e.has("questionOf")) e.get("questionOf").asString else null) }
        parsed.forEach { AslAvatarVocabV4.asset(it) }
        assertEquals(parsed.size, parsed.map { it.id }.toSet().size)
    }

    /** The committed data file names real Original-character signs and only adds forms nobody else owns. */
    @Test fun committedDataFileMatchesTheOriginalCatalog() {
        val file = Path.of("src/avatarVocabV4/assets").resolve(AslAvatarVocabV4.MANIFEST)
        val root = JsonParser.parseString(String(Files.readAllBytes(file))).asJsonObject
        assertEquals(1, root.get("schemaVersion").asInt)
        assertEquals(AslAvatarVocabV4.STATUS, root.get("status").asString)
        val owners = mutableMapOf<String, String>()
        fun add(id: String, forms: Iterable<String>) = forms.forEach { owners[AslTextNormalizer().normalizeSequence(it)] = id }
        val main = JsonParser.parseString(String(Files.readAllBytes(Path.of("src/main/assets/asl_animations/manifest.json")))).asJsonObject
        main.getAsJsonArray("clips").map { it.asJsonObject }.forEach { c -> add(c.get("id").asString, c.getAsJsonArray("aliases").map { it.asString }) }
        val batch = JsonParser.parseString(String(Files.readAllBytes(v1Root.resolve(OriginalWordBatchCatalog.MANIFEST)))).asJsonObject
        batch.getAsJsonArray("newClips").map { it.asJsonObject }.forEach { c -> add(c.get("id").asString, c.getAsJsonArray("aliases").map { it.asString }) }
        registry.getAsJsonArray("wordAdditions").map { it.asJsonObject }.forEach { c -> add(c.get("id").asString, c.getAsJsonArray("english").map { it.asString }) }
        // Synonyms may also name an authored v4 sign (phase 6: TOGETHER -> WITH), listed in the built v2 manifest.
        val built = Path.of("src/avatarSignsV2/assets").resolve(AslAvatarSignsV2.MANIFEST)
        val v4Ids = if (!Files.exists(built)) emptySet() else JsonParser.parseString(String(Files.readAllBytes(built)))
            .asJsonObject.getAsJsonArray("wordsV4")?.map { w -> w.asJsonObject.also { o ->
                o.getAsJsonArray("english").forEach { f -> owners.putIfAbsent(AslTextNormalizer().normalizeSequence(f.asString),
                    o.get("id").asString) } }.get("id").asString }?.toSet().orEmpty()
        val ids = owners.values.toSet() + v4Ids
        fun entries(key: String) = root.getAsJsonArray(key).map { it.asJsonObject }
        for (e: JsonObject in entries("synonyms") + entries("removedAliases")) {
            org.junit.Assume.assumeTrue(Files.exists(built) || e.get("signId").asString in owners.values)
            assertTrue(e.get("signId").asString, e.get("signId").asString in ids)
            assertTrue(e.get("reference").asString.startsWith("https://www.lifeprint.com/"))
        }
        for (e in entries("synonyms")) for (form in e.getAsJsonArray("english").map { AslTextNormalizer().normalizeSequence(it.asString) }) {
            assertTrue("$form already belongs to ${owners[form]}", owners[form] == null || owners[form] == e.get("signId").asString)
        }
        for (e in entries("removedAliases")) for (form in e.getAsJsonArray("english").map { it.asString }) {
            assertEquals(e.get("signId").asString, owners[form])
        }
    }
}

package com.example.apphear

import com.example.apphear.domain.texttoasl.*
import com.google.gson.JsonParser
import java.nio.file.Files
import java.nio.file.Path
import org.junit.Assert.*
import org.junit.Assume
import org.junit.Test

/**
 * Vocabulary v4 against the pose aliases (bug 2026-11-29: the phone rejected the whole v4 overlay because STAND's
 * "stand" was also an alias of the neutral pose, which the v4 alias check skipped but AslAnimationCatalog does not).
 */
class AslVocabV4PoseAliasTest {
    private val src = Path.of("src")
    private fun json(path: Path) = JsonParser.parseString(String(Files.readAllBytes(path))).asJsonObject
    private val v1 = src.resolve("aslOriginalWords/assets")

    private fun asset(id: String, type: AslAnimationAsset.Type, aliases: List<String>) = AslAnimationAsset(id, id,
        AslFingerspellingBundle.PATH, type, aliases, AslAnimationAsset.Replacement(null, "SIGN_${id.uppercase()}", 1500),
        SignDictionaryMetadata(avatarProfile = AslSingleAvatarPolicy.profile))

    private fun v4word(id: String, vararg english: String) = AslAvatarVocabV4.Word(id, english.toList(),
        listOf(id.uppercase()), "SIGN_${id.uppercase()}_V4", 1700, "https://www.lifeprint.com/asl101/", "meaning of $id")

    private val pose = asset("idle", AslAnimationAsset.Type.POSE, listOf("idle", "rest", "stand"))
    private val hello = asset("hello", AslAnimationAsset.Type.WORD, listOf("hello", "hi"))

    @Test fun aNewSignTakesAFormOnlyThePoseHolds() {
        val result = AslAvatarVocabV4.apply(listOf(hello, pose), emptyList(), emptyList(),
            listOf(v4word("stand", "stand", "stand up", "standing")))
        val catalog = AslAnimationCatalog.fromAssets(result)
        assertEquals("stand", catalog.findByAlias("stand")?.id)
        assertEquals("idle", catalog.findByAlias("idle")?.id)
        assertEquals("idle", catalog.findByAlias("rest")?.id)
        assertEquals(listOf("idle", "rest"), result.single { it.id == "idle" }.aliases)
        assertEquals(AslAnimationAsset.Type.POSE, result.single { it.id == "idle" }.type)
    }

    @Test fun thePoseKeepsItsNameAndSignsStillCannotShareForms() {
        assertThrows(IllegalArgumentException::class.java) {
            AslAvatarVocabV4.apply(listOf(hello, pose), emptyList(), emptyList(), listOf(v4word("neutral", "idle")))
        }
        assertThrows(IllegalArgumentException::class.java) {
            AslAvatarVocabV4.apply(listOf(hello, pose), emptyList(), emptyList(), listOf(v4word("hey", "hi")))
        }
        // Without new signs the pose is untouched.
        assertEquals(pose, AslAvatarVocabV4.apply(listOf(hello, pose), emptyList(), emptyList()).single { it.id == "idle" })
    }

    /**
     * The real main manifest (every clip, its pose aliases included), the Original word batch, resident additions and
     * existing aliases, plus the approved v4 manifest (git-ignored; restored from approved-p7, see
     * docs/baseline-2026-11-29-avatar.md) and the committed v4 data file: the overlay applies and the catalog builds.
     */
    @Test fun approvedV4ManifestFitsTheRealCatalog() {
        val built = src.resolve("avatarSignsV2/assets").resolve(AslAvatarSignsV2.MANIFEST)
        Assume.assumeTrue("approved v4 manifest not restored", Files.exists(built))
        val forms = linkedMapOf<String, MutableList<String>>()
        val types = mutableMapOf<String, AslAnimationAsset.Type>()
        val owner = mutableMapOf<String, String>()
        // First owner wins (the app's merge order); the clip type comes from the main manifest (idle = pose).
        fun add(id: String, english: List<String>, type: AslAnimationAsset.Type = AslAnimationAsset.Type.WORD) {
            types.putIfAbsent(id, type)
            english.forEach { form ->
                if (owner.getOrPut(form.lowercase().trim()) { id } == id) forms.getOrPut(id) { mutableListOf() }.add(form)
            }
        }
        // Original character (AslAvatarCatalogPolicy.originalHuman): the main-manifest clips the batch replaced and the
        // pose; legacy standalone clips (e.g. this_theirs) are dropped.
        val batch = json(v1.resolve(OriginalWordBatchCatalog.MANIFEST))
        val replaced = batch.getAsJsonArray("replacements").map { it.asJsonObject.get("id").asString }.toSet()
        json(src.resolve("main/assets/asl_animations/manifest.json")).getAsJsonArray("clips").map { it.asJsonObject }
            .filter { it.get("type").asString == "pose" || it.get("id").asString in replaced }
            .forEach { c ->
                val type = when (c.get("type").asString.lowercase()) {
                    "pose" -> AslAnimationAsset.Type.POSE
                    "word" -> AslAnimationAsset.Type.WORD
                    "letter" -> AslAnimationAsset.Type.LETTER
                    else -> AslAnimationAsset.Type.PHRASE
                }
                add(c.get("id").asString, c.getAsJsonArray("aliases").map { it.asString }, type)
            }
        assertEquals(AslAnimationAsset.Type.POSE, types["idle"])
        assertTrue(forms["idle"]!!.contains("stand"))
        batch.getAsJsonArray("newClips").map { it.asJsonObject }
            .forEach { c -> add(c.get("id").asString, c.getAsJsonArray("aliases").map { it.asString }) }
        json(v1.resolve(AslFingerspellingBundle.MANIFEST)).getAsJsonArray("wordAdditions").map { it.asJsonObject }
            .forEach { c -> add(c.get("id").asString, c.getAsJsonArray("english").map { it.asString }) }
        json(src.resolve("main/assets/asl_animations/existing_aliases_asl.json")).getAsJsonArray("aliases")
            .map { it.asJsonObject }.forEach { c -> add(c.get("signId").asString, c.getAsJsonArray("english").map { it.asString }) }
        // The neutral pose originalHuman adds ("idle", "stand") is the same id with fewer forms; the main manifest's
        // ("idle", "rest", "stand") is the stricter case.
        val assets = forms.map { (id, english) -> asset(id, types.getValue(id), english.distinct()) }

        val words = json(built).getAsJsonArray("wordsV4").map { it.asJsonObject }.map { e -> AslAvatarVocabV4.Word(
            e.get("id").asString, e.getAsJsonArray("english").map { it.asString }, e.getAsJsonArray("gloss").map { it.asString },
            e.get("animationName").asString, e.get("durationMs").asLong, e.get("reference").asString, e.get("meaning").asString,
            if (e.has("questionOf")) e.get("questionOf").asString else null) }
        assertTrue(words.any { it.id == "stand" && "stand" in it.english })
        val data = json(src.resolve("avatarVocabV4/assets").resolve(AslAvatarVocabV4.MANIFEST))
        val ids = assets.map { it.id }.toSet() + words.map { it.id }
        fun changes(key: String) = data.getAsJsonArray(key).map { it.asJsonObject }.map { e ->
            AslAvatarVocabV4.AliasChange(e.get("signId").asString, e.getAsJsonArray("english").map { it.asString }, e.get("reference").asString)
        }.filter { it.signId in ids }   // signs only on the new character are not in this Original-only list

        val result = AslAvatarVocabV4.apply(assets, changes("synonyms"), changes("removedAliases"), words)
        val catalog = AslAnimationCatalog.fromAssets(result)
        assertEquals("stand", catalog.findByAlias("stand")?.id)
        assertEquals("stand", catalog.findByAlias("stand up")?.id)
        assertEquals("idle", catalog.findByAlias("idle")?.id)
        assertEquals(AslAnimationAsset.Type.POSE, catalog.findByAlias("idle")?.type)
        // Every English form of every v4 sign plays that sign (or the question copy's base) on the full catalog.
        for (w in words) for (form in w.english) assertEquals(form, w.id, catalog.findByAlias(form)?.id)
    }
}

package com.example.apphear

import com.example.apphear.domain.texttoasl.*
import com.google.gson.JsonParser
import java.nio.file.Files
import java.nio.file.Path
import org.junit.Assert.*
import org.junit.Assume.assumeTrue
import org.junit.Test

/** Avatar words v3 overlay on top of v2: fixed clips swap in by the action they replace; the rest is untouched. */
class AslAvatarWordsV3Test {
    private val v1Root = Path.of("src/aslOriginalWords/assets")
    private val registry = JsonParser.parseString(String(Files.readAllBytes(v1Root.resolve(AslFingerspellingBundle.MANIFEST)))).asJsonObject
    private val letters = AslFingerspellingBundle.letters(registry.getAsJsonArray("letters").map {
        val e = it.asJsonObject
        AslFingerspellingBundle.Letter(e.get("letter").asString.single(), e.get("animationName").asString, e.get("durationMs").asLong)
    })
    private fun word(id: String) = AslAnimationAsset(id, id, AslFingerspellingBundle.PATH,
        AslAnimationAsset.Type.WORD, listOf(id), AslAnimationAsset.Replacement(null, "SIGN_${id.uppercase()}", 1500),
        SignDictionaryMetadata(avatarProfile = AslSingleAvatarPolicy.profile))
    private val words = listOf("what", "where", "when", "who", "why", "how", "table", "hello").map { word(it) }
    private val v2 = AslAvatarSignsV2.apply(words, letters,
        ('a'..'z').map { AslAvatarSignsV2.Clip("$it", "SIGN_LETTER_${it.uppercaseChar()}_V2", 900, "SIGN_LETTER_${it.uppercaseChar()}_WOLF3D_PREVIEW") },
        AslAvatarSignsV2.QUESTION_WORDS.map { AslAvatarSignsV2.Clip(it, "SIGN_${it.uppercase()}_V2", 2000, "SIGN_${it.uppercase()}") })
    private val fixes = listOf(
        AslAvatarWordsV3.Fix("SIGN_TABLE_V3", 1700, "SIGN_TABLE"),
        AslAvatarWordsV3.Fix("SIGN_WHAT_V3", 1900, "SIGN_WHAT_V2"),
        AslAvatarWordsV3.Fix("SIGN_LETTER_G_V3", 900, "SIGN_LETTER_G_V2"))

    @Test fun fixedClipsReplaceTheirActionOnly() {
        val (assets, alphabet) = AslAvatarWordsV3.apply(v2.first, v2.second, fixes)
        val plan = AslTranslationPlanner(AslAnimationCatalog.fromAssets(assets, alphabet)).plan("table what where hello G")
        assertEquals(listOf("SIGN_TABLE_V3", "SIGN_WHAT_V3", "SIGN_WHERE_V2", "SIGN_HELLO", "SIGN_LETTER_G_V3"),
            plan.queue.map { it.replacement?.animationName })
        assertEquals(1700L, assets.single { it.id == "table" }.replacement?.durationMs)
        assertTrue(plan.queue.all { it.assetPath == AslAvatarSignsV2.PATH })
        assertEquals("SIGN_LETTER_H_V2", alphabet.getValue('h').replacement?.animationName)
    }

    @Test fun invalidFixesAreRejected() {
        assertThrows(IllegalArgumentException::class.java) {
            AslAvatarWordsV3.apply(v2.first, v2.second, listOf(AslAvatarWordsV3.Fix("SIGN_TABLE_X", 1700, "SIGN_TABLE")))
        }
        assertThrows(IllegalArgumentException::class.java) {
            AslAvatarWordsV3.apply(v2.first, v2.second, listOf(AslAvatarWordsV3.Fix("SIGN_TABLE_V3", 100, "SIGN_TABLE")))
        }
    }

    /** The built manifest (git-ignored, present after build.py --words) lists v3 clips for real v2 actions. */
    @Test fun builtManifestFixesPointAtExistingActions() {
        val manifest = Path.of("src/avatarSignsV2/assets").resolve(AslAvatarSignsV2.MANIFEST)
        assumeTrue(Files.exists(manifest))
        val root = JsonParser.parseString(String(Files.readAllBytes(manifest))).asJsonObject
        assumeTrue(root.has("fixesV3"))
        val fixes = root.getAsJsonArray("fixesV3").map { it.asJsonObject }
        assertTrue(fixes.size >= 100)
        assertTrue(fixes.all { it.get("animationName").asString.endsWith("_V3") && it.get("durationMs").asLong in 300..8_000 })
        assertEquals(fixes.size, fixes.map { it.get("fallbackAnimationName").asString }.toSet().size)
    }
}

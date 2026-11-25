package com.example.apphear

import com.example.apphear.domain.texttoasl.*
import com.google.gson.JsonParser
import java.nio.file.Files
import java.nio.file.Path
import java.security.MessageDigest
import org.junit.Assert.*
import org.junit.Assume.assumeTrue
import org.junit.Test

/** Avatar signs v2 overlay: text in -> the right v2 clip out, v1 fallback names, question-word mapping. */
class AslAvatarSignsV2Test {
    private val v1Root = Path.of("src/aslOriginalWords/assets")
    private val v2Root = Path.of("src/avatarSignsV2/assets")
    private val registry = JsonParser.parseString(String(Files.readAllBytes(v1Root.resolve(AslFingerspellingBundle.MANIFEST)))).asJsonObject
    private val letters = AslFingerspellingBundle.letters(registry.getAsJsonArray("letters").map {
        val e = it.asJsonObject
        AslFingerspellingBundle.Letter(e.get("letter").asString.single(), e.get("animationName").asString, e.get("durationMs").asLong)
    })
    private fun word(id: String, alias: String = id) = AslAnimationAsset(id, id, AslFingerspellingBundle.PATH,
        AslAnimationAsset.Type.WORD, listOf(alias), AslAnimationAsset.Replacement(null, "SIGN_${id.uppercase()}", 1500),
        SignDictionaryMetadata(avatarProfile = AslSingleAvatarPolicy.profile))
    private val words = listOf("what", "where", "when", "who", "why", "how", "hello", "your").map { word(it) }
    private val letterClips = ('a'..'z').map {
        AslAvatarSignsV2.Clip("$it", "SIGN_LETTER_${it.uppercaseChar()}_V2", if (it in "jz") 1500 else 900,
            "SIGN_LETTER_${it.uppercaseChar()}_WOLF3D_PREVIEW")
    }
    private val wordClips = AslAvatarSignsV2.QUESTION_WORDS.map {
        AslAvatarSignsV2.Clip(it, "SIGN_${it.uppercase()}_V2", 2000, "SIGN_${it.uppercase()}")
    }

    @Test fun textInGivesTheV2ClipOut() {
        val (assets, alphabet) = AslAvatarSignsV2.apply(words, letters, letterClips, wordClips)
        val plan = AslTranslationPlanner(AslAnimationCatalog.fromAssets(assets, alphabet)).plan("What where when who why how QZ")
        assertEquals(listOf("what", "where", "when", "who", "why", "how", "letter_q", "letter_z"), plan.queue.map { it.id })
        assertEquals(listOf("SIGN_WHAT_V2", "SIGN_WHERE_V2", "SIGN_WHEN_V2", "SIGN_WHO_V2", "SIGN_WHY_V2", "SIGN_HOW_V2",
            "SIGN_LETTER_Q_V2", "SIGN_LETTER_Z_V2"), plan.queue.map { it.replacement?.animationName })
        assertTrue(plan.queue.all { it.assetPath == AslAvatarSignsV2.PATH })
        // every letter, and words other than the six keep their v1 action on the v2 GLB (which holds every v1 action)
        ('a'..'z').forEach { assertEquals("SIGN_LETTER_${it.uppercaseChar()}_V2", alphabet.getValue(it).replacement?.animationName) }
        val hello = assets.single { it.id == "hello" }
        assertEquals(AslAvatarSignsV2.PATH to "SIGN_HELLO", hello.assetPath to hello.replacement?.animationName)
        assertTrue(assets.all { AslSingleAvatarPolicy.permits(it) } && alphabet.values.all { AslSingleAvatarPolicy.permits(it) })
    }

    @Test fun mismatchedFallbackIsRejected() {
        val wrong = letterClips.map { if (it.key == "a") it.copy(fallbackAnimationName = "SIGN_LETTER_B_WOLF3D_PREVIEW") else it }
        assertThrows(IllegalArgumentException::class.java) { AslAvatarSignsV2.apply(words, letters, wrong, wordClips) }
        assertThrows(IllegalArgumentException::class.java) { AslAvatarSignsV2.apply(words, letters, letterClips.drop(1), wordClips) }
        assertThrows(IllegalArgumentException::class.java) {
            AslAvatarSignsV2.apply(words.filter { it.id != "where" }, letters, letterClips, wordClips)
        }
    }

    /** The WHAT / WHERE report: the v1 tables map each question word to its own action (no swap in the tables). */
    @Test fun residentQuestionWordsMapToTheirOwnActions() {
        val resident = JsonParser.parseString(String(Files.readAllBytes(v1Root.resolve(AslResidentAvatarBundle.MANIFEST)))).asJsonObject
        val byId = resident.getAsJsonArray("animations").associate { it.asJsonObject.get("id").asString to it.asJsonObject }
        for (id in AslAvatarSignsV2.QUESTION_WORDS) {
            val e = byId.getValue(id)
            assertEquals(id, "SIGN_${id.uppercase()}", e.get("animationName").asString)
            assertEquals(id, "asl_animations/original_words_v1/$id.glb", e.get("sourceAsset").asString)
        }
    }

    /** The locally built v2 pack (git-ignored): manifest matches the GLB bytes and the v1 source. */
    @Test fun builtPackMatchesManifest() {
        val manifestPath = v2Root.resolve(AslAvatarSignsV2.MANIFEST)
        assumeTrue("v2 pack not built", Files.exists(manifestPath))
        val m = JsonParser.parseString(String(Files.readAllBytes(manifestPath))).asJsonObject
        assertEquals(AslAvatarSignsV2.PATH, m.get("asset").asString)
        assertEquals(AslAvatarSignsV2.STATUS, m.get("status").asString)
        assertEquals(AslFingerspellingBundle.SHA256, m.get("sourceSha256").asString)
        val digest = MessageDigest.getInstance("SHA-256")
        Files.newInputStream(v2Root.resolve(AslAvatarSignsV2.PATH)).use { input ->
            val buffer = ByteArray(1 shl 16)
            while (true) { val n = input.read(buffer); if (n < 0) break; digest.update(buffer, 0, n) }
        }
        assertEquals(m.get("sha256").asString, digest.digest().joinToString("") { "%02x".format(it) })
        val clips = { key: String, id: String -> m.getAsJsonArray(key).map { val e = it.asJsonObject
            AslAvatarSignsV2.Clip(e.get(id).asString, e.get("animationName").asString, e.get("durationMs").asLong,
                e.get("fallbackAnimationName").asString) } }
        val (_, alphabet) = AslAvatarSignsV2.apply(words, letters, clips("letters", "letter"), clips("words", "id"))
        assertEquals(26, alphabet.size)
    }
}

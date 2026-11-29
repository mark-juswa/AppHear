package com.example.apphear

import com.example.apphear.domain.texttoasl.*
import com.google.gson.JsonParser
import java.nio.file.Files
import java.nio.file.Path
import org.junit.Assert.*
import org.junit.Assume.assumeTrue
import org.junit.Test

/** Additional signers: the Original's catalog moves to the signer's GLB by animation name; nothing else changes. */
class AslSignersTest {
    private val v1Root = Path.of("src/aslOriginalWords/assets")
    private val registry = JsonParser.parseString(String(Files.readAllBytes(v1Root.resolve(AslFingerspellingBundle.MANIFEST)))).asJsonObject
    private val letters = AslFingerspellingBundle.letters(registry.getAsJsonArray("letters").map {
        val e = it.asJsonObject
        AslFingerspellingBundle.Letter(e.get("letter").asString.single(), e.get("animationName").asString, e.get("durationMs").asLong)
    })
    private fun word(id: String, anim: String = "SIGN_${id.uppercase()}", type: AslAnimationAsset.Type = AslAnimationAsset.Type.WORD) =
        AslAnimationAsset(id, id, AslFingerspellingBundle.PATH, type, listOf(id),
            AslAnimationAsset.Replacement(AslFingerspellingBundle.PATH, anim, 1500),
            SignDictionaryMetadata(avatarProfile = AslSingleAvatarPolicy.profile))
    private val words = listOf("what", "where", "when", "who", "why", "how", "table", "hello", "zebra").map { word(it) } +
        word("idle", "SIGN_HELLO", AslAnimationAsset.Type.POSE).copy(aliases = listOf("idle"), neutralFrameSeconds = 0.0)
    private val v2 = AslAvatarSignsV2.apply(words, letters,
        ('a'..'z').map { AslAvatarSignsV2.Clip("$it", "SIGN_LETTER_${it.uppercaseChar()}_V2", 900, "SIGN_LETTER_${it.uppercaseChar()}_WOLF3D_PREVIEW") },
        AslAvatarSignsV2.QUESTION_WORDS.map { AslAvatarSignsV2.Clip(it, "SIGN_${it.uppercase()}_V2", 2000, "SIGN_${it.uppercase()}") })
    private val signer = AslSigner.ROCKETBOX_M
    private val clips = ('A'..'Z').map { AslSigners.Clip("SIGN_LETTER_${it}_V2", 1000) } +
        listOf("SIGN_TABLE", "SIGN_HELLO", "SIGN_WHAT_V2", "SIGN_RELAXED_NEUTRAL").map { AslSigners.Clip(it, 1800) }

    @Test fun clipsMoveToTheSignerAndMissingSignsAreSpelledBySameSigner() {
        val (assets, alphabet) = AslSigners.apply(signer, v2.first, v2.second, clips)
        val catalog = AslAnimationCatalog.fromAssets(assets, alphabet)
        val plan = AslTranslationPlanner(catalog).plan("table what zebra")
        // zebra and where are not in the signer's set: dropped from the catalog, so zebra is fingerspelled
        assertNull(catalog.findByAlias("zebra"))
        assertNull(catalog.findByAlias("where"))
        assertEquals(listOf("SIGN_TABLE", "SIGN_WHAT_V2") + "ZEBRA".map { "SIGN_LETTER_${it}_V2" },
            plan.queue.map { it.replacement?.animationName })
        assertTrue(plan.queue.all { it.assetPath == signer.glbPath })
        assertTrue(plan.queue.all { it.replacement?.fallbackAssetPath == null })   // never back to the Original mid-sentence
        assertEquals(1800L, assets.single { it.id == "table" }.replacement?.durationMs)
        assertEquals(signer.glbPath, catalog.findByAlias("idle")?.assetPath)
        assertTrue(assets.all { it.metadata.avatarProfile == AslSingleAvatarPolicy.profile })
    }

    @Test fun theOriginalCatalogIsNotTouched() {
        val before = v2.first.toList()
        AslSigners.apply(signer, v2.first, v2.second, clips)
        assertEquals(before, v2.first)
        assertTrue(v2.first.all { it.assetPath == AslAvatarSignsV2.PATH })
    }

    @Test fun incompleteSignersAreRejected() {
        assertThrows(IllegalArgumentException::class.java) {   // a letter missing
            AslSigners.apply(signer, v2.first, v2.second, clips.filter { it.animationName != "SIGN_LETTER_Q_V2" })
        }
        assertThrows(IllegalArgumentException::class.java) {   // no idle pose (HELLO)
            AslSigners.apply(signer, v2.first, v2.second, clips.filter { it.animationName != "SIGN_HELLO" })
        }
        assertThrows(IllegalArgumentException::class.java) {   // implausible duration
            AslSigners.apply(signer, v2.first, v2.second, clips + AslSigners.Clip("SIGN_X", 50))
        }
        assertThrows(IllegalArgumentException::class.java) { AslSigners.apply(AslSigner.ORIGINAL, v2.first, v2.second, clips) }
    }

    @Test fun theOriginalIsTheDefault() {
        assertEquals(AslSigner.ORIGINAL, AslSigner.resolve("rb_m", enabled = false))
        assertEquals(AslSigner.ORIGINAL, AslSigner.resolve(null, enabled = true))
        assertEquals(AslSigner.ORIGINAL, AslSigner.resolve("someone", enabled = true))
        assertEquals(AslSigner.ROCKETBOX_M, AslSigner.resolve("rb_m", enabled = true))
    }

    /** The built signer manifest (git-ignored, present after library.py glb) is complete enough for the app. */
    @Test fun builtSignerManifestIsUsable() {
        val manifest = Path.of("src/avatarSigners/assets").resolve(signer.manifestPath)
        assumeTrue(Files.exists(manifest))
        val root = JsonParser.parseString(String(Files.readAllBytes(manifest))).asJsonObject
        assertEquals(AslSigners.STATUS, root.get("status").asString)
        assertEquals(signer.glbPath, root.get("asset").asString)
        val names = root.getAsJsonArray("clips").map { it.asJsonObject.get("animationName").asString }
        assertEquals(names.size, names.toSet().size)
        assertTrue(('A'..'Z').all { c -> names.any { it.startsWith("SIGN_LETTER_${c}_") } })
        assertTrue(Files.exists(Path.of("src/avatarSigners/assets").resolve(signer.glbPath)))
    }
}

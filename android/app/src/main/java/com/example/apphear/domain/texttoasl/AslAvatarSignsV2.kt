package com.example.apphear.domain.texttoasl

/**
 * Avatar signs v2 (flag `avatarSignsV2`): re-authored A-Z and WHAT / WHERE / WHEN / WHO / WHY / HOW on the
 * resident avatar. The v2 GLB is the v1 fingerspelling GLB plus 32 new `*_V2` actions (every v1 action is kept), so
 * every catalog asset moves to it and only the letters and the six question words change their action.
 * Built by tools/avatar_signs_v2/build.py (git-ignored output). Any mismatch keeps the v1 catalog.
 */
object AslAvatarSignsV2 {
    const val PATH = "asl_animations/original_words_v1/fingerspelling-avatar-v2.glb"
    const val MANIFEST = "asl_animations/original_words_v1/fingerspelling-avatar-v2.json"
    const val STATUS = "UNREVIEWED_AUTHORED_V2"
    val QUESTION_WORDS = setOf("what", "where", "when", "who", "why", "how")

    /** One manifest entry: [key] is the letter ("a".."z") or the word id. */
    data class Clip(val key: String, val animationName: String, val durationMs: Long, val fallbackAnimationName: String)

    fun warmUpPath(enabled: Boolean): String = if (enabled) PATH else AslFingerspellingBundle.PATH

    fun apply(
        assets: List<AslAnimationAsset>,
        letters: Map<Char, AslAnimationAsset>,
        letterClips: List<Clip>,
        wordClips: List<Clip>,
    ): Pair<List<AslAnimationAsset>, Map<Char, AslAnimationAsset>> {
        require(letterClips.map { it.key }.toSet() == ('a'..'z').map { it.toString() }.toSet() && letterClips.size == 26)
        require(wordClips.map { it.key }.toSet() == QUESTION_WORDS && wordClips.size == QUESTION_WORDS.size)
        (letterClips + wordClips).forEach {
            require(it.animationName.endsWith("_V2") && it.durationMs in 300..6_000) { "Invalid v2 clip ${it.key}" }
        }
        val byLetter = letterClips.associateBy { it.key.single() }
        val newLetters = letters.mapValues { (c, asset) ->
            val clip = byLetter.getValue(c)
            val replacement = requireNotNull(asset.replacement)
            require(asset.assetPath == AslFingerspellingBundle.PATH && replacement.animationName == clip.fallbackAnimationName)
            asset.copy(assetPath = PATH, replacement = replacement.copy(animationName = clip.animationName,
                durationMs = clip.durationMs), metadata = asset.metadata.copy(
                source = "AppHear avatar signs v2 (2026-11-25): authored from per-letter joint specs on the resident rig",
                license = "Motion authored for AppHear; avatar model provenance as v1",
                usageNotes = "Unreviewed authored alphabet clip; not a lexical sign"))
        }
        val byWord = wordClips.associateBy { it.key }
        var swapped = 0
        val newAssets = assets.map { asset ->
            if (asset.assetPath != AslFingerspellingBundle.PATH) return@map asset
            val clip = byWord[asset.id]
            val replacement = asset.replacement
            if (clip == null || replacement == null || replacement.animationName != clip.fallbackAnimationName) {
                asset.copy(assetPath = PATH)
            } else {
                swapped++
                asset.copy(assetPath = PATH, replacement = replacement.copy(animationName = clip.animationName,
                    durationMs = clip.durationMs), metadata = asset.metadata.copy(
                    source = "AppHear avatar signs v2 (2026-11-25): authored from Lifeprint descriptions",
                    usageNotes = "Unreviewed authored question sign with WH-question brows"))
            }
        }
        require(swapped == QUESTION_WORDS.size) { "Question words not found: $swapped" }
        return newAssets to newLetters
    }
}

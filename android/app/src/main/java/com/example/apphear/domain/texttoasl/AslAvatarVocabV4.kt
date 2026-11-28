package com.example.apphear.domain.texttoasl

/**
 * Avatar vocabulary v4 (flag `avatarVocabV4`, needs `avatarWordsV3`): English words that ASL signs with an existing
 * sign (synonyms), aliases that were wrong (removed), and new authored signs (`SIGN_<ID>_V4` actions in the v2 GLB,
 * listed in its manifest's `wordsV4`). Text rules are in [AslGlossRules] (docs/avatar-vocab-v4.md). Any mismatch
 * rejects the whole overlay; the caller keeps the v3 catalog.
 */
object AslAvatarVocabV4 {
    const val MANIFEST = "asl_animations/original_words_v1/vocab-v4.json"
    const val STATUS = "UNREVIEWED_V4"

    data class AliasChange(val signId: String, val english: List<String>, val reference: String)

    /** A new authored sign in the v2 GLB. */
    data class Word(
        val id: String, val english: List<String>, val gloss: List<String>, val animationName: String,
        val durationMs: Long, val reference: String, val meaning: String,
    )

    fun asset(word: Word): AslAnimationAsset {
        require(word.id.matches(Regex("[a-z][a-z0-9_]*")) && word.animationName == "SIGN_${word.id.uppercase(java.util.Locale.US)}_V4")
        require(word.durationMs in 300..8_000 && word.english.isNotEmpty() && word.gloss.isNotEmpty())
        require(word.reference.startsWith("https://") && word.meaning.isNotBlank())
        return AslAnimationAsset(word.id, word.english.first(), AslAvatarSignsV2.PATH, AslAnimationAsset.Type.WORD,
            word.english, AslAnimationAsset.Replacement(null, word.animationName, word.durationMs),
            SignDictionaryMetadata(avatarProfile = AslSingleAvatarPolicy.profile, gloss = word.gloss,
                meaning = word.meaning, references = listOf(word.reference), category = "Everyday communication",
                source = "AppHear avatar vocabulary v4: authored from the reference description on the resident rig",
                license = "Motion authored for AppHear; reference link only, no reference media copied",
                usageNotes = "Unreviewed authored sign (v4); not validated ASL translation",
                status = SignDictionaryMetadata.Status.MAPPED))
    }

    fun apply(
        assets: List<AslAnimationAsset>,
        synonyms: List<AliasChange>,
        removed: List<AliasChange>,
        words: List<Word> = emptyList(),
    ): List<AslAnimationAsset> {
        val normalizer = AslTextNormalizer()
        val ids = assets.map { it.id }.toSet()
        for (change in synonyms + removed) {
            require(change.signId in ids) { "Unknown sign ${change.signId}" }
            require(change.reference.startsWith("https://")) { "Reference required for ${change.signId}" }
            require(change.english.isNotEmpty() && change.english.all { normalizer.normalizeSequence(it).isNotBlank() })
        }
        val add = synonyms.groupBy { it.signId }.mapValues { (_, c) -> c.flatMap { it.english }.map(normalizer::normalizeSequence) }
        val drop = removed.groupBy { it.signId }.mapValues { (_, c) -> c.flatMap { it.english }.map(normalizer::normalizeSequence).toSet() }
        val withAliases = assets.map { asset ->
            val gone = drop[asset.id].orEmpty()
            val current = asset.aliases.map(normalizer::normalizeSequence)
            require(gone.all { it in current }) { "Alias to remove not found on ${asset.id}" }
            val extra = add[asset.id].orEmpty()
            if (gone.isEmpty() && extra.isEmpty()) return@map asset
            require(asset.type == AslAnimationAsset.Type.WORD || asset.type == AslAnimationAsset.Type.PHRASE)
            val kept = asset.aliases.filter { normalizer.normalizeSequence(it) !in gone }
            require(kept.isNotEmpty()) { "Every alias removed from ${asset.id}" }
            asset.copy(aliases = (kept + extra).distinct())
        }
        require(words.map { it.id }.distinct().size == words.size && words.none { it.id in ids }) { "Duplicate v4 sign" }
        val added = words.map(::asset)
        require(added.all(AslSingleAvatarPolicy::permits))
        val result = withAliases + added
        // The planner refuses ambiguous aliases; check here so a bad file is rejected at load, not at play.
        val owner = mutableMapOf<String, String>()
        for (asset in result) if (asset.type != AslAnimationAsset.Type.POSE) for (alias in asset.aliases) {
            val key = normalizer.normalizeSequence(alias)
            require(owner.put(key, asset.id).let { it == null || it == asset.id }) { "Alias '$key' on two signs" }
        }
        AslAnimationCatalog.fromAssets(result)
        return result
    }
}

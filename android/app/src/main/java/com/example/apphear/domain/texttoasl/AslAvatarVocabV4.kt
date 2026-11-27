package com.example.apphear.domain.texttoasl

/**
 * Avatar vocabulary v4 (flag `avatarVocabV4`, needs `avatarWordsV3`): English words that ASL signs with an existing
 * sign (synonyms) and aliases that were wrong (removed). Text rules are in [AslGlossRules]. New authored signs and
 * phrases arrive in later phases (docs/avatar-vocab-v4.md). Any mismatch rejects the whole overlay; the caller keeps
 * the v3 catalog.
 */
object AslAvatarVocabV4 {
    const val MANIFEST = "asl_animations/original_words_v1/vocab-v4.json"
    const val STATUS = "UNREVIEWED_V4"

    data class AliasChange(val signId: String, val english: List<String>, val reference: String)

    fun apply(
        assets: List<AslAnimationAsset>,
        synonyms: List<AliasChange>,
        removed: List<AliasChange>,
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
        val result = assets.map { asset ->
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

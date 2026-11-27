package com.example.apphear.domain.texttoasl

/**
 * Avatar words v3 (flag `avatarWordsV3`, needs `avatarSignsV2`): the audited word clips of the Original character
 * cleaned (smoothed, natural elbow and wrist, hinge fingers, no capture idle, hands kept out of the body) or
 * re-authored where the capture was not the sign, plus fixed v2 letters / question signs. All `*_V3` actions live
 * in the same v2 GLB; each fix names the action it replaces, so anything that does not match keeps its clip.
 * Built by tools/avatar_signs_v2/build.py --words (docs/avatar-words-v3.md).
 */
object AslAvatarWordsV3 {
    data class Fix(val animationName: String, val durationMs: Long, val fallbackAnimationName: String)

    fun apply(
        assets: List<AslAnimationAsset>,
        letters: Map<Char, AslAnimationAsset>,
        fixes: List<Fix>,
    ): Pair<List<AslAnimationAsset>, Map<Char, AslAnimationAsset>> {
        fixes.forEach {
            require(it.animationName.endsWith("_V3") && it.durationMs in 300..8_000) { "Invalid v3 clip ${it.animationName}" }
        }
        val byOld = fixes.associateBy { it.fallbackAnimationName }
        require(byOld.size == fixes.size) { "Duplicate v3 fallback" }
        fun swap(asset: AslAnimationAsset): AslAnimationAsset {
            val replacement = asset.replacement ?: return asset
            if (asset.assetPath != AslAvatarSignsV2.PATH) return asset
            val fix = byOld[replacement.animationName] ?: return asset
            return asset.copy(replacement = replacement.copy(animationName = fix.animationName, durationMs = fix.durationMs),
                metadata = asset.metadata.copy(usageNotes = "AppHear avatar words v3 (2026-11-27): audited clip, fixed"))
        }
        return assets.map(::swap) to letters.mapValues { (_, asset) -> swap(asset) }
    }
}

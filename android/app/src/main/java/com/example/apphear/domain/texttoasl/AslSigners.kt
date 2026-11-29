package com.example.apphear.domain.texttoasl

/**
 * Additional Text-to-ASL signers (flag `avatarSigners`, docs/avatar-second-signer-pilot.md). The Original signer
 * stays the default and is never changed; another signer is an extra choice in Settings.
 *
 * A signer's GLB carries the Original's clips under the same animation names, re-solved for that body by
 * tools/avatar_second_signer/library.py, and lists in its manifest only the clips that passed the quality gate on
 * it. [AslSigners.apply] moves every asset of the Original's v2 GLB to the signer's GLB when the signer has that
 * clip, and drops it otherwise, so the planner fingerspells it with the same signer (never a mid-sentence switch
 * back to the Original: signer assets have no fallback). All 26 letters and the idle pose (the HELLO clip's first
 * frame, as on the Original) are required.
 */
enum class AslSigner(val preferenceValue: String) {
    ORIGINAL("original"),
    ROCKETBOX_M("rb_m");

    val glbPath: String get() = "$DIR/$preferenceValue/signer-$preferenceValue.glb"
    val manifestPath: String get() = "$DIR/$preferenceValue/signer-$preferenceValue.json"

    companion object {
        const val DIR = "asl_animations/signers"

        /** The Original whenever the feature is off or nothing (or something unknown) was saved. */
        fun resolve(saved: String?, enabled: Boolean): AslSigner =
            if (!enabled) ORIGINAL else entries.firstOrNull { it.preferenceValue == saved } ?: ORIGINAL
    }
}

object AslSigners {
    const val STATUS = "UNREVIEWED_SECOND_SIGNER"

    data class Clip(val animationName: String, val durationMs: Long)

    fun apply(
        signer: AslSigner,
        assets: List<AslAnimationAsset>,
        letters: Map<Char, AslAnimationAsset>,
        clips: List<Clip>,
    ): Pair<List<AslAnimationAsset>, Map<Char, AslAnimationAsset>> {
        require(signer != AslSigner.ORIGINAL) { "The Original needs no signer overlay" }
        clips.forEach { require(it.animationName.startsWith("SIGN_") && it.durationMs in 300..8_000) { "Invalid signer clip ${it.animationName}" } }
        val byName = clips.associateBy { it.animationName }
        require(byName.size == clips.size) { "Duplicate signer clip" }

        fun move(asset: AslAnimationAsset): AslAnimationAsset? {
            if (asset.assetPath != AslAvatarSignsV2.PATH) return null
            val replacement = asset.replacement ?: return null
            val clip = byName[replacement.animationName] ?: return null
            return asset.copy(assetPath = signer.glbPath,
                replacement = AslAnimationAsset.Replacement(null, clip.animationName, clip.durationMs),
                metadata = asset.metadata.copy(usageNotes = "AppHear second signer ${signer.preferenceValue}: " +
                    "the Original's clip re-solved for this signer (unreviewed)"))
        }
        val newLetters = letters.mapValues { (c, asset) ->
            requireNotNull(move(asset)) { "Signer ${signer.preferenceValue} lacks letter $c" }
        }
        require(newLetters.size == 26) { "Signer needs all 26 letters" }
        val newAssets = assets.mapNotNull(::move)
        require(newAssets.any { it.id == "idle" }) { "Signer idle pose missing" }
        return newAssets to newLetters
    }
}

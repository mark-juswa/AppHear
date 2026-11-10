package com.example.apphear.domain.texttoasl

/** Retargeted preview clips, not reviewed ASL lexical signs. All share the resident human. */
object AslFingerspellingBundle {
    const val PATH = "asl_animations/original_words_v1/fingerspelling-avatar.glb"
    const val MANIFEST = "asl_animations/original_words_v1/fingerspelling-avatar.json"
    // Classmate's improved GLB (branch Apphear-latest-Nov10, 2026-11-10): same rig, mesh and animation
    // names; 103 clips have better hand/arm motion and 42 of them run longer ([withDurations]).
    const val SHA256 = "3601797dc5324851cf10d79290b4499f8d14fd8b200d8144c5f338530d52773c"
    /** Animations in this GLB (the improved GLB also holds actions the app does not list yet). */
    const val ACTION_COUNT = 863
    data class Letter(val character: Char, val animationName: String, val durationMs: Long)

    /**
     * The manifest's `durationOverridesMs`: the real length of clips in this GLB that changed with the
     * improved motion. Applied to every asset played from this GLB, so a longer clip is not cut off by
     * the playback timeout (duration + 2 s). Names no asset uses are ignored.
     */
    fun withDurations(assets: List<AslAnimationAsset>, overrides: Map<String, Long>): List<AslAnimationAsset> {
        require(overrides.values.all { it in 100..60_000 }) { "Invalid animation duration" }
        return assets.map { asset ->
            val replacement = asset.replacement
            val duration = replacement?.animationName?.let(overrides::get)
            if (replacement == null || duration == null || asset.assetPath != PATH) asset
            else asset.copy(replacement = replacement.copy(durationMs = duration))
        }
    }

    fun letters(entries: List<Letter>): Map<Char, AslAnimationAsset> {
        require(entries.size == 26 && entries.map { it.character }.toSet() == ('a'..'z').toSet())
        return entries.associate { e ->
            require(e.animationName == "SIGN_LETTER_${e.character.uppercaseChar()}_WOLF3D_PREVIEW")
            require(e.durationMs in 500..10_000)
            e.character to AslAnimationAsset("letter_${e.character}", "Letter ${e.character.uppercaseChar()}",
                PATH, AslAnimationAsset.Type.LETTER, emptyList(),
                AslAnimationAsset.Replacement(null, e.animationName, e.durationMs),
                SignDictionaryMetadata(avatarProfile = AslSingleAvatarPolicy.profile,
                    category = "Fingerspelling", source = "Existing AppHear FemaleASL alphabet; offline anatomical-frame retargeting",
                    license = "Existing motion provenance unresolved; no new redistribution rights asserted",
                    usageNotes = "Unreviewed retargeted alphabet preview; not a lexical sign",
                    references = listOf("https://www.lifeprint.com/asl101/fingerspelling/fingerspelling.htm")))
        }
    }
}

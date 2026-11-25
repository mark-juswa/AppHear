# Avatar signs v2 (A–Z + WHAT/WHERE/WHEN/WHO/WHY/HOW): findings

Working notes for the 2026-11-25 avatar animation pass (branch `claude/avatar-fingerspell-questions-78e6bc`,
base `claude/fingerspell-fixes` 552570ce).

## Latest state (checked 2026-11-25)

- Git: no avatar commit after 2026-11-23 on any local branch; 552570ce is fingerspelling recognition only.
- F: worktrees: no uncommitted avatar/GLB work (only an unrelated `asl_animations/manifest.json` edit in
  `apphear-audit-2f2723`).
- Claude session transcripts: no avatar-animation session for 2026-11-24/25.
- `I:\AppHear-Teach` (2026-11-24): fingerspelling teaching notes, no avatar assets.
- `I:\APPHEAR CLAUDE TO CODEX CONTINUATION\apphear-latest` (branch `codex/improve-asl-avatar`, uncommitted,
  docs dated 2026-11-18): a separate Codex rebuild of the same 32 clips. **The user said not to touch this
  folder**; it was read only briefly and nothing from it is used here.
- No Blender on this PC (only Unity on D:). Authoring is done in Python/numpy directly on the GLB.

## Active avatar path (Live Lab build flags)

- Build flags: `aslAssetPilot, aslSharedCharacter, aslMoreWords, aslCharacterSelection, aslNewIdle,
  aslAlphabetFallback, aslOriginalWords` (all set by `I:\AppHear-TwoDevice\build-lab.ps1`).
- Loader `AndroidAssetAslCatalogLoader`: ORIGINAL_HUMAN profile + alphabet fallback → **every** word and letter
  plays from `aslOriginalWords/.../original_words_v1/fingerspelling-avatar.glb` (88 MB, 863 actions, SHA pinned in
  `AslFingerspellingBundle`). Letters: `fingerspelling-avatar.json` `letters[]` → `SIGN_LETTER_X_WOLF3D_PREVIEW`.
  Words: `resident-avatar.json` → `SIGN_<WORD>` (WHAT→`SIGN_WHAT`, WHERE→`SIGN_WHERE`, ...), path rewritten to the
  fingerspelling GLB. Clip clocks from `durationOverridesMs`.
- The NEW_HUMAN path uses `aslAlphabet/vnext/shared-alphabet.glb` (a different character); not in scope.
- `main/assets/asl_animations/*.glb` = the frozen legacy catalog (fallback when the pilot is off).
- Player: `aslPilot/assets/pilot_player.js` (model-viewer 4.3.1). Letters: 0.12 s crossfade from the previous
  clip's held end; words: hard cut (no fade); relaxed neutral (`SIGN_RELAXED_NEUTRAL`) after the phrase.
- Web receiver: `tools/two_device/build_receiver_pack.py` packs resident + the fingerspelling GLB's manifest
  clips into one GLB keyed `<source file>#<animation>`; `web/receiver/avatar.js` plays those names.
- Rig: Ready Player Me `Wolf3D_Avatar`, 69 nodes (Mixamo names), ARKit morphs incl. `browDownLeft/Right`,
  `browInnerUp` (wh-question brows possible). Old clips animate only rotations of the right arm + fingers.

## References (Lifeprint, fetched 2026-11-25)

- WHAT: two relaxed 5-hands, move slightly forward and to the sides; WH-question face, head forward.
- WHERE: one 1-hand (index), pivot side to side a couple of times from wrist/elbow (not the finger); brows down.
- WHEN: left index up (palm right); right index circles clockwise around it, ends tip to tip; wrist movement.
- WHO: L-hand, thumb tip on chin, index bends twice; brows down.
- WHY: fingers at forehead, move forward and down changing to Y, palm facing signer.
- HOW: two curved hands, palms down/back, knuckles (backs of fingers) together, roll forward to palms up.

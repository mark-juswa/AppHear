# Avatar signs v2: A–Z and WHAT / WHERE / WHEN / WHO / WHY / HOW (2026-11-25)

Branch `claude/avatar-fingerspell-questions-78e6bc` (from `claude/fingerspell-fixes` 552570ce). Flag
`-PavatarSignsV2=true` (debug only; needs `aslOriginalWords` + `aslAlphabetFallback`, which the Live Lab build sets).
Flag off = the v1 clips, unchanged. Research notes: [avatar-signs-v2-findings.md](avatar-signs-v2-findings.md).

## What changed

- 32 new actions authored on the resident avatar (same rig, mesh, bone names): `SIGN_LETTER_A_V2` … `SIGN_LETTER_Z_V2`,
  `SIGN_WHAT_V2` … `SIGN_HOW_V2`. They are appended to a copy of the v1 GLB
  (`fingerspelling-avatar-v2.glb`), so every v1 action stays inside it as the fallback.
- Letters: explicit per-letter specs (`tools/avatar_signs_v2/letters.py`): finger MCP/PIP/DIP flexion and spread,
  thumb tip targets solved by IK on the hand, palm/finger direction, and a two-bone arm IK that places the wrist
  in front of the right shoulder (the v1 clips held most letters at the chest midline and moved mostly fingers).
  Wrist twist is shared with the forearm (less candy-wrap). Each letter: arm already at the spelling place, the
  handshape settles in 0.18 s, then a steady hold (0.9 s). G/H point across with the palm in; P/Q point down with a
  forward forearm; C/O/X turn the palm to the side.
- J: the little finger drops ~9 cm and hooks while the palm turns toward the signer (1.5 s). Z: the index draws a
  10 × 9 cm Z as the signer sees it (1.75 s). Paths checked from the exported GLB:
  [j-z-paths.png](avatar-signs-v2/j-z-paths.png).
- Questions (Lifeprint): WHAT two relaxed 5-hands palms up, forward and out with a small shake, slight shrug;
  WHERE index up, pivots twice from wrist/elbow; WHEN left index up, right index circles clockwise above it and
  lands tip to tip; WHO L-hand, thumb on the chin, index bends twice; WHY fingertips at the forehead, forward and
  down into Y with the palm in; HOW curved hands back to back, roll forward to palms-up cups. All six add the
  WH-question face (ARKit morphs `browDownLeft/Right` 0.75, light squint and lip press) and a slight head-forward
  tilt; they start and end in the relaxed neutral pose.
- Player (`pilot_player.js`, only when the app sends `entryFade`, i.e. flag on): a 0.3 s blend when the phrase
  moves between a word and a letter, so the arm rises to / leaves the spelling place instead of snapping.
- Web receiver: `build_receiver_pack.py --signs-v2=<dir>` adds the 32 clips (with the face morph channel) and
  aliases every v1 clip under the v2 file name; `avatar.js` uses the pack's `entryFadeS` the same way.

## WHAT / WHERE report

Not a mapping or file-name bug: `resident-avatar.json` maps `what → SIGN_WHAT (what.glb)` and
`where → SIGN_WHERE (where.glb)` (pinned by `AslAvatarSignsV2Test.residentQuestionWordsMapToTheirOwnActions`).
The v1 `SIGN_WHAT` **content** is wrong: one raised right hand forming a V / bent hand that closes into a fist
(the left hand never moves), which reads like a raised-finger sign next to WHERE's raised index
([old-what-where.jpg](avatar-signs-v2/old-what-where.jpg)). WHAT v2 is the two-handed palms-up sign.

## Previews

Rendered headless from the built GLB (own skinning + rasterizer, `tools/avatar_signs_v2/render.py`, no Blender on
this PC): [letters front/side](avatar-signs-v2/letters-front-side.jpg),
[questions front/side](avatar-signs-v2/questions-front-side.jpg),
[old vs new letters](avatar-signs-v2/letters-old-vs-new.jpg). Interactive check in the real player (model-viewer
4.3.1): `python -I tools/avatar_signs_v2/serve.py <build dir>` then
`http://127.0.0.1:8765/tools/avatar_signs_v2/review.html?glb=/out/preview.glb`.

## Build

```
python -I tools/avatar_signs_v2/build.py android/app/src/avatarSignsV2/assets/asl_animations/original_words_v1
python -I tools/two_device/build_receiver_pack.py android/app/src/aslOriginalWords/assets/asl_animations/original_words_v1 web/receiver/pack --signs-v2=android/app/src/avatarSignsV2/assets/asl_animations/original_words_v1
```

The GLB build is deterministic (same bytes every run; SHA in the manifest is checked by the app). Output is
git-ignored (86 MB; avatar provenance as v1); copies: `I:\AppHear-AvatarSignsV2\pack` and `\receiver-pack`.
APK build: `I:\AppHear-AvatarSignsV2\build-lab.ps1 -Private` with `I:\AppHear-AvatarSignsV2\flags.txt`
(= `I:\AppHear-TwoDevice\flags-combined.txt` + `-PfingerspellFixes=true -PavatarSignsV2=true`).

## Integration

`AndroidAssetAslCatalogLoader` (ORIGINAL_HUMAN + alphabet fallback path) builds the v1 catalog as before, then
`loadSignsV2`: manifest schema/status/source SHA, the GLB's SHA (cached digest), and
`AslAvatarSignsV2.apply` (26 letters and the 6 question words must match their v1 action names, else rejected).
Any failure logs `Avatar signs v2 rejected` and keeps the v1 catalog. The warm-up preloads the v2 GLB when the
flag is on (one resident model, no switching between words and letters). Text-to-ASL, SIGN IT / reply avatar and
the two-device sign plan share this catalog.

## Status / limits

- Unreviewed: authored from written references, not checked by a fluent signer. Fingerspelling is isolated clips
  (no coarticulation, no double-letter bounce yet).
- Hands on this rig are large relative to the arms (wrist-to-fingertip ~20 cm); contact points (WHO chin,
  WHY forehead, WHEN tips) come from the mesh but may graze slightly; no collision solving.

## Verification (2026-11-25)

- Unit tests (Live Lab flags + `-PfingerspellFixes -PavatarSignsV2`): 537 run, 529 passed, 1 skipped, 7 failed =
  the 7 known avatar-GLB tests (OutOfMemoryError parsing the 22 MB GLB JSON), same as every Live Lab branch.
  `AslAvatarSignsV2Test` 4/4 (text in -> v2 clip out for the 6 questions and Q/Z, fallback-name mismatch rejected,
  question-word tables, built pack SHA). Note: this worktree's checkout had written 32 `-text` assets with CRLF
  (e.g. `asl_animations/manifest.json`, which failed `OriginalWordBatchTest`); restored to the exact index bytes.
- v2 GLB: 895 actions = 863 v1 actions byte-identical + 32 new; nodes, skin and mesh unchanged; build deterministic.
- Receiver: pack with `--signs-v2` (13.4 MB, 388 clips) loaded by the real `avatar.js` in a browser; all 32 v2 clips
  present; a WHAT, WHERE, Q, Z, HELLO plan played to the end.
- APK: `I:\AppHear-AvatarSignsV2pkspphear-livelab-avatarv2-private-v1.apk` (1.03 GB, private keys: stays on I:
  and the phone). Contains the v2 GLB (SHA matches its manifest) and the v1 GLB. Installed over the Live Lab on the
  Redmi (USB) at 22:07; it starts without a crash. The phone had the 11-15 combined build before, so rollback:
  `I:\AppHear-TwoDevicepkspphear-livelab-combined-private-v1.apk`.
- Phone check still needed: type `What where when who why how QZ` in Text-to-ASL (and a reply via SIGN IT), watch
  the letters beside the shoulder, J/Z paths, the word<->letter blend, and the brows on the questions.

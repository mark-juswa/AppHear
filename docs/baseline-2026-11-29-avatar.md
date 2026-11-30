# Baseline 2026-11-29: 3D signers + vocabulary v4 (approved)

The recovery point for all further avatar / Text-to-ASL work. The user approved phases 4-7 on both signers on
2026-11-29. Git: branch `baseline/avatar-v4-2026-11-29` and tag `avatar-baseline-2026-11-29` (the commit that adds
this file; the working branch `claude/avatar-vocab-expansion-4e76d4` continues from it).

## Update 2026-11-30 (branch moved forward; tag unchanged)

The branch `baseline/avatar-v4-2026-11-29` now also holds two finished pieces of work (user OK 2026-11-30). The tag
`avatar-baseline-2026-11-29` stays on the original snapshot (47cc46fd) for restores. Start new work from the branch.

| Work | What | Record |
|---|---|---|
| Vocabulary v4 STAND fix (`claude/v4-stand-alias-fix`, dd8bc927) | The 2026-11-29 snapshot rejected all of v4 on the phone (alias "stand" on both the idle pose and STAND) and fell back to v3. `AslAvatarVocabV4.apply` now hands a pose-only form to a v4 sign; `vocab_v4.py aliases` audits every v4 form (0 conflicts). Verified on the phone: MEETING, STAND, a yes/no question copy on both signers | `docs/avatar-lessons-learned.md`; `AslVocabV4PoseAliasTest`, `AslVocabV4DeviceInstrumentedTest` |
| Settings tidy-up + login / sign-up (`claude/settings-auth-5e8484`, 49634a31) | Grouped Profile settings (`-PsettingsV2=true`); Supabase login / register restored (`-PprofileAccounts=true`, needs the keyed build) | `docs/settings-auth-2026-11-29.md` |

Build flags now: the Live Lab set (`I:/AppHear-AvatarSignsV2/flags.txt`) + `-PavatarWordsV3=true -PavatarVocabV4=true
-PavatarSigners=true -PsettingsV2=true -PprofileAccounts=true`; keys from the git-ignored `android/gradle.properties`
(copy of the main checkout's) with the build script's `-Private`. Unit tests with all flags on: 567 run, 0 failed,
1 skipped (`SignSegmenterParityTest`). Keyed APK: `I:/AppHear-StandAliasFix/apks/apphear-livelab-baseline-20261130-private.apk`
(stays on I: and the user's phone).

Not verified yet: a live login on the phone; the on-device Gemini / backup LLM / ElevenLabs / Supabase check; older
instrumented tests `AslAllHandsInstrumentedTest` and `AslCharacterSettingsInstrumentedTest` assert stale catalog sizes
(204 / 231; now 371 / 395 because v4 loads) and fail for that reason only.

## What is in it

| Area | State |
|---|---|
| Original signer | vocabulary v4 phases 0-7 approved; 1200 earlier approved actions byte-identical in every build |
| Second signer | Rocketbox M (MIT), extra choice behind `-PavatarSigners=true`; 383 clips, 21 fingerspelled (refused) |
| Phases | 0 text rules + synonyms; 1 conversation (41); 2 numbers / days / school (42); 3 college (12); 4 feelings / needs (8); 5a directional phrases (5); 5b yes/no-question copies (17); 5c phrase table (10 WH-final questions); 6 everyday / school (8 + ON dropped + 3 synonyms); 7 HandSpeak school words (5) |
| Fixes | HOW forearm spin (both signers); hand-contact gate on the posed clip; synonyms may name v4 signs; per-signer face gain |
| Tests | 560 unit tests, 0 failed, 1 skipped (recognition models provisioned); model-viewer 0 errors / 0 warnings on both signers (phases 4-7) |
| Fingerspelled words | 7.0 % everyday / school, 16.9 % held-out demo (47 % / 54 % before v4) |

## Assets (git-ignored: public repo; on I: only)

| Asset | Path | sha256 (prefix) |
|---|---|---|
| Original, approved v4 base | `I:/AppHear-AvatarVocabV4/approved-p7/fingerspelling-avatar-v2.glb` + `.json` | a2f055e3a544 |
| Rocketbox M signer | `I:/AppHear-SecondSigner/approved-p7/signer-rb_m.glb` + `.json` | 6b6c0d5933cf |
| Frozen clips (npz) | `I:/AppHear-AvatarVocabV4/frozen`, `I:/AppHear-SecondSigner/rb_m/work/lib` | |

Restore into a checkout: copy the Original pair to
`android/app/src/avatarSignsV2/assets/asl_animations/original_words_v1/` and the signer pair to
`android/app/src/avatarSigners/assets/asl_animations/signers/rb_m/`; build with
`-PavatarSignsV2=true -PavatarWordsV3=true -PavatarVocabV4=true -PavatarSigners=true` (flags file
`I:/AppHear-AvatarSignsV2/flags.txt`). `vocab_v4.BASE_GLB` / `BASE_SHA` and the signer tools' defaults point at
approved-p7.

## Recognition (verified 2026-11-29)

The baseline contains the recognition work unchanged: `claude/recognition-live-deploy-4c4232` (AppHear Live words,
Live fingerspelling, hand overlay in V3), `claude/live-lab-combined` and `claude/fingerspell-fixes` @ `552570ce` (hold
lock v2, J / Z anchored) are ancestors, and no recognition file (`live/`, `RecognitionActivity`, fingerspelling engine,
`tools/live`) changed after 552570ce; `build.gradle.kts` only gained the avatar flags. Build flags = the Live Lab set +
`-PfingerspellFixes=true` + the avatar flags (`I:/AppHear-AvatarSignsV2/flags.txt`).

Found and fixed: the models are git-ignored and were never provisioned in this worktree, so every vocabulary APK (phase
0 to p7, incl. the private team APK of 2026-11-28) silently fell back to Candidate01 + V3 fingerspelling, and the 8
skipped unit tests were the recognition parity tests. Provisioned 2026-11-29 (`tools/live/provision_live_assets.py`
+ the V4 candidates from `I:/AppHearDev/worktrees/apphear-v4`): all 228 files of `src/debug/assets` identical to the
`claude/fingerspell-fixes` worktree, 5 parity fixtures identical. `I:/AppHear-AvatarVocabV4/build-lab.ps1` now refuses
to build without the models. A fresh checkout must provision them the same way.
After provisioning: 560 unit tests, 0 failed, 1 skipped (`SignSegmenterParityTest`: its fixture is not provisioned in
the fingerspell-fixes worktree either); the Live / fingerspelling / lexical V4 parity tests run and pass, including
`kotlinFixesEngineMatchesPython` (552570ce). APKs with all 8 recognition models + both signers:
`I:/AppHear-AvatarVocabV4/apks/apphear-livelab-baseline-20261129-nokeys.apk` and `-private.apk` (keys: Gemini,
context assist; stays on I: and the user's phone).

## Rules for work built on it

`docs/avatar-lessons-learned.md` (pipeline, gate, every review's root cause). Approved clips are never rebuilt; each
new sign is built for every signer in one pass and reviewed on both.

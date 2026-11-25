# Live Lab combined branch (start here for new work)

Branch: `claude/live-lab-combined` (created 2026-11-15). It joins every AppHear Live Lab line that existed on
that day plus the two-device conversation. New Live Lab work should start from this branch, not from the
separate lines below.

## What it contains

All the lines start from `claude/recognition-live-deploy-4c4232` (AppHear Live MediaPipe recognizer in V3).
After `a19b9268` (guided demo: School topic back) they split into three, and none contained the others:

| Line | Tip | What it adds |
|---|---|---|
| `claude/school-word-lists` -> `claude/recognition-fixes` | `ed353247` | School word lists (`-PschoolWordLists`), word-asset switch (`-PliveWordAsset`, step 3 not adopted), segmenter lead frame (`-PliveSegLeadFrame`) and pose cadence (`-PlivePoseEvery`), phone trace replay (docs/recognition-review-2026-11-15.md) |
| `claude/recognition-orchestrator-step1` | `44f9cf98` | Turn interpreter: spelled answers stay literal (`-PspelledAutocomplete` off by default), no word swaps in sentence assist (`-PsentenceSwaps`) |
| `claude/fingerspell-accuracy` | `56bdc683` | Live fingerspelling decoder v2 (`-PfingerspellDecoderV2`, rejected, off), precision-first hold rules (`-PfingerspellPrecise`), R/J/Z rules, phone landmark recorder |
| `claude/two-device-qr-6a30a9` | `cbbde283` | Two-device conversation: web receiver with the signing avatar, Supabase relay (`-PremoteConversation -PtwoDeviceConversation -PtwoDeviceReceiverUrl=...`); docs/two-device-communication-plan.md |

The merge conflicts were small, and both sides were kept every time: new flags in `android/app/build.gradle.kts`, two progress
sections in `context/progress-tracker.md`, `.gitignore` entries, and the auto-say line in
`ConversationFlowController` (the Live Lab version with word lists and spelled answers). With `-PliveLab=true`
the app id stays `.livelab`. A two-device build without the Live Lab installs as `.twodevicelab`.

## Build

- Script: `I:\AppHear-TwoDevice\build-lab.ps1 -Private` (outputs on I:, keys from the git-ignored
  `android/gradle.properties`; the APK holds private keys and stays on I: and the user's phone).
- Flags: `I:\AppHear-TwoDevice\flags-combined.txt` = the installed Live Lab flags
  (`I:\AppHear-RecognitionReview\flags.txt`) + `-PliveSegLeadFrame=true -PfingerspellPrecise=true`
  + `-PtwoDeviceConversation=true -PtwoDeviceReceiverUrl=http://<PC address>:8000/`.
- Git-ignored assets the build needs: `android/app/src/debug/assets/live_word_mpn_01/` and
  `live_fingerspell_01/` (licensed-data derived; copy from another Live Lab worktree or provision with
  `tools/live/provision_live_assets.py`), the receiver's `web/receiver/config.js` and the avatar pack
  `web/receiver/pack/` (`python -I tools/two_device/build_receiver_pack.py
  android/app/src/aslOriginalWords/assets/asl_animations/original_words_v1 web/receiver/pack`).
- Large APK on wireless adb: `adb push <apk> /data/local/tmp/x.apk` then `adb shell pm install -r
  /data/local/tmp/x.apk` (the streamed install fails with a blank error when the link drops).
- Receiver for tests: `python -I -m http.server 8000 --bind 0.0.0.0 --directory web/receiver`, with the second
  phone on the same Wi-Fi.

## Status

2026-11-15: unit tests 525/532; the 7 failures are the known avatar GLB tests (OutOfMemoryError
parsing the 22 MB GLB JSON), the same as on every Live Lab branch. APK
`I:\AppHear-TwoDevice\apks\apphear-livelab-combined-private-v1.apk` installed over the Live Lab on the Redmi at
19:11; it starts without a crash. Rollback: `I:\AppHear-RecognitionReview\apks\apphear-livelab-leadframe-private-v2.apk`
(the build installed before). Open items: the two-device phone
test, the lead-frame phone checks (recognition review section 10), the user's check of fingerspelling R/J/Z,
and the decisions on publishing the receiver (public anon key, hosting repo, avatar rights).

## Fingerspelling fixes (2026-11-24, branch `claude/fingerspell-fixes`)

Flag `-PfingerspellFixes=true` (needs `-PfingerspellPrecise=true`; off = the precise rules as before). Two rule
changes, no retraining; evidence and plan: `I:/AppHearLive/work/fingerspell/FIX_PLAN_R_J_T_G_Z.md`,
`fix_eval.py` / `fix_grid.log` / `fix_gate.log`.

- Hold lock v2 (T, R, no repeats): after a letter, the next one may also come when the hand SHAPE changed
  (>= 0.10, 2 still frames) or a different letter wins a stricter vote (0.4 s, >= 70 % sure); a small fast
  movement no longer allows the same letter again (only a real movement or a hand drop does).
- J / Z anchored on the held letter: after any held letter, the first movement (>= 0.5 hand sizes/s within 1 s)
  is classified on a 0.85 s window by the existing motion model (>= 95 % sure); it replaces a held I (J) or D / T
  (Z), otherwise it is added. The speed segmenter no longer decides J / Z.

Settings chosen on VAL signers. Held-out DEV (15 signers, held letters, 12 fps), precise -> fixes: CER 12.1 ->
10.1 %, T 86.9 -> 93.3, R 81.2 -> 86.0, J 68.5 -> 74.0, Z 64.3 -> 76.2, G 84.9 (unchanged), other letters
91.4 -> 91.8 (P -2.2, X -5.3 = 1 of 19), extra letters 0.89 -> 0.67 %; word signing 0.07 -> 0.05 letters/min.
Phone replays: repeats gone (MARRRRU -> MAR, QQ -> Q, TT -> T). Python = Kotlin: PreciseParityTest
(`fixes_parity_fixture.json`, git-ignored, `tools/live/provision_live_assets.py`).

## Avatar signs v2 (2026-11-25, branch `claude/avatar-fingerspell-questions-78e6bc`)

Flag `-PavatarSignsV2=true` (on top of the fingerspelling fixes): re-authored A–Z and WHAT/WHERE/WHEN/WHO/WHY/HOW on
the same avatar, a 0.3 s blend between words and letters, and the receiver pack option `--signs-v2`. The v2 GLB is
git-ignored and built by `tools/avatar_signs_v2/build.py`. Build: `I:\AppHear-AvatarSignsV2\build-lab.ps1 -Private`
with `I:\AppHear-AvatarSignsV2\flags.txt`. Details: [avatar-signs-v2.md](avatar-signs-v2.md).

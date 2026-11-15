# Word recognition review (2026-11-15): why signs fail on the phone

Branch `claude/recognition-review` (I: worktree `I:\AppHear-RecognitionReview\worktree`). Analysis only:
no app code changed, nothing trained. Scripts: `tools/recognition_review/` (copies of
`I:\AppHear-RecognitionReview\eval\*.py`); results: `I:\AppHear-RecognitionReview\eval\*.json|*.log`.

All accuracy figures are end-to-end streams on held-out ASL Citizen signers with the app's rules
(Python twins of `SignSegmenter`, `RecognitionEngine.view`, `CommitGate`, repeat block), shipped model
`mpn_mean2`. DEV = 5 VAL signers, 816 signs. TEST = 11 TEST signers, 2,899 signs (official spans), run once
for this check. The user's own phone signing is in the training data, so phone logs are demo checks only.

## 1. Current status

- Live Lab (`com.example.apphear.livelab`, debug build) runs the AppHear Live word engine (MediaPipe hands +
  pose lite, `SignSegmenter`, `mpn_mean2` = 236 words + `_none`, `CommitGate`), AppHear Live fingerspelling,
  conversation flow V2, guided demo and school word lists. Installed: `apphear-livelab-schoollists-private-v2.apk`.
- Offline gates (official spans): DEV 77.5 % natural / 60.8 % back-to-back; TEST 69.8 % / 52.2 %.
- School word lists: adopted (TEST school answers 55.3 -> 61.4 %, wrong old words 11.9 -> 1.7 %).
- 14 new signs: trained, missed their gate, not adopted.
- `main` is unchanged since 2026-08-12; all of this lives on stacked branches (~130 commits ahead).

## 2. Completed vs unfinished

| Done | Not done |
|---|---|
| Live word engine on the phone, golden/parity checks | A labelled phone test (no phone session has the signer's intended signs) |
| DEV + TEST stream gates, school word lists | Frame rate during signing (see 3) |
| Fingerspelling, guided demo, conversation flow | A classmate (never recorded) as the only valid phone accuracy test |
| Phone logs with `before=` top-3 | Merge of the branches into one release line |

## 3. Findings

**F1. Phone frame rate inside a sign is 5-8 fps, not the 12-14 fps the app shows.** From every logged segment
(`frames`, `dur`): V3 sessions 2026-11-14 median 7.4 fps (p25 5.9), standalone Live app 2026-11-10 median 4.8 fps
(p25 3.3). In `phone-3.logcat` the per-second rate averaged 12.7 fps and never fell below 6, yet the segments ran
at ~6-8 fps. Hand tracking costs more with two moving hands (handMs 45-115 ms), and pose runs on a second thread.

**F2. Accuracy falls off a cliff below ~8 fps, almost all as NOT_A_SIGN** (`eval/fps_sweep.py`, landmarks
re-sampled the way the phone drops frames, pose every 3rd frame):

| TEST natural (2,899 signs) | 15 fps | 8 fps | 6 fps | phone-like 4-14 fps |
|---|---|---|---|---|
| correct | 69.0 % | 64.6 % | 52.3 % | 57.1 % |
| missed as NOT_A_SIGN | 276 | 314 | 816 | 590 |

DEV shows the same: 15 / 12 / 10 / 8 fps all 76-79 %, 6 fps 61.3 %, 4 fps 55.9 %, jitter 4-14 fps 64.0 %.

**F3. The cliff is the segmenter, not the model.** On fixed windows the model copes with low fps
(`eval/span_vs_fps.py`, DEV): official span at 15 / 8 / 6 / 4 fps = 71 / 75 / 72 / 66 % correct, `_none` only
10-17 %. In the stream at 6 fps the segment starts ~150 ms after the sign starts (`eval/seg_diag.py`), and the
150 ms lead pad holds no frame when frames are 167 ms apart. A 6-row segment that lost its first frame looks
like the `_none` training segments (raising/lowering fragments, all built at 15 fps).

**F4. One lead frame fixes most of it.** Rule: if the 150 ms pad holds no frame, keep the last frame before it
(`eval/seg_variants3.py` `pad1_adaptive`; always adding a frame costs 1.7 points at 15 fps, so it must be adaptive):

| correct | 15 fps | 8 fps | 6 fps | phone-like 4-14 fps |
|---|---|---|---|---|
| TEST natural, app -> fix | 69.0 -> 69.1 % | 64.6 -> 66.8 % | 52.3 -> 66.4 % | 57.1 -> 66.9 % |
| TEST back-to-back, app -> fix | 51.3 -> 51.3 % | 47.2 -> 48.9 % | 36.3 -> 45.1 % | 38.8 -> 43.8 % |
| DEV natural, app -> fix | 77.3 -> 77.7 % | 76.2 -> 77.0 % | 61.3 -> 74.4 % | 64.0 -> 73.3 % |

All 11 TEST signers improve at 6 fps and at 4-14 fps (natural and back-to-back); none get worse at 15 fps.
Cost: more decisions, so wrong words rise (TEST jitter natural 12.6 -> 15.0 %; false words 164 -> 189).

**F5. Holds and V3 work slow the camera further.** `phone-4.logcat`: 6.2 fps mean while the word model is held
(listening, saying, avatar; pose runs every frame on the camera thread then), 9.4 fps when free, 23 of 130 free
seconds below 6 fps (mostly the first minute after start and around speech recognition).

**F6. The phone tests cannot tell model errors from test errors.** No session records which sign was meant.
HUNGRY is not one of the 236 words, so NOT_A_SIGN was the right answer. With the campus list the model's top-3
before the list were mostly off-list words (STREET, PERSON, OUR, OLD), which suggests off-list or out-of-vocabulary
signs. TIRED and SORRY committed at 0.99.

**Suspects ruled out or minor:**
- HANDS_LOW / NO_HAND gate rules: 0 and 1 of ~120 phone segments.
- Stop rule (130 ms): 2-3 slow frames instead of 1 gives at most +1.6 points at 6 fps.
- Placement guide: no pause logged.
- View resampling: the model is fine at low fps on fixed windows (F3).
- Word model time: 20-65 ms typical, one 277 ms spike.
- Pose every 5th frame: no loss offline (76.7 vs 76.6 % natural, `g_stream_pose5`).
- A softer `_none` (wins only at p >= 0.6): +2-5 points, with more wrong words; secondary.

## 4. Root causes, ranked

1. **Segment start at low frame rates** (F3, F4). Biggest single loss on the phone. Pipeline, not model.
2. **Low frame rate while signing** (F1, F5). Puts the phone on the cliff; speed fixes stack with cause 1.
3. **Untestable phone checks** (F6). No labels, out-of-vocabulary signs, signs off the word list.
4. **Unseen-signer gap** (TEST ~8 points under DEV; back-to-back misses). Model/data; not first.

## 5. Fixes by priority

| # | Fix | Expected effect | Measure | Effort |
|---|---|---|---|---|
| 1 | Adaptive lead frame in `SignSegmenter.kt` + Python twin, behind a flag | TEST phone-like 57 -> 67 % natural; 15 fps unchanged | done offline (DEV+TEST); phone: scripted sign list, NOT_A_SIGN count flag off/on | ~2 h incl. parity tests |
| 2 | Log in-segment fps (`frames/dur`) and raise it: pose every 5th frame (no offline loss); then GPU hands A/B (parity passed on this Redmi, 0.8 % of hand size) | in-sign 7 -> 9+ fps: off the cliff | phone perf log, median in-segment fps; DEV stream at pose5 already 76.7 % | 1-2 h; GPU needs a device A/B |
| 3 | Labelled phone check: fixed list of ~15 in-vocabulary signs x 3, trace on (`DemoTraceRecorder` already writes per-frame landmarks), replay traces through the Python twin | real numbers for the phone setup (demo check); fixes can be tested on phone data offline | committed / correct / NOT_A_SIGN per sign | ~2 h |
| 4 | Softer `_none` (p >= 0.6) | +2-5 points, more wrong words | DEV first, then TEST | 30 min, only if 1-3 leave a gap |
| 5 | Retrain `_none` and segmenter positives with 5-15 fps cadence | unknown | full DEV/TEST gates | hours; after the evaluation |

## 6. Plan before the capstone evaluation

1. Implement fix 1 behind a flag (Kotlin + twin + unit and parity tests), plus fix 2's pose-every-5 and the
   in-segment fps log line. Build Live Lab on I:; keep `apphear-livelab-fsprecise-private-v1.apk` as rollback.
2. Phone check (fix 3), flag off then on, same place and light: the 15 signs x 3, in WORD mode with no word list,
   then with one school question. Count committed / correct / NOT_A_SIGN; note in-segment fps.
3. If in-segment fps stays under 8: GPU hands A/B (parity probe runs once).
4. Report accuracy only from TEST (offline). Present the phone as a demo, with in-vocabulary signs.

## 7. Implemented (branch `claude/recognition-fixes`, from `claude/school-word-lists` @ 9801ac07)

| Flag | What | Default |
|---|---|---|
| `-PliveSegLeadFrame=true` | `SignSegmenter.Config.leadFrame`: when the 150 ms lead pad holds no frame, keep the last frame before it | off |
| `-PlivePoseEvery=N` | `LandmarkPipeline` pose cadence (1..8) | 3 |
| (always) | log line `segFps=` = frames per second inside each segment | - |

- Python twin: AppHear Live branch `seg-lead-frame` @ d0eeb11 (`SegConfig(lead_frame=True)`, default off).
  `tools/recognition_review/twin_gate.py` reproduces section 3 exactly (DEV natural 15 fps 77.3 -> 77.7 %,
  6 fps 61.3 -> 74.4 %, 4-14 fps 64.0 -> 73.3 %).
- Pose every 5th frame together with the lead frame, same fps (`twin_gate_pose5.py`): 15 fps 76.8 %, 4-14 fps 72.2 %
  (about 1 point under pose every 3rd). Keep it only if the phone gains at least ~1 fps inside signs.
- TEST through the twin itself (`tools/recognition_review/test_twin.py`) gives exactly the section 3 numbers.
- Python/Kotlin parity: `SignSegmenterParityTest` replays real DEV landmark streams (2 signers, 15 / 6 / 4-14 fps)
  and must cut the same segments as the twin, lead frame off and on (150 segments, 71 changed by the lead frame).
  Fixture from AppHear Live `ml/tools/make_segmenter_fixture.py` (branch `seg-lead-frame` @ e11568e) into the
  git-ignored `live_parity/` test resources (it holds signer landmarks). Passes.
- Unit tests 513/520: 2 new `SignSegmenterTest` cases and the parity test pass; the 7 failures are the existing
  avatar GLB tests (OutOfMemoryError while parsing GLB JSON).
- APKs (private keys, stay on I:; not installed): `I:\AppHear-RecognitionReview\apks\apphear-livelab-leadframe-private-v2.apk`
  (primary) and `...-leadframe-pose5-private-v2.apk` (fps A/B). Both use the installed build's flags
  (`I:\AppHear-SchoolLists\flags.txt` + `-PschoolWordLists=true -PturnInterpreter=true`, shipped `mpn_mean2`) plus the
  flags above. Build: `I:\AppHear-RecognitionReview\build-lab.ps1 -Private` with `flags.txt` (APPHEAR_DEV_ROOT
  `I:\AppHear-RecognitionReview`). Rollback: `I:\AppHear-SchoolLists\apks\apphear-livelab-schoollists-private-v2.apk`.

## 8. Phone check (demo check, not an accuracy claim)

Signs (all in the 236 words): HELLO, YES, NO, SORRY, GOOD, KNOW, NEED, HELP, WHERE, EAT, SLEEP, OPEN, CLOSE, TIRED, BAD.
Each 3 times, hands down between signs, WORD mode, no question asked (no word list). Same place and light.

1. Installed v2 (no fix): sign the list; save `adb logcat -s AppHearLive AppHearTurn`.
2. Lead-frame APK: same list, same order.
3. Lead-frame + pose-5 APK: same list; compare the `segFps=` median with step 2.

Count per run: committed correct / committed wrong / NOT_A_SIGN / nothing, and the median `segFps`.
Expected from TEST at phone-like rates: fewer NOT_A_SIGN, about +10 points correct, a few more wrong words.

## 9. Phone check 1 with the lead frame (2026-11-15 16:53-16:58, `evidence/phone-lead-1.logcat` on I:)

Demo check (the user's own signing). 41 decided segments: 15 committed, 19 NOT_A_SIGN, 6 NO_HAND, 1 uncertain.
Commits that are list words: HELLO x2, YES, NO, KNOW, SLEEP, CLOSE. Others: TEACH2, BECOME, LETTER2, SURE, HERE x2,
BED2, HAVE (HAVE/TIRED is a known pair). The log has no sign order, so per-sign scoring is not possible.

- Inside-sign frame rate: median 7.5 fps (p25 6.6, min 5.0); hand tracking 110-157 ms per frame while signing.
- Only 10 of 41 segments ran below 6.7 fps, where the lead frame can apply. At 7-8 fps the 150 ms pad already
  holds a frame, so the fix rarely acted, and NOT_A_SIGN is still the most common outcome.
- Offline at 8 fps the same rules give ~76 % (DEV) / 65 % (TEST). The phone is clearly worse than the
  frame-rate simulation, so something else on the phone differs (camera view, distance, light, pose held for
  ~400 ms at 7 fps, timing jitter). The log alone cannot say which.

Next: record the phone landmarks (`DemoTraceRecorder`, one JSON line per frame) during a known sign sequence and
replay them through the Python twin. That shows, on real phone data, whether segments, `_none`, or features cause
the misses, and lets any fix be measured offline before another install.

## 10. Phone trace replay (2026-11-15 17:08-17:11)

Landmark trace (`DemoTraceRecorder`, hand and body points only; stays on I:, `I:\AppHear-RecognitionReview\traces\`,
never in git) of one pass through the 15-sign list on the lead-frame build, replayed with
`tools/recognition_review/replay_trace.py` (AppHear Live twin, `seg-lead-frame`).

- **Parity on real phone data:** the twin cuts the same 22 segments as the phone and gives the same decisions,
  words and probabilities (phone log `evidence/phone-trace-1.logcat`). The offline tools now measure the phone exactly.
- **Result (demo check):** about 12 of 15 signs committed as the right word: HELLO, YES, NO, SORRY, GOOD, KNOW,
  NEED, EAT, SLEEP, CLOSE, TIRED, BAD. Wrong words: HELP -> LETTER2, WHERE -> YOU / SURE, OPEN -> CLOSE.
  Extra events: HOSPITAL1 before HELLO, RIGHT3 before BAD, 3 NOT_A_SIGN fragments.
- **Lead frame on phone data:** replayed without it, HELLO and YES become NOT_A_SIGN (`_none` 0.50 / 0.60).
  With it they commit at 0.71 / 0.91. Nothing else changes. Phone frame gaps are irregular (median 100 ms,
  p90 134 ms, longer while signing), so the empty pad occurs at 7-8 fps too.
- **Input vs ASL Citizen:** hand size 0.64 shoulder widths (ASL Citizen DEV 0.54-0.58), shoulder width 0.46 of the
  image width (0.38-0.46), body points valid on every frame. Framing and distance are close to the training data.
- **Still fragile:** several correct commits had `_none` at 0.36-0.47 (NO, NEED, CLOSE, BAD). A slightly slower
  frame or a shorter hold can still tip them to NOT_A_SIGN, which fits the first, worse check.

Next options (each measurable offline on this trace and on TEST before any install):
1. Softer `_none` rule (`_none` wins only at >= 0.6): offline +2-5 points, more wrong words (section 3).
2. Record a few more traces (other lighting, a classmate) and score fixes on them with `replay_trace.py`.
3. HELP / WHERE / OPEN are model confusions, not pipeline: data or model work, after the evaluation.

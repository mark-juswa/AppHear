# AppHear Live recognizer in AppHear V3: analysis and integration plan

Status (2026-11-11): steps 1-3 built as one change (backend seam, Live code, LIVE_MEDIAPIPE engine, -PliveLab app id); AppHear Live fingerspelling added and the Live Lab build installed and partly checked on the phone (section 9). Plan written 2026-11-10. Branch
`claude/recognition-live-integration-966811`, cut from `claude/conversation-flow-ux` @ `52e90459`.
Sources read: V3 at that commit; AppHear Live `I:\AppHearLive\repo` @ `13846da` (+ uncommitted
`fingerspell/` work by another agent).

## 1. How V3 recognition works today

### 1.1 Pipeline (WORD mode)

```
CameraX ImageAnalysis 480x360 RGBA, front, AE fixed 15 fps (rear 30), keep-only-latest
  single cameraExecutor thread
-> Candidate01FrameAnalyzer.analyze(image)                     perceptionvnext/
     PerceptionVNextNativePreprocessor (native, rotation, no mirroring)
     DWPoseTRunner (ONNX)          -> body + hand ROIs
     HandRefinerRunner x2 (TFLite) -> 21 joints per hand (optionally in parallel)
     -> PhoneRawObservation (raw-v1: 2x21 hand joints, 8 body points, validity, presence, ROI)
-> ownsObservation(observation, image) hook in RecognitionActivity  (true = WORD skips this frame)
-> PhoneProductionSession.consume(observation)                 (everything on the camera thread)
     PhoneS2Runner (S2-R2 segmenter TCN) -> PhoneCausalEventProducer -> event
     ring buffer materialize -> RecognitionV2.temporalView [96,350] -> RecognitionV2LiveRecognizer
     (engine selector: FROZEN_GATE2 / WORD_BLEND_01/02 / MIRROR / WORD_V4 / V4 hybrid with LEXICAL_C2)
     -> SentenceBuilder.add(gloss)  + RecognitionEvidence(top-5)  + RecognitionState.Committed
-> FrameResult(recognition, recognitionEvidence, phoneSentence, phoneReady, phoneOverlay, fps, ...)
-> RecognitionActivity.onFrame (UI thread)
```

Load: `RecognitionActivity.start()` loads `PhoneProductionSession.load()` (native lib, materializer
SHA check, engine from `RecognitionEngineSettings`, fallback chain to STABLE) and the analyzer on
`Dispatchers.IO`, then binds the camera. No legacy fallback: failure shows an error card.

### 1.2 Every connection to other features

| Consumer | What it reads from recognition | Where |
|---|---|---|
| RECOGNIZED card, alternatives, sentence line | `FrameResult.recognition` (Idle / Signing(candidates) / Committed(gloss, top5)) via `RecognitionUiSnapshot`; `phoneSentence` | `RecognitionActivity.onFrame`, `renderRecognitionSnapshot` |
| Sentence builder (word list, tap-to-remove) | `PhoneProductionSession.sentenceText`, `clearSentence()`, `removeSentenceWord(index, expected)` | `clearRecognized`, `removeSignedWord`, `speakRecognizedSentence` |
| Sentence assist (prompt_v2 AI sentence) | committed `RecognitionEvidence` list (`SigningTurnBuffer`) + sentence text | `SentenceAssistShadow.signsChanged`, `hearTapped` |
| Context Assist (Gemini + fallback LLM) | `RecognitionEvidence` (top-5 per word), signing started, interrupted-turn flag | `ConversationPhraseAssist.signingStarted/previewSupportedTurn/evaluateShadowTurn`, `Stage3Diagnostics` |
| Conversation flow V2 (SAY IT, auto-say countdown) | `signingActivity()` on Signing; `signedWordsChanged(sentence)`; `handsObserved(handsUp, handSeen, armRaised, stroke)` from the observation | `ConversationFlowController` |
| Auto-say "hands still up" | hand joints in `PhoneRawObservation` vs `autoSayRaisedHandMaxY` | `signerHandsUp` |
| Detection pause while hearing person replies | `conversationHold` -> ownsObservation returns true; on release `resetTemporalSession()` | `conversationHolds` |
| PositionGuide / placement gate | body points 0,1 shoulders, 2-5 elbows/wrists, 6,7 hips + hand joints; gate pauses WORD and resets session on resume | `placementOwns`, `positionBody` |
| Guided demo (`guidedDemo`, `guidedDemoLlm`) | `demoRecognition(sentence, signing)` where signing = primary text equals the "signing" string; `StrokeDetector` on body points; `forearmRaised`; `DemoTraceRecorder.frame(observation)` | `renderRecognitionSnapshot`, ownsObservation hook |
| Fingerspell mode (`fingerspellContinuous`, `fingerspellStreaming`) | the same `PhoneRawObservation` (+ ImageProxy for the visual variant); takes frames via ownsObservation; calls `resetWord` = `resetTemporalSession()` | `FingerspellRuntime`, `ContinuousFingerspell` |
| Recognition coordination (auto WORD/FINGERSPELL routing) | `observation(isReady, handVisible)`, `wordActivity(committed)` | `RecognitionCoordinationBridge` |
| Remote conversation (QR / Nearby) | nothing directly: it sends what SAY IT speaks | `ConversationFlowController` -> `RemoteConversations.sendFromHost` |
| Overlay | `PhoneOverlayFrame` built from the observation | `PerceptionVNextOverlayView` via `binding.overlayView` |
| Status / diagnostics | `phoneReady`, `fps`, `qualityLabel` ("FINGERSPELL" = frame not seen by WORD), `poseEveryN`, ConversationTimeline marks, `AppHearPhone` logcat, `RECOGNITION_V3_PROFILE` trace | `onFrame`, analyzer |
| Settings engine selector (debug builds) | `PhoneRecognitionConfiguration.entries` + one label each (`check(labels.size == choices.size)`) | `SettingsContent`, `RecognitionEngineSettings`, `-PdefaultRecognitionEngine` |

Recognition-related build flags: `defaultRecognitionEngine`, `recognitionV3ParallelHands`,
`recognitionV3Profile`, `recognitionRearCamera`, `placementGuide`/`placementGate`,
`fingerspell`/`fingerspellContinuous`/`fingerspellStreaming`/`fingerspellArtifactDir`,
`recognitionCoordination`, `recognitionModeToolbar`, `conversationFlowV2`, `conversationAutoSay`,
`guidedDemo`, `guidedDemoLlm`, `conversationTimeline`.

## 2. Component mapping

| V3 component | AppHear Live replacement | Notes |
|---|---|---|
| CameraX 480x360, 15 fps front | 640x480 analysis, fixed 30 fps, optional sharper preview stream | chosen per engine in `bindPhoneCamera` |
| `PerceptionVNextNativePreprocessor` (native) | `LandmarkPipeline.upright()` (bitmap rotate, reused buffers, pixel check) | both upright, UNMIRRORED |
| `DWPoseTRunner` (ONNX) | MediaPipe `PoseLandmarker` lite, every 3rd frame, own thread | `.task` files already in V3 assets, identical SHA-256 |
| `HandRefinerRunner` x2 + `CurrentFrameHandPair` | MediaPipe `HandLandmarker` 2 hands, VIDEO mode, every frame | |
| `Candidate01FrameAnalyzer` | `LandmarkPipeline` + new adapter that also emits `PhoneRawObservation` | |
| (raw-v1 builder inside Candidate01) | `RawObservationAdapter` (sides by pose wrist) | same 8 body points, same order |
| `PhoneS2Runner` + `PhoneCausalEventProducer` + decoder/rearm | `SignSegmenter` (stillness 130 ms, max 2.5 s, no-hand 250 ms) | |
| `PhoneObservationRingBuffer` + materializer contract | segment frames + `RecognitionEngine.view` (<=15 fps, <=32 rows) | |
| `RecognitionV2` feature code | none: V3's `perceptionvnext/RecognitionV2.kt` is byte-identical to Live's (verified by diff); Live code will import V3's copy | |
| `RecognitionV2LiveRecognizer` + WORD packages | `WordModel` (mpn_mean2: V4 WORD fine-tuned on MediaPipe, 237 = 236 + `_none`) | first 236 glosses identical to V3 `word_v4_candidate_01` (verified) |
| (no gate; every event commits) | `CommitGate` ACCEPT / UNCERTAIN / REJECT + same-word repeat block | |
| (none) | `GoldenCheck` on-device end-to-end parity at startup | |
| `SentenceBuilder` | kept (V3's). Live `Transcript` not used | consumers depend on its dedup + `removeAt` |
| `PerceptionVNextOverlayView` | kept (fed by the emitted `PhoneRawObservation`) | Live `LandmarkOverlayView` not used |
| Live `ui/RecognitionActivity`, `ReplyListener`, layouts | not used: V3's one-screen UX stays | |

Dead after the switch is proven (do NOT delete in this integration; remove in a later cleanup):
`perceptionvnext/` Candidate01 path (`Candidate01FrameAnalyzer`, `PerceptionVNextRunners`
(DWPose/hand refiner), `PerceptionVNextNativePreprocessor` + native lib, `CurrentFrameHandPair`,
`PhoneS2Runner`, `PhoneCausalCore` decoder parts, `PhoneProductionSession`,
`RecognitionV2LiveRecognizer`, `LexicalV4Hybrid`, `PhoneRecognitionConfiguration` packages) and their
assets (`perception_vnext/`, `phone_causal_recognition_01/`, word/lexical candidate folders); the
older `pipeline/` A1/RuD1/legacy `FrameAnalyzer` path is already unused by this screen. They stay
as the rollback engine until Live has passed the phone checks and the capstone demo.

## 3. Preserved untouched

Conversation flow V2 UI and controller, auto-say, detection pause logic, PositionGuide and its
policy, Context Assist (Gemini + fallback LLM) and its policy, sentence assist prompt_v2 and its
gates, `SentenceBuilder`, `RecognitionEvidence`/`SigningTurnBuffer`, guided demo and scenarios,
remote conversation (QR/Nearby), Text-to-ASL avatar, Settings (one new engine row only), Supabase
profiles, V3 fingerspelling (until Live's is ready), every existing build flag, `build-lab.ps1` of
the V3 lab, the original V3 worktree and branch, AppHear Live repo (read-only source).

## 4. Integration design

### 4.1 Seam: one backend interface, chosen by the existing engine selector

`RecognitionActivity` holds `phoneSession` + `phoneAnalyzer` (23 uses). Replace both with one field
of a small interface in `perceptionvnext/`:

```kotlin
internal interface WordRecognitionBackend : CloseableFrameAnalyzer {
    val sentenceText: String
    val isReady: Boolean
    val displayLabel: String
    val camera: CameraSpec            // analysis size + AE fps (480x360@15 vs 640x480@30)
    fun clearSentence()
    fun removeSentenceWord(index: Int, expectedText: String): Boolean
    fun resetTemporalSession()
}
```

- `Candidate01Backend`: wraps today's `PhoneProductionSession` + `Candidate01FrameAnalyzer` with no
  behaviour change (the rollback path).
- `LiveMediaPipeBackend`: new. Same constructor contract as Candidate01: `onResult(FrameResult)`,
  `ownsObservation(PhoneRawObservation, ImageProxy) -> Boolean`, `onFailure`.

Selection: new `PhoneRecognitionConfiguration.LIVE_MEDIAPIPE` ("AppHear Live - MediaPipe + V4 WORD
fine-tuned"), one Settings label, buildable as default with `-PdefaultRecognitionEngine=LIVE_MEDIAPIPE`.
A factory in `start()` builds only the selected backend (never both: memory). If Live assets are
missing or `GoldenCheck` fails, it falls back to `EXPERIMENTAL_WORD_V4_HYBRID`/STABLE like the
existing `wordFallback()` chain, and the debug toast says so. A/B and rollback = pick another engine
in Settings and reopen the screen; no rebuild.

### 4.2 What `LiveMediaPipeBackend` emits (so consumers need no change)

Per camera frame (camera thread):
1. `LandmarkPipeline` -> `LandmarkFrame`.
2. Convert to `PhoneRawObservation` (hands: 42 px coords, all joints valid, presence = handedness
   score, ROI = hand bbox centre/side; body: 8 points + visibility, valid >= 0.30; same layout as
   Candidate01). Unit-tested converter.
3. Call `ownsObservation(observation, image)`. True -> segmenter not fed, `FrameResult` with
   `qualityLabel = "FINGERSPELL"` (same as today).
4. Else `engine.onFrame(frame)`: finished segments go to a model thread (`decide`), as in Live.
5. Emit `FrameResult`: Signing while a segment is active, `Committed` for ~1 s after a commit, Idle
   otherwise; `phoneSentence = SentenceBuilder.text()`; `phoneReady` after GoldenCheck + 4 frames;
   `poseEveryN = 1`; `phoneOverlay` from the observation.

Commits: the model thread puts `Committed(gloss, probability, alternatives)` into a queue; the next
camera frame drains it, adds the gloss to `SentenceBuilder`, and attaches `RecognitionEvidence`
(top-5 from the 236 word outputs, `_none` excluded; event id increments, restarts on reset). One
delivery path (camera thread -> `onResult`) keeps today's ordering and camera-generation checks.
Latency cost: at most one frame (~75-100 ms).

Glosses: commit the raw gloss (`EAT1`, `BAG2`) like V3 does today, so Context Assist and sentence
assist vocabularies keep matching. Display stripping stays where V3 does it.

Live preview (partials) and UNCERTAIN: OFF in step 1. Reason: the guided demo detects signing by the
primary text being the "signing" string; filling `Signing(candidates)` would break it. Added in step 5
with a guard (no preview while the demo is active).

`resetTemporalSession()`: `engine.reset()` + `pipeline.resetTracking()`, clears the commit queue and
event ids; used by placement resume, conversation hold release, fingerspell hand-back.

### 4.3 Package placement

Copy (not module) into `android/app/src/main/java/com/example/apphear/live/`: `core/`
(`LandmarkFrame`, `RawObservationAdapter`, `SignSegmenter`, `CommitGate`, `RecognitionEngine`),
`camera/LandmarkPipeline`, `ml/WordModel`, `ml/GoldenCheck`. Package renamed, imports point to V3's
`perceptionvnext.RecognitionV2` (no second copy). Header comment records the source commit
`13846da`. Not copied: Live `ui/`, `Transcript`, Live `RecognitionV2.kt`. A Gradle module would add
build plumbing for no gain; both projects already share AGP 8.11.2, Kotlin 2.0.21, CameraX 1.3.4,
MediaPipe tasks-vision 0.10.14, TFLite 2.16.1, compile/target 36, min 26, JVM 11, arm64.
Licence: add Senya's Apache-2.0 licence and a NOTICE entry (SignSegmenter, golden-check idea).

Tests copied: `SignSegmenterTest`, `EngineAndGateTest`, `TestFrames` (synthetic), `V2ParityTest`
(reads its fixture from a git-ignored path and is skipped when absent), plus new tests for the
observation converter and the backend's event queue.

### 4.4 Assets (licensed weights stay off git)

- MediaPipe `.task` files: already tracked in V3 (`assets/mediapipe/`, Google, Apache-2.0), same
  SHA-256 as Live. Reused.
- New debug-only folder `android/app/src/debug/assets/live_word_mpn_01/`: `manifest.json` (gloss
  list + SHA-256s, committed), `word_short.tflite`, `word_full.tflite` (~39 MB), `golden.json`
  (ASL Citizen landmarks) git-ignored with a `/*` + `!manifest.json` rule, like `lexical_v4_candidate_01`.
- `tools/live/provision_live_assets.ps1` copies them from `I:\AppHearLive\work\exports\mpn_mean2`
  (or Live's prepared assets) and checks every SHA-256 against the manifest.
- Gate before every commit: `git status --ignored` + `git diff --cached --stat` show no `.tflite`,
  `golden.json` or parity fixture.

### 4.5 Threading, permissions, orientation

- Threads: V3 `cameraExecutor` runs MediaPipe hands + observation hooks (placement, demo, fingerspell)
  as today; the pose thread and a new model thread are owned and shut down by the backend `close()`.
  Sentence edits stay on the camera executor (`SentenceBuilder` is synchronized).
- Permissions: CAMERA only (already requested). No new permission; no network.
- Orientation: both use upright, UNMIRRORED source pixels; sides are anatomical (Live assigns them by
  pose wrist, never by MediaPipe handedness). The overlay and PositionGuide keep their own preview
  mirroring. Rear camera works the same (no mirroring either way).
- Camera: Live backend asks for 640x480 @ fixed 30 fps (what Live was measured with); the preview use
  case stays V3's. Rear-camera 30 fps logic unchanged.

### 4.6 Fingerspelling later

Step 1 keeps V3's fingerspelling: it reads `PhoneRawObservation` hand joints, which the Live backend
fills from MediaPipe HandLandmarker (V3's hand refiner is also a MediaPipe hand-landmark model, so the
joints should be close, but ROI and presence differ: phone check required). When Live's
`fingerspell/FingerspellEngine` is committed and gated in its repo, add it as a second
`FingerspellRuntime`-shaped owner that consumes `LandmarkFrame` directly (behind
`-PfingerspellLive=true`), keeping the same snapshot/`RecognitionMode` contract the mode toolbar,
coordination bridge and guided demo use.

### 4.7 Guided demo protection (decided 2026-11-10)

Decision: no integration before the capstone presentation (2026-11-11). The demo is presented with the
build already installed; AppHear Live is shown as its own app if needed.

The scripted demo pauses the word model during an answer; it depends on perception only: hand seen,
raised forearm / hands up, and wrist strokes (`StrokeDetector`, tuned on Candidate01 body points).
The Live backend changes exactly that layer, and its pose updates every 3rd frame (the last pose is
reused between updates, which can look like a held wrist). So, after the demo:

1. Archive the demo APK + commit on I:; the integration build uses its own app id.
2. While `GuidedDemoController.holdsWordModel` is true, the Live backend runs pose every frame (CPU is
   free because the word model is paused).
3. Re-check the stroke policy on MediaPipe: replay `DemoTraceRecorder` practice recordings through
   the Live path and compare stroke counts with the Candidate01 counts; refit only if they differ.
4. Phone gate on every scenario: one word per movement, no words before a hand is seen, MESSAGE only
   after the full sentence, auto-say waits for raised hands, fingerspelling switch. Any failure: the
   demo stays on the old engine (Settings).

## 5. Improvements after integration (priority order)

1. Top-3 alternatives: UNCERTAIN segments and committed words offer tappable alternatives that
   replace a word in the sentence (reuses the tap-to-remove path); feeds sentence assist better input.
2. Speed on the Redmi: profile V3 overhead on the camera thread (placement, demo, coordination), try
   pose every 3rd vs 4th frame, check the GPU-hands parity probe; target >= 12 fps inside V3.
3. Live preview while signing (display only, demo-guarded).
4. Sentence assist on continuous commits: send the top-3 evidence per word (already in
   `RecognitionEvidence`); re-run the prompt_v2 eval gate before changing policy.
5. Personal teach mode for hard words (few-shot per-user examples, stored on the phone only).
6. Live fingerspelling drop-in (section 4.6).

## 6. Step-by-step plan with gates

Builds: a copy of the lab build script pointed at this worktree, all caches/outputs on I:
(`I:\AppHear-LiveIntegration\`, `-I I:\AppHearDev\tools\build_outputs_on_dev_drive.gradle`); APKs in
`I:\AppHear-LiveIntegration\apks`. Same `-Private` key handling; keys never printed or committed.

| Step | Work | Gate | Rollback |
|---|---|---|---|
| 0 | Baseline: build this branch unchanged, run unit tests | build ok, all V3 unit tests pass (count recorded) | n/a |
| 1 | `WordRecognitionBackend` + `Candidate01Backend`; RecognitionActivity uses it (byte-safe scripted edit) | tests pass; phone: V3 behaves exactly as before on the current engine | revert commit |
| 2 | Copy Live core/camera/ml, converter, tests, NOTICE; asset folder + provision script + gitignore | JVM tests incl. parity pass; nothing licensed staged | revert commit |
| 3 | `LiveMediaPipeBackend` + `LIVE_MEDIAPIPE` engine + Settings label + fallback | build; unit tests; phone: GoldenCheck passes, >= 10 fps, HELLO/TIRED/GOOD/HOT commit, sentence builds, Clear/remove word work | select old engine in Settings |
| 4 | Phone walk-through of every consumer on Live | auto-say waits for raised hands; reply pause blocks commits; placement guide + gate; Context Assist chip; AI sentence; SAY IT; guided demo (signing timing, strokes); fingerspell switch + back; remote send; camera flip | old engine in Settings |
| 5 | Make Live the lab default (`-PdefaultRecognitionEngine=LIVE_MEDIAPIPE`); add preview + top-3 alternatives | same checklist, no regressions | rebuild with old default |
| 6 | Later: Live fingerspelling; cleanup of dead Candidate01 code after the capstone | its own gates | branch history |

Each step: one commit, `progress-tracker.md` entry (scripted edit), no push without the user's OK.

## 7. Decisions for the user

1. Install the integration build beside the current V3 lab (new app id suffix, e.g. `.livelab`) so
   the working app stays on the phone. Check first whether the Gemini/Supabase keys are restricted to
   the `conversationlab` package; if they are, the build must reuse that id (it then replaces the lab).
2. Lab default engine after step 4: Live (recommended) with the old engines selectable in Settings.
3. Fingerspelling: keep V3's until Live's engine is finished and gated (recommended).

## 8. Risks

- Fingerspell models were trained on Candidate01 joints; MediaPipe joints may shift accuracy (step 4).
- Guided-demo `StrokeDetector` and PositionGuide thresholds were tuned on DWPose body points; MediaPipe
  pose updates every 3rd frame and hips are often not visible at close range (step 4).
- V3 adds camera-thread work Live did not have; fps inside V3 is unmeasured (step 3 gate >= 10 fps).
- `SentenceBuilder` drops a consecutive repeated word ("NO NO"); Live allowed it after hands left.
  Kept as V3 behaviour (consumers depend on it); noted for later.
- APK grows ~39 MB (Live model) while Candidate01 assets stay for rollback.
- Accuracy numbers are DEV-signer streams (77.5 % natural / 60.8 % back-to-back); held-out TEST not
  measured. Not a cross-signer live-accuracy claim.

## 9. Deployed: AppHear Live fingerspelling and the Live Lab build (2026-11-11)

Branch `claude/recognition-live-deploy-4c4232` (from `45c9436c`). AppHear Live source: `I:/AppHearLive/repo`
@ `3283210`. Only the deltas after `13846da` were ported: the fingerspelling engine (`639b610`) and its mode
routing (`08182e1`, `3283210`). `core/`, `camera/` and `ml/` match Live HEAD apart from the V3 changes
already listed in their headers.

What changed:

- `live/fingerspell/`: AppHear Live's `FingerspellContract`, `FingerspellEngine`, `FingerspellModels`
  (manifest hashes + golden check, fail closed), `FingerspellText`, `LetterStabilizer`, `MotionSegmenter`;
  package changed, models read from debug assets `live_fingerspell_01/` (weights + golden git-ignored,
  manifest committed; `tools/live/provision_live_assets.py` copies them with hash checks).
- `fingerspelling/FingerspellOwner`: the interface the screen, mode toolbar, recognition coordination and
  guided demo drive in FINGERSPELL mode. V3's `FingerspellRuntime` implements it unchanged.
- `live/LiveFingerspellRuntime`: AppHear Live's engine behind that interface. It reads the hand joints of
  the Live backend's `PhoneRawObservation` (MediaPipe pixels copied unchanged from `LandmarkFrame`) and
  publishes the same `FingerspellSnapshot`: preview = spelling in progress (letters, a space when the hand
  drops), confirmed = what SAY IT / the review dialog confirmed, currentLetter = the held letter. V3's flow
  is kept: SAY IT confirms, then speaks the spelling; switching to WORD drops an unconfirmed draft.
  Snapshots are published only when what the screen shows changes.
- Build flag `-PfingerspellLive=true` (needs `fingerspell` + `fingerspellContinuous`). Used only while the
  AppHear Live word engine runs and its models pass their checks; with another engine (Settings) or failed
  checks, V3's fingerspelling loads as before. Flag off (default and demo builds): no change.

Build: `I:/AppHear-LiveDeploy/build-lab.ps1` (outputs on I:) with the demo-app flags plus `-PliveLab=true
-PremoteConversation=true -PguidedDemo=true -PguidedDemoLlm=true -PdefaultRecognitionEngine=LIVE_MEDIAPIPE
-PfingerspellLive=true`. APK `I:/AppHear-LiveDeploy/apks/apphear-livelab-fs-private-v1.apk` (private keys:
stays on I: and the phone).

| Gate | Result |
|---|---|
| Unit tests (fake keys) | 483 run, 7 fail: the avatar GLB tests that also fail on the unchanged branch (443/7) and on `45c9436c` (469/7) |
| Live tests | 40/40 pass, incl. word `V2ParityTest` and `FingerspellParityTest` (Python vs Kotlin decisions on held-out FSboard DEV landmarks; fixtures present, not skipped) and 5 new `LiveFingerspellRuntimeTest` |
| On-device golden checks (Redmi Note 10) | word model passed (`backend=AppHearLive words=237 hands=CPU pose=CPU`); fingerspelling passed (`fingerspelling=AppHearLive`) |
| Phone, fingerspelling | letters committed by holding (conf 0.42-1.00) and a space after the hand dropped |
| Phone, guided demo on Live | answer words revealed by signing and by strokes; the demo switched FINGERSPELL -> WORD by itself; Gemini values call ran |
| Phone, fps | WORD / FINGERSPELL 13.6-14.6 fps; guided-demo answers 6-8.5 fps (pose on every frame while the word model is held) |
| Phone, free WORD signing (demo off) | NOT checked: no word commit in the log (the demo holds the word model); the user skipped it before the presentation |

The user reported that the tested flow worked. Log: `I:/AppHear-LiveDeploy/evidence/phone-1.logcat`.

Before merging into `claude/conversation-flow-ux` (the user decides):

1. Phone: free WORD signing with the demo off (HELLO / GOOD / TIRED / HOT back to back, SAY IT, reply,
   signing again after the reply pause), placement gate, Context Assist name question -> FINGERSPELL,
   remote send, camera flip.
2. Guided demo fps on Live (6-8 fps while answering): check that strokes still pace the answer well; if
   not, run pose every 2nd frame while the word model is held instead of every frame.
3. Fingerspelled names do not join the WORD sentence (V3 behaviour); AppHear Live adds them to the
   sentence. Decide whether V3 should do the same.
4. A merge keeps the default and demo builds unchanged (flags off); the Live Lab APK grows by about 40 MB
   of Live models.

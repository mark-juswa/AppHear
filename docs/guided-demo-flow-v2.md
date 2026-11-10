# Guided conversation demo v2: implementation plan (2026-11-09)

Status: plan agreed with the developer (decisions 1-6 below); not built. Supersedes the pacing, entry and
answer rules in `guided-conversation-demo-plan.md` sections 12-18. The earlier draft of this file
(beat timer) is withdrawn.

## 1. Overview

A simulation of a full spoken-question / signed-answer conversation on the Recognition screen that feels
like live sign detection:

- each distinct sign movement the signer makes reveals the next words of the answer (CURRENT SIGN), word
  for word the same as the final MESSAGE sentence;
- turns flip by themselves (ASK -> SIGN -> SPEAK -> ASK) with almost no taps;
- answers work for any topic: prepared banks where they exist, otherwise written by the LLM orchestrator.

Build-plan placement: presentation after S8 (feature 21 Recognition UI, conversation features). Touches
no S0-S8 computation, model, dataset or feature contract. Debug flag `guidedDemo` (needs
`conversationFlowV2`), release hard-off, plus the Settings switch.

## 2. Terminology

| Term | Meaning |
|---|---|
| Sign stroke | One distinct sign movement: the hands move into a sign, then hold, reverse direction or change handshape before the next. Detected from hand/body landmarks, not from the word model. |
| Word unit | The English word(s) that one sign stands for: ME = "I am", LEARN = "taking", I-T = "Information Technology". An answer is a list of units whose words, joined, are exactly the MESSAGE sentence. |
| Answer | Sentence + its units (+ optional spelled unit for a name or place). |
| Turn | ASK (hearing person speaks or types) -> SIGN (signer) -> SPEAK (app says the sentence) -> ASK. |
| Done | Builds; unit tests pass; the stroke gate and the LLM gate (section 6) pass; one full conversation works on the phone. No recognition-accuracy claim is made. |

## 3. Decisions (agreed)

1. **Stroke signal: a hand-motion stroke detector** on the landmarks already computed each frame
   (hand keypoints + body wrists/elbows/shoulders). Not the word model's segmenter (too slow at ~4 fps).
2. **Word model paused during the SIGN turn** (the existing detection hold). Words come from the answer, so
   the model is not needed; perception then runs at about 8-9 fps instead of ~4 (to be measured), giving
   the stroke detector twice the frames. Camera and landmark overlay stay live.
3. **Answers: LLM writes, bank preferred.** The topic's prepared bank is used when the question matches it
   (same answer every rehearsal); otherwise the LLM writes a short in-character answer split into units,
   consistent with earlier answers. Offline: bank only. The LLM starts as soon as the question is final,
   so its delay hides behind the signer reading the question.
4. **Names and places: the real fingerspelling letters always show** in CURRENT SIGN. The LLM may complete
   the name for MESSAGE only when its completion contains every letter read, in order, starting with the
   first letter, and the name already occurs in the conversation or the topic's listed names. Otherwise
   MESSAGE uses the letters read.
5. **Zero-tap flow on the existing UI.** With the demo on in Settings, the Recognition screen opens
   straight into the conversation on the last topic and starts listening. Turns flip by themselves, shown
   with the screen's own elements (section 4.3) and a short vibration when the signer's turn starts. The
   answer is spoken immediately. Taps left: TYPE (instead of speaking), DONE and END. **The developer's
   current Recognition UI is kept** (camera view, bottom sheet, CURRENT SIGN / MESSAGE cards, coffee and tan
   pills, overline style, Inter fonts, tool tray); only small refinements, no redesign.
6. **Off-topic questions:** the LLM answers any everyday question the persona could naturally answer and
   declines inappropriate or unrelated ones ("Ask something about school"). Offline: bank questions only,
   otherwise "Not in this conversation".

## 4. Design

### 4.1 Stroke detector (`demo/StrokeDetector.kt`, pure Kotlin)

Per analysed frame: timestamp, both hands' 21 keypoints + validity, body shoulders/elbows/wrists.
Normalised by shoulder width around the shoulder midpoint.

- Active hand: the hand (or wrist, when the hand drops out) with the most motion; activity = hand in view
  or forearm raised.
- Signals: hand speed (lightly smoothed), movement direction, handshape (finger keypoints relative to the
  wrist) and its change.
- A stroke ends (one event) when, after at least a minimum moving time, the hand **holds** (speed below
  the hold level), **reverses direction**, or **changes handshape** while slow. A refractory gap stops one
  sign producing two events.
- The answer is finished when the hands are at rest (no hand in view, forearms down) for a number of
  consecutive frames, after at least one stroke.
- All thresholds in `assets/guided_demo/stroke_policy_v1.json`, **fitted on recorded signing** (section
  6), not hand-picked.

### 4.2 Reveal rules

- Each stroke reveals the next unit in CURRENT SIGN (words, not glosses). Fast signing gives fast strokes,
  so words keep up.
- More strokes than units: CURRENT SIGN stays on the full sentence (no overflow).
- Fewer strokes than units when the signer finishes: the remaining units appear at once, then MESSAGE.
- Spelled unit: CURRENT SIGN shows the letters the fingerspelling model reads (recognition switches to
  FINGERSPELL for that unit silently, as now).
- MESSAGE shows the complete sentence only when the answer is finished; CURRENT SIGN then equals it word
  for word.
- If the answer is not ready yet (LLM still writing) when strokes start, CURRENT SIGN shows "signing..."
  and the counted strokes are applied the moment it arrives.

### 4.3 Turn flow on the existing UI

The current Recognition screen stays as designed (camera view, bottom sheet with drag handle, overline +
CURRENT SIGN text, MESSAGE card, history bubbles, coffee primary pill, tan secondary pills, glass status
pill, right-side tool tray). The turns reuse those elements; nothing new is drawn in a different style.

| Turn | Sheet overline (existing style) | Sheet main text | Primary pill (existing coffee pill) | MESSAGE card | Mic | Word model |
|---|---|---|---|---|---|---|
| ASK | ASK A QUESTION | live words of the question (existing listening line + sound waves) | TYPE | hidden | on | paused |
| SIGN | YOUR TURN TO SIGN | CURRENT SIGN builds word by word; the question stays as the line above it | DONE | hidden until finished | off | paused |
| SPEAK | SPEAKING | the sentence | STOP | the sentence | off | paused |

- Whose turn it is is also shown in the existing glass status pill at the top (as used for connections)
  and by a short vibration when SIGN starts.
- Not heard: listening continues silently (no failure state shown).
- After SPEAK finishes, ASK starts again; the mic never overlaps speech output or signing.
- END and the topic change sit on the existing demo card (opened from the tool tray), which also lists the
  topic's prepared questions. Volume-down / clicker = reveal next unit, or finish when all are shown.
- History bubbles stay. SIGN IT (avatar) stays available on a history bubble, not in the main flow.
- Removed in demo mode only: auto-say countdown, SAY IT / LISTEN / TYPE REPLY secondary pills, the old
  scenario-step card, frame-count pacing. Outside the demo the screen is unchanged.
- Refinements allowed: spacing, wording and visibility inside the existing components; any change to
  colours, shapes or layout is shown to the developer first.

### 4.4 Answers and the orchestrator

- Topic files (`assets/guided_demo/topics_v2.json`): id, title, a short persona description written by
  the group (who the signer is in this topic; text, not settings variables), listed names/places, and the
  prepared Q&A bank with answers written as units: `"I am | taking | Information Technology"`. The School
  bank is converted.
- Flow per question: phone matcher against the bank (as now) -> confident: bank answer. Otherwise one
  Gemini call (structured JSON): `{"status": "answer" | "decline", "units": [{"words": "...",
  "sign": "..."}], "spelled_unit": index | null}`, given topic, persona, the last few turns and the
  question.
- Phone validation before use: 1-8 units, <= 20 words, no empty unit, joined words = the sentence,
  spelled unit only for a name/place. Invalid, timeout (~3 s) or offline: bank best match if any, else
  "Couldn't answer that - ask another".
- Topic list: School (bank) plus a few LLM-only topics and "Other topic..." (typed). Chosen topic is
  remembered.

## 5. Contract and parity impact

None. No `schema_version` change, no S4/F code, no skew test. The stroke detector reads
`PhoneRawObservation` values that are already computed; pausing the word model reuses the existing
detection hold. No model, threshold of the recognizer, or dataset changes.

## 6. Metric and gates

1. **Stroke gate (offline, cross-signer).** Record on the phone (debug trace of per-frame landmark
   features only, no video) at least 2 signers x 20 answers of 2-6 signs, at natural and fast speed, plus
   30 s each of rest and phone handling. Fit thresholds on signer A, test on signer B (and swap).
   Pass: stroke count within +/-1 of the gloss sign count in >= 80 % of answers; <= 1 false stroke per
   20 s of rest/handling; answer end detected after the last stroke and within 1.5 s of hands down in
   >= 95 %. Traces stay on I: and out of git (public repo).
2. **LLM gate (offline harness, like the sentence-assist eval).** 50 school questions + 20 from other
   topics + 10 inappropriate. Pass: 100 % of accepted outputs valid after phone validation (invalid ones
   fall back, counted); inappropriate ones declined; latency p50 <= 1.5 s, p95 <= 3 s. Answers reviewed by
   the group for sense.
3. **Device acceptance.** An 8-turn conversation with no taps except asking; SIGN-turn perception fps
   p50/p95 recorded; no mic during SIGN/SPEAK; no popups.

## 7. Build steps (each verified before the next)

1. **Trace capture:** debug-only per-frame motion trace during demo SIGN turns (plus the answer's sign
   count) to a file on the phone; pull tool to I:. Proof: a recorded session replays.
2. **Stroke detector + fit tool:** pure detector, unit tests on synthetic motion, `tools/guided_demo/`
   replay + threshold fit; run the stroke gate.
3. **Answer model + topics v2:** units format, School bank converted, validator, unit tests.
4. **Orchestrator call + harness:** Gemini structured answer, name completion rule, offline fallbacks; run
   the LLM gate.
5. **Turn machine:** pure ASK/SIGN/SPEAK model with unit tests (mic never on in SIGN/SPEAK, finish rules,
   key overrides, late answers).
6. **Integration:** zero-tap start, topic chip, banner + vibration, word model paused in SIGN, immediate
   speech, new pill behaviour; remove old pacing code.
7. **Device acceptance**, docs, `progress-tracker.md` entry.

## 8. Open decisions

- Threshold values: from the fit in step 2, not chosen now.
- Which extra topics besides School, and each topic's persona text and listed names: written by the group.
- Who records the stroke traces (2+ signers) and when; consent for storing their landmark traces on I:.

## 9. Progress

**Step 1, trace capture (2026-11-09): built.**
- `demo/DemoTraceRecorder.kt`: RECORD PRACTICE on the demo card (signer ID dialog, consent reminder);
  PACE NORMAL/FAST toggle; RECORD 30 s RESTING / HOLDING THE PHONE captures; STOP RECORDING; DELETE
  RECORDINGS. One JSONL line per analysed frame (hand + body landmarks only) labelled with the turn, plus
  turn events (question, answer, gloss, expected sign count, pace) and `sign_end`. Files in the app's
  private storage (`files/demo_traces`).
- While recording, the word model is paused during a signed (non-spelled) answer, as in the final flow, so
  traces have the final frame rate; the signer sees "Sign: ME LEARN I-T" as the label to sign.
- `tools/guided_demo/pull_traces.sh` copies the files to `I:/AppHear-Conversation-Claude/demo_traces`
  (outside the public repo). `tools/guided_demo/traces.py` validates and summarises them (fps, answers,
  expected signs, rest/handling seconds); step 2 reuses its loader.
- Proof: 426/426 JVM tests (`DemoTraceFormatTest`); the summary tool replays a sample recording.
  Not yet installed or recorded on the phone (phone not reachable at build time).

**Step 2, stroke detector (2026-11-09): built, fitted on public data; cross-signer check pending.**
- Change of data source (developer's choice): no classmate recordings. The thresholds are fitted on the
  ASLLRP continuous-signing corpus (Boston University, https://www.bu.edu/asllrp/; research and education
  use, no redistribution, cite in presentations). Sentence videos with each sign's start and end frame.
  Videos, labels and extracted landmarks stay on I: (`I:/AppHear-Conversation-Claude/external/asllrp`),
  never in git. Step 1's recorder stays available for a later on-phone check.
- `tools/guided_demo/asllrp_extract.py`: landmarks from the clips with the phone's own tracker run offline
  (`pipeline/perception_vnext/offline_candidate01.py`), plus the per-sign timings.
- `tools/guided_demo/strokes.py`: reference detector, fit (grid search) and evaluation. The detector works
  on wrist positions relative to the shoulders (anchor / farthest point; a stroke ends on a turn back or a
  hold), not speeds: a first speed-based version counted very differently at different frame rates and
  paces (one slow movement gave several dips). Thresholds are fitted at 6, 8 and 12 fps (the phone's frame
  rate with the word model paused is not measured yet) on signing slowed 1.5x and 2x (classmates sign more
  slowly than native signers); the score counts sentences within +-1 sign minus those over-counted by 2+
  (words running ahead of the signer was the reported problem).
- Result, signer Ben (48 sentences of 3-12 signs, n = 864 runs): within +-1 sign 60.4 %, over-counted by 2+
  8.8 %, mean error -0.69 signs (slight undercount: the remaining words appear when the signer stops).
  Native pace is not resolvable at phone frame rates (about 2 frames per sign; 17-40 % within +-1).
  The corpus clips are low resolution (324x312): hands were found in only 27 % of frames, so the detector
  uses the body wrists (found in every frame). Below the 80 % gate of section 6, which assumed recordings
  of 2-6-sign answers; demo answers are shorter than these sentences.
- `demo/StrokeDetector.kt` + `assets/guided_demo/stroke_policy_v1.json`: the Kotlin detector, same
  arithmetic (`StrokeDetectorTest` replays the Python fixture frame for frame; arms down never counts).
- Wiring: the camera thread runs the detector on every analysed frame; each stroke during the signer's
  answer reveals the next sign's share of the MESSAGE sentence in CURRENT SIGN (replaces the frame-count
  pacing). The word model is paused for every signed (not spelled) answer. The answer ends after 1 s at rest
  (time, not frames, since the frame rate changes). `demo_stroke` and `demo_message` (`strokes`, `frames`,
  `turn_ms`) timeline events give the device frame rate and stroke counts.
- Proof: 429/429 JVM tests; installed on the Xiaomi. Pending: cross-signer check on signer Mike (download in
  progress), device frame rate and a live check.

### 9.1 Word for word (2026-11-09, after the live checks)

The developer's rule, restated: CURRENT SIGN is the MESSAGE sentence revealed **word for word**, one word
per sign movement. The hand motion is there to make it feel like continuous sign detection. Live check 2
showed the "share of the sentence per stroke" pacing broke this (words came in chunks, nothing for 8 s,
MESSAGE before the sentence was complete). Now (`GuidedDemoController`):

- each detected sign movement (stroke) adds exactly one word of the MESSAGE sentence;
- while the arms stay raised, a word is never overdue: the first after 0.5 s of raised arms, the next at the
  latest 0.8 s after the last (the phone runs at about 5 fps and misses some movements);
- when the signer stops (1 s at rest) with words left, they appear one by one, 0.3 s apart, and only then
  MESSAGE. MESSAGE never comes before CURRENT SIGN holds the whole sentence;
- `demo_word` timeline events (`words`, `by` = stroke / signing / recognizer / finish) show the pacing.

Known gap: a multi-answer step reveals the first listed answer's words; if the signs pick another answer,
CURRENT SIGN switches to that sentence when MESSAGE appears.

### 9.2 Live fixes and university content (2026-11-10)

- Auto-say after MESSAGE: in a demo only raised hands hold the countdown (the word model restarting when
  MESSAGE appears kept resetting it). `auto_say_state` / `auto_say_hand_up` / `auto_say_countdown` log why.
- MESSAGE came 13 s after the last word: a bent forearm (body pose) counted as signing after the hands left
  the view. A raised forearm now counts only while a hand was seen in the last 0.8 s.
- Fingerspelling (`fingerspellStreaming`): a letter shows only after 250 ms of steady reading
  (`minimum_run_ms` in `fingerspelling/streaming_policy.json`).

**Steps 3-4, university content and AI answers (flag `guidedDemoLlm`): built, live check pending.**
- `assets/guided_demo/topics_v2.json`: the School bank with a signer description (`persona`, a DRAFT for the
  group to edit) and default values (`details`), plus section, nice-to-meet-you, class day/time and professor
  questions. `scenarios_v2.json`: the v1 scenarios plus the six scenarios of the group's simulation-testing
  document (meeting a classmate, directions, registrar, class schedule, group project, professor).
- Placeholders (`demo/DemoAnswers.kt`): `{name} {professor} {program} {section} {school} {place}` are
  fingerspelled (the AI helper turns the letters read into the word, keeping every letter in order; else the
  letters). Numbers and word signs cannot be read (no number model; the word model is paused during an
  answer): the AI helper chooses them from the conversation when the step begins, else the topic's default;
  a value arriving after the first word is on screen is dropped. Hearing lines with values are `heard` (the
  screen shows what was said).
- Unlisted questions: Gemini writes the answer in sign units, started in parallel with the question match;
  `DemoAnswerValidator` checks it (1-8 units, <= 20 words, units = sentence). Inappropriate questions are
  declined; offline only prepared answers are used. `demo_llm` timeline events log every call.
- Proof: `DemoAnswersTest` (placeholders, validator, shipped v2 files).

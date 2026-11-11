# Guided demo: from scripted answers to answers grounded in recognition (plan, 2026-11-11)

Status: ANALYSIS AND PLAN ONLY. No code changed. Waiting for the user to confirm before step 1.
Analysed code: branch `claude/conversation-flow-ux` @ 52e90459 (demo app) and, read-only,
`claude/recognition-live-deploy-4c4232` @ 8155646d (AppHear Live words + fingerspelling in V3, "Live Lab").

## 0. The instructor's point, confirmed in the code

The answers really are hardcoded, and the code shows why:

1. **The recognizer cannot change a signed answer.** `GuidedDemoController.holdsWordModel` pauses the word
   model for the whole signed answer. So `caught` (the signs the recognizer caught) is empty, and
   `chooseAnswer()` always takes `answers[0]`. "What is your course?" therefore always gives
   "I am taking Information Technology." The alternatives (Computer Science, Education) can never win.
2. **CURRENT SIGN is paced, not recognized.** The words on CURRENT SIGN come from the script, one per wrist
   movement (`StrokeDetector`). They are not what the models read.
3. **The v2 LLM invents.** `GeminiQuestionPicker.writeAnswer()` writes the signer's answer from a draft
   persona ("third-year BSIT student") and `fillValues()` chooses room, time and year numbers to "fit the
   conversation". Nothing the signer did decides these values. This is the opposite of what the instructor
   asked for.
4. **The only grounded part is spelled names.** `{name}`, `{program}`, `{section}` take the fingerspelling
   reading, and `DemoAnswerValidator.value()` keeps the LLM to words that contain every letter read. This is
   the right idea and the base for this plan.
5. **The screen hides the evidence.** In demo mode `ConversationSheetBinder.renderSentence(demo = true)` hides
   the signed line and the "use signed / use sentence" chip, so the audience never sees what was detected.

## 1. How to turn the hardcoded demo into a grounded, LLM-assisted simulation

Keep the demo's frame (topics, questions, the Unified Conversation flow, auto-say, SAY IT, reply listening)
and change who decides the answer:

| Step | Today (scripted) | Grounded mode (new) |
|---|---|---|
| Hearing person asks | speech -> `DemoQuestionMatcher` (+ Gemini `pick()` when unsure) | same, reused unchanged |
| What the question expects | the scripted answer | an **answer slot**: `program`, `department`, `name`, `section`, `place`, `subject`, `yes_no`, `free` |
| Recognition during the answer | word model paused; letters only for `{spelled}` | the slot picks the mode: spelled slots start in FINGERSPELL, the others in WORD; the existing mode switch still works; **the word model is not paused** |
| CURRENT SIGN | the script's words, paced by strokes | what the models read: the letters as read, the committed words |
| Choosing the answer | `answers[0]` or Gemini writes one | phone ranks known values against the evidence; Gemini picks among those candidates using the question and conversation; ambiguous -> the signer confirms |
| The sentence | scripted | the question's **answer frame** ("My course is {program}.") filled with the confirmed value; free answers go through the existing sentence builder (prompt_v2 + `GroundingValidator`) |
| Screen | MESSAGE, no evidence | RECOGNIZED with the signed line ("Signed: C-R-I-M-N-O-L-G-Y") and an "AI read this as Criminology" line; alternatives as chips |

The scripted mode stays as it is, selectable in Settings, as the fallback for a bad day.

## 2. How fingerspelling, word recognition and the LLM work together

One signer turn, in order:

1. **Question -> slot.** `topics_v3.json` gives every question a `slot` and a `frame`. The question matcher
   already works; only the answer changes.
2. **Evidence.** During the answer the controller collects:
   - the fingerspelling reading (`spellingUpdate()`, Live engine: letters plus spaces);
   - the committed words with their top-5 (`RecognitionEvidence`, already produced by
     `LiveWordSession.commit()`; needs one new hook from `RecognitionActivity` to the controller).
3. **Phone ranking (offline, always runs).** A new pure `SpellingRanker` compares the letters read with the
   slot's known values in a new `campus_v1.json` (programs, departments, campus places, subjects, each with
   abbreviations and aliases). Weighted edit distance, cheaper for letter pairs the fingerspelling model
   confuses (M/N, A/S/E/T, U/V/R, K/V, G/H, D/Z). Word slots: the committed gloss must be one of the slot's
   allowed glosses (for `place`: SCHOOL, HOME, HOUSE, OFFICE, HOSPITAL1, RESTAURANT, SHOP1, ROOM, WORK, ...),
   top-5 alternatives allowed with the same bounds as `PhraseMatcher`.
4. **LLM interpretation (online, optional).** Only when the phone has two or more close candidates, or an
   off-list reading. One structured Gemini call (reusing `GeminiQuestionPicker.post()`, with the existing
   `llmFallback` hedge if wanted) gets: the question, the last turns, the raw evidence, the candidates. Its
   reply is constrained by a JSON schema enum: `choice` = one candidate id, `letters` (keep what was read) or
   `none`; `confirm` = true/false. It cannot write a value that is not a candidate. One exception, for names
   and off-list courses: a `cleaned` value is allowed only if it passes the existing
   `DemoAnswerValidator.value()` rule (keeps every letter read, in order, same first letter) and it always
   asks the signer to confirm.
5. **Sentence.** The phone fills the frame with the value. The frame wording comes from the question, not
   from the signer, so the screen labels it as inferred. `free` slots use the sentence builder exactly as the
   normal (non-demo) flow does, with the hearing person's question as context.
6. **Confirm or correct.** Sure -> the sentence shows and auto-say counts down as today. Not sure -> up to 3
   chips (for example "Criminology", "Chemistry", "C-R-I-M-N-O-L-G-Y as read") in the existing
   `possibleRepliesGroup`, and auto-say waits (`AutoSay.update(ready = false)`) until the signer taps one.
   "Use signed" (existing chip) says the raw letters or words instead.

Example A, "What is your course?" -> FINGERSPELL -> reading `CRIMNOLGY` -> ranker: Criminology (1 deletion
away, clear lead) -> sure -> "My course is Criminology." with "Signed: C-R-I-M-N-O-L-G-Y" under it.

Example B, "Where are you going?" -> WORD -> committed `GO`, then a place. LIBRARY is **not** one of the 236
words (see section 4), so the signer fingerspells `LIB` (or `LIBRARY`) -> ranker: Library -> "I'm going to the
library." If the place is in the vocabulary (`SCHOOL`, `HOME`, `OFFICE`, `RESTAURANT`), no spelling is needed.

## 3. Different courses, departments and year levels

- **Data, not code.** `assets/guided_demo/campus_v1.json` lists programs, departments, campus places and
  subjects, each with aliases: `{"id": "criminology", "name": "Criminology", "aliases": ["BS Criminology",
  "BSCrim", "CRIM"], "department": "College of Criminal Justice Education"}`. The group fills it with their
  own university's list (about 30-50 programs). Adding a course is an edit, not a release of new logic.
- **Off-list answers still work.** A course that is not listed shows the letters as read, cleaned only under
  the "keeps every letter" rule, and always asks to confirm. Nothing is invented.
- **Abbreviations.** Signers often spell BSIT, CRIM, HM, ED. Aliases cover them; 2-3 letter codes always
  ask to confirm (see section 5).
- **Year level, section number, room, time: no model reads numbers.** The word vocabulary has only ONE, and
  the fingerspelling model has A-Z only, no digits. For these slots the honest option is chips
  (1st / 2nd / 3rd / 4th year) the signer taps, labelled "chosen by the signer", never "recognized". Section
  letters (the "B" in 3B) can be fingerspelled.
- **Department** can also be derived from a confirmed program (the list holds it), shown as inferred.
- The persona in `topics_v2.json` is not used in grounded mode: answers come from the signer only.

## 4. What the existing models can really do

Word model (AppHear Live, `mpn_mean2`, 236 words + `_none`). School-related words that ARE in the vocabulary:

SCHOOL, STUDENT, TEACHER, TEACH2, BOOK, READ, WRITE, PAPER, COMPUTER, ROOM, OFFICE, HOME, HOUSE, WORK,
HOSPITAL1, RESTAURANT, SHOP1, LUNCH1, BREAKFAST1, EAT1, DRINK2, TIME, HOUR, DAY, WEEK, MONTH, YEAR, TODAY,
TOMORROW, YESTERDAY, MORNING, AFTERNOON, NIGHT1, NOW, NEXT, FIRST, LAST, GO, COME, LEAVE, WAIT,
MEET, FRIEND, HELP, NEED, WANT2, LIKE, KNOW, DONTKNOW, BUSY, TIRED, SICK, HARD, EASY, YES, NO, WHERE, WHAT1,
WHO, WHEN, WHY, HOW1, WHICH, YOUR, OUR, WE, US, YOU, HELLO, BYE, PLEASE, SORRY, INTRODUCE.

NOT in the vocabulary (must be fingerspelled, chosen by tap, or left out): LIBRARY, CLASS, CLASSROOM, COURSE,
PROGRAM, SUBJECT, SECTION, DEPARTMENT, NAME, LEARN, STUDY, TEST/EXAM, PROJECT, CANTEEN, BATHROOM/CR,
PROFESSOR, MATH, SCIENCE, ENGLISH, ME / I / MY, THANK-YOU, numbers TWO and up.

Consequence: the "Where are you going?" + LIBRARY sign example cannot work as a word sign. It works by
fingerspelling, or with in-vocabulary places. Adding LIBRARY or CLASS to the word model is a retraining
project (data + V4 fine-tune + parity), not something for the next evaluation.

Fingerspelling (AppHear Live A-Z engine, FSboard-trained, held-letter CER about 10.5 % on held-out signers;
V3's old engine about 40 %). It outputs committed letters; it does not expose per-letter alternatives today,
so the ranker uses a fixed confusion table first (from the held-out eval outputs in
`I:\AppHearLive\work\fingerspell`).

LLM (Gemini `gemini-3.5-flash-lite` via the Interactions endpoint, 4 s timeout, plus the optional
`llmFallback` model). Good at: deciding between close candidates using the question ("course" vs
"department" lists), mapping abbreviations, understanding a loosely worded question. Not trusted to: add
content, choose numbers, or write the signer's answer.

## 5. Accuracy limits (say these in the presentation)

- **Spelled words.** At about 10 % letter errors, an 11-letter word like CRIMINOLOGY comes out exactly right
  only about 30 % of the time (0.9^11). Matching against a 30-50 entry list should recover most long words;
  this is an estimate and must be measured (step 1 gate). Short codes (IT, CS, HM) are fragile: about 20 %
  chance of one wrong letter, and a wrong letter makes another valid code. Always confirm them.
- **Words.** DEV streams: 77.5 % correct natural signing, 60.8 % back-to-back, 9-12 % wrong words, measured
  cross-signer offline. On the Redmi only a handful of words were checked live (HELLO, SLEEP, SEND, TIRED,
  GOOD, HOT). 10-13 fps; 6-8 fps was seen while the demo answered.
- **Coverage.** Many campus words are outside the vocabulary (section 4). Numbers are not recognized at all.
- **Names.** Unknown names cannot be checked against a list; the screen shows the letters read and the
  signer confirms. Names go to Gemini (letters only, `store=false`); say so when asked about privacy.
- **Network.** Without internet the phone ranking still works; only the LLM tie-break is lost.
- **Language.** The fingerspelling model learned ASL fingerspelling (FSboard); FSL fingerspelling is very close
  but not identical. The words are ASL (V4 vocabulary).
- **Honest wording for the panel:** "recognition reads the letters and signs; the AI interprets them using
  the question; when it is not sure, the signer confirms." Not "the AI understands sign language".

## 6. Recommended approach and priorities

Simple over clever. Each step ships behind a flag (`-PguidedDemoGrounded=true` plus a Settings choice
"Demo answers: Scripted / From signing") and is checked offline before the phone.

**Step 1 (first, demo-able, about 2 days): spelled slots.** Course, department, name, section letters.
- Pure Kotlin, new `demo/GroundedAnswers.kt`: `AnswerSlot`, `CampusList` (loads `campus_v1.json`),
  `SpellingRanker`, frame filling, the `Interpretation` result (detected, inferred value, alternatives, sure).
- `GeminiQuestionPicker.interpret()`: one enum-constrained call, reuses `post()`.
- `GuidedDemoController`: a grounded branch in `showSignerMessage()`; `holdsWordModel` false in grounded mode;
  writeAnswer/fillValues not called.
- `ConversationSheetBinder`: grounded mode draws like normal recognition (RECOGNIZED heading, signed line,
  "AI read as ..." line); `possibleRepliesGroup` shows up to 3 alternatives; auto-say waits for a tap when
  not sure.
- `topics_v3.json` (slot + frame per question), `campus_v1.json` (draft, group edits).
- Offline gate: unit tests plus a small replay set of readings (synthetic noise from the confusion table, and
  real phone readings from earlier logs). Pass: correct top-1 >= 80 % on lists, correct in top-3 >= 95 %,
  **wrong-and-sure <= 2 %**. Then the phone check (section 7).

**Step 2 (about 1 day): "Where are you going?" and other word slots.** `place` slot: WORD mode, in-vocabulary
place glosses or fingerspelled campus places; frame "I'm going to the {place}." Needs the top-5 evidence hook
from `RecognitionActivity` (byte-safe edit). Also `yes_no` (YES / NO signs).

**Step 3 (small): free answers and numbers.** Unlisted questions: the signer signs freely and the existing
sentence builder writes the sentence (no persona). Year level, room, time: tap chips labelled "chosen by the
signer".

**Later, not for the next evaluation:** per-letter alternatives from the fingerspelling engine; LIBRARY,
CLASS, NAME, LEARN and number signs in the word model (retraining); confirming with the YES sign instead of
a tap.

## 7. Where to build it, and the phone check

- New branch and worktree from `claude/recognition-live-deploy-4c4232` @ 8155646d (Live words and
  fingerspelling are only there). That branch, the demo worktree `I:\AppHear-Conversation-Claude\worktree`,
  Codex and V4 worktrees are not modified. The code is engine-neutral (it reads the same
  `FingerspellSnapshot` and words), but the accuracy above needs the Live engines.
- Build with `I:\AppHear-LiveDeploy\build-lab.ps1` and the Live Lab flags + `-PguidedDemoGrounded=true`;
  install as `com.example.apphear.livelab` only, never over `conversationlab`.
- Phone check per step: course with 5 different programs (long and short codes), one off-list course, a
  name, "Where are you going?" with HOME / SCHOOL and a spelled LIB; each must show the signed evidence, the
  inferred sentence, and confirm chips when unsure; scripted mode still works unchanged; no network -> the
  phone ranking alone still answers.
- Repo is public: no API keys, model weights or signer recordings in git. `RecognitionActivity.kt` and
  `context/progress-tracker.md` are edited byte-safely (mixed line endings).

## 8. Decisions needed from the user

1. Build grounded mode on the Live Lab app (recommended; best fingerspelling), or on the demo app's old
   engine (40 % letter errors)?
2. Who fills `campus_v1.json` with the university's real programs, departments and places?
3. Year level / room / time: tap chips (recommended), or leave these questions out of the grounded demo?
4. Keep the scripted mode in Settings as a fallback for the evaluation day? (recommended: yes)

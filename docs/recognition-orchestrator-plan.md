# Recognition orchestrator: words, fingerspelling and the LLM (design, 2026-11-11)

Status: ANALYSIS AND DESIGN ONLY. No code changed. Waiting for the user to confirm before step 1.
Supersedes the answer logic in `docs/guided-demo-grounded-plan.md` (that plan's findings stay valid; the
grounded demo becomes one user of this orchestrator instead of its own path).
Code read: `claude/conversation-flow-ux` @ 52e90459 (V3) and, read-only, `claude/recognition-live-deploy-4c4232`
@ 8155646d (AppHear Live words + fingerspelling in V3, "Live Lab").

## 1. How decisions are made today

**Mode (word vs fingerspelling)** - `coordination/RecognitionCoordinator` + `assets/recognition_coordination_policy.json`:

- Only the hearing person's question decides. Regex rules classify it as NAME, PLACE or SPELL
  ("what's your name", "where are you from", "how do you spell ..."). Any other question stays in WORD.
- The switch to FINGERSPELL happens only when the word engine is idle, no usable hand is in view and the
  signer has not started answering. After the spelling is confirmed (SAY IT), the mode goes back to WORD.
- The mode pill is a manual override for the rest of the turn.
- **Nothing looks at the hands to tell spelling from signing.** The two engines never run together
  (`fingerspellOwnsFrames`): in FINGERSPELL mode the word engine sees nothing, and the reverse.
- Fingerspelled words do not join the WORD sentence (open decision 3 in the integration plan, section 9).

**Word recognition** (Live engine): MediaPipe hands + pose -> `SignSegmenter` (stillness 130 ms, max 2.5 s)
-> V4 word model (236 words + `_none`) -> `CommitGate` (drops `_none`, repeats) -> top-5
`RecognitionEvidence` -> `SentenceBuilder` -> RECOGNIZED. An unknown sign ends as `_none` or a wrong word.
Nothing records that "a sign was made here but not understood".

**LLM** (Gemini `gemini-3.5-flash-lite`, optional `llmFallback` hedge):

| Use | When | What it does | Grounding |
|---|---|---|---|
| Context Assist (`contextassist/`) | each hearing turn | predicts 3-5 likely replies with anchor glosses; orders hints; may swap a word for its top-5 alternative | `PhraseMatcher` bounds, strong |
| Sentence assist (`sentenceassist/`, prompt_v2) | each change of signed words (400 ms debounce, 2+ signs) | signs -> one English sentence | `GroundingValidator`: no unsigned content words, 1 inferred pronoun; prompt_v3 failed its gates |
| Guided demo v2 | each demo question / answer | picks the question; **writes answers and fills values from a persona** | weak: this is the invention the instructor saw |

The LLM never sees fingerspelled letters, never sees recognition confidence beyond top-5, and never
knows what kind of answer the question expects. It is used as a sentence polisher, not as an interpreter.

## 2. Target: who is responsible for what

| Layer | Responsibility | Never does |
|---|---|---|
| **Recognition models** (Live words, Live A-Z letters) | produce evidence: word segments with top-5 and `_none` score, letters with confidence, timing, hands in view | decide meaning |
| **Orchestrator** (on the phone, deterministic, testable) | knows what the question expects; decides which engine's output counts for each segment; assembles the turn's evidence; resolves spelled words against known school values; decides what must be confirmed | call the network on the critical path; invent text |
| **LLM** (one call per signed turn) | interprets the whole turn with the question and conversation: chooses among candidates, joins words and spelled parts into one sentence, proposes a fill for a gap, flags what it is unsure about | add facts, numbers or words without evidence; overrule the validator |
| **Signer** | confirms or corrects anything marked inferred or uncertain | - |

## 3. The orchestrator, step by step

### 3.1 Expectation from the question

Extend the existing regex classifier (same file format, same fillers) from NAME/PLACE/SPELL to answer types:
NAME, PLACE, SCHOOL, PROGRAM (course), DEPARTMENT (college), YEAR, SECTION, SUBJECT, TIME, YES_NO, FREE.
The answer type is a **prior**, not a script: it chooses the starting engine and which list of known values
the resolver uses. Gemini's existing question matcher is the fallback for unclear questions.

### 3.2 Spelling or signing: run both, arbitrate per segment

Both engines already read the same MediaPipe landmarks. The fingerspelling static model is a small
per-frame classifier (42 inputs); the word model runs once per segment. So both can run at once, and the
orchestrator decides per segment instead of per turn:

- **Spelling segment:** one dominant hand, the wrist stays roughly in place while the handshape changes,
  and the letter stabilizer commits 2+ letters. The word model usually says `_none` or low confidence here
  (to be measured, step 2).
- **Word segment:** the wrist travels or two hands move, the segment ends by stillness, and the word model
  commits a non-`_none` word.
- **Unclear:** keep both readings for the turn; the resolver and the LLM see both.

Order of trust: the manual mode pill > what the hands show > the question's expectation. The current
question-based switch stays as a fallback while arbitration is measured. If running both costs too much on
the Redmi (now 13-14 fps in one mode), fingerspelling runs only after the expectation says a spelled answer
is likely or the word model returns `_none` with one hand held up.

### 3.3 Turn evidence

One ordered list per signer turn, shown live on CURRENT SIGN and handed to the resolver and the LLM:

- `Word(gloss, top5, confidence)`
- `Spelled(letters, per-letter confidence)`
- `Gap(duration)`: a sign was made but nothing committed (`_none` or below the gate). This is how the system
  admits "a word outside the vocabulary was probably signed here".

Turn end = the existing rest rule (hands down about 1 s) or SAY IT.

### 3.4 Resolver (on the phone, no network)

- **Spelled parts:** compare the letters with the list for the expected type (programs, colleges, schools,
  places, subjects, names already said in the conversation) using an edit distance that is cheaper for
  letter pairs the model confuses (M/N, A/S/E/T, U/V/R, K/V, G/H, D/Z; table from the held-out eval) and
  that knows abbreviations (BSIT, CRIM, BSHM, CCMS). Result: 0-3 ranked candidates and a margin.
- **Words:** low-confidence words keep their top-5 alternatives (integration plan section 5, item 1).
- Works without the internet. With one clear candidate, the LLM is not needed for that part.

### 3.5 LLM interpreter (one call per turn)

Input: the question, the last turns, the evidence list with confidences, the resolver's candidates, and only
the slice of school context that fits the expected type (about 60 programs is about 600 tokens, not the
whole file). Output (JSON schema, enums where possible):

- per spelled part: `choice` = a candidate id, `letters` (keep as read), or a `cleaned` spelling;
- per gap: `unknown`, or a suggested word marked `inferred`;
- the sentence, built from those parts;
- `confirm` = the parts the signer must check.

**Phone-side validation** (extend `GroundingValidator`; its rules already match this): every content word
must come from a detected word (lexicon form), a chosen candidate or cleaned spelling for a spelled part, or
a word of the question frame ("course", "year"). A `cleaned` spelling must keep the first letter and stay
within an edit budget of the letters read (about 30 % of their length, confusion-weighted), so CRIMNOLGY ->
Criminology passes but CRIMNOLGY -> Chemistry does not. Gap fills and numbers are always `inferred` and always
need confirmation. A rejected reply falls back to the resolver result; a timeout (4 s) does too.

### 3.6 What the signer sees (inside the Unified Conversation UX)

RECOGNIZED shows the sentence; the line under it shows where each part came from:

- **detected** (plain): words and letters the models read - "Signed: GO  L-I-B";
- **corrected** (underlined): a spelling matched to a known value - "L-I-B -> Library";
- **inferred** (highlighted, needs a tap): anything the LLM supplied for a gap.

Uncertain parts show up to 3 chips in the existing reply-chip row. Auto-say waits while anything inferred is
unconfirmed (`AutoSay.update(ready = false)`); "use signed" (existing chip) says the raw words and letters.

### 3.7 Continuous signing and uncertainty

- Segmenting stays in the Live `SignSegmenter`; back-to-back signing is the weak case (60.8 % vs 77.5 %
  natural on DEV). The orchestrator does not hide this: low confidence becomes alternatives or a gap.
- CURRENT SIGN shows evidence as it arrives (words, letters being held); the LLM runs once at turn end, so
  there is no flicker and one call per turn.

### 3.8 Example turns

- "What course are you taking?" -> PROGRAM -> the signer spells C-R-I-M-N-O-L-G-Y -> resolver: Criminology
  (Mabini Colleges, BS Crim.) clear -> sentence "I'm taking Criminology." -> corrected part underlined.
  UCN does not offer Criminology, so a list of several schools matters (section 5).
- "Where are you going?" -> PLACE -> `GO` + spelled L-I-B -> Library -> "I'm going to the library."
  (LIBRARY is not one of the 236 words; spelling it is the realistic path.)
- "What did you eat?" -> FREE -> `EAT1`, `Gap`, -> the LLM may suggest "lunch" only as inferred; the signer
  taps it or the gap stays "[?]". The sentence is never completed silently.

## 4. Getting past the 236-word vocabulary without scripts

1. **Spelling is the open vocabulary.** Deaf signers already spell names, courses and unknown words. With
   both engines arbitrated per segment, spelling works mid-sentence without a mode switch.
2. **School context turns noisy letters into the right word** (resolver + LLM), always visible as corrected.
3. **Gaps are honest.** An unknown sign is a gap the LLM may fill only as a confirmed suggestion.
4. **Context Assist's predicted replies** (already built) become candidates for the whole turn: if the
   evidence matches a predicted reply's anchors, it is offered as a chip, never said on its own.
5. **Grow the vocabulary from use:** log gaps (with the question type) to see which signs are missing most
   (LIBRARY, CLASS, NAME, LEARN, numbers) for the next training round. Retraining is outside this plan.

Hard limits: numbers (only ONE is a word, the letter model has no digits), and words that are both outside
the vocabulary and not spelled. These stay "chosen by the signer" chips or gaps.

## 5. School context (verified 2026-11-11)

Stored as data (`assets/context/school_cn_v1.json`, a draft the group checks), used only to rank and explain
evidence, never as an answer by itself.

**University of Camarines Norte (UCN)**, formerly Camarines Norte State College, converted by RA 11399
(2019). Site now `ucn.edu.ph` (`cnsc.edu.ph` did not resolve). Colleges, from the ucn.edu.ph college pages:

| College | Campus | Undergraduate programs |
|---|---|---|
| CAS - Arts and Sciences | Main, Daet | BS Development Communication, BS Applied Mathematics, BS Biology, BS Psychology (new), AB English Language Studies, AB History, AB Sociology |
| CCMS - Computing and Multimedia Studies (formerly ICS) | Main, Daet | BSIT, BSIS (Information Systems) |
| CBPA - Business and Public Administration | Main, Daet | BPA, BSHM, BSA (Accountancy), BSOA, BS Entrepreneurship, BSBA (Business Economics, Marketing Mgmt, HRM, Financial Mgmt) |
| CoEng - Engineering | Main, Daet | BS Civil, BS Electrical, BS Mechanical Engineering |
| CoEd - Education | Abaño, Daet | BSEd (English, Filipino, Math, Science, Social Studies), BEEd, BTLEd, BPEd |
| CANR - Agriculture and Natural Resources | Labo | BS Agriculture (Crop, Animal Science), BS Environmental Science, BS Agricultural and Biosystems Eng., Bachelor of Agricultural Technology |
| CFAST - Fisheries, Aquatic Sciences and Technology (formerly IFMS) | Mercedes | BS Fisheries |
| COTT - Trades and Technology (formerly CNSAT) | Jose Panganiban | BTVTEd (Garments, Food Service, Automotive, Electrical), BS Industrial Technology (Automotive, Electrical, Computer, Electronics) |
| Entienza campus | Sta. Elena | BSEd (English, Math), BEEd, BS Entrepreneurship |
| Graduate School | Main | MAEd, MBA, MPA, doctorates (EdD, DBA, DPA) |

Academic terms (CNSC Student Manual on ucn.edu.ph, an older CNSC edition): two semesters of 16-18 weeks plus a six-week summer session (the manual's June/November/April start months may be out of date); freshman / sophomore /
junior / senior (1st-4th year); three-digit course numbers (year level, semester, order); offices: Office of the
College Registrar, OSSD (student services, counseling and testing, student housing), College Library,
guidance; school uniform, PE and NSTP uniforms, ID requirement; Supreme Student Council; admission test
CNSC-CAT; petition classes; TOR. Section naming (e.g. "BSIT 3B") is not stated: the group confirms it.

**Other schools in Camarines Norte (students may not be from UCN):**

- **Mabini Colleges, Daet** (mabinicolleges.edu.ph): BSA, BSBA (Operations, Financial Mgmt), **BS Criminology**,
  BS Entrepreneurship, BSN (Nursing), BA Communication, BSEd (English, Math, Filipino, MAPEH, Social Studies),
  BS Computer Science, BEEd (Content, SPED, Pre-School), BECEd, BSNEd, BCAEd, BPEd, Diploma in Midwifery.
- **La Consolacion College, Daet** and **Our Lady of Lourdes College Foundation, Daet**: exist per secondary
  sources; program lists not verified (official pages not found). The group fills these in.

Common campus conversations to support (question types): name, school, course, college, year, section,
next class / subject, room or building, where going (library, canteen, registrar, clinic, OSSD, gym), exams
(midterm, finals), enrollment, ID, uniform, NSTP, org events.

## 6. Recommended direction and priorities

Simple first; each step behind a flag, offline gate before the phone (AGENTS.md rules). Build on a new branch
from `claude/recognition-live-deploy-4c4232` (only that branch has the Live engines); never modify that branch,
the demo worktree, Codex or V4 worktrees.

**Step 1 (2-3 days, demo-able): evidence + resolver + one LLM call + the three-level display.**
Expectation from more question types (regex file only); spelled words join the sentence; resolver with the
school file; `TurnInterpreter` (one Gemini call, schema, extended `GroundingValidator`); detected / corrected /
inferred line and confirm chips; the grounded demo uses this path (no persona answers). Mode switching stays
question-based + pill. Gate: replay of spelled course names (synthetic noise from the confusion table + real
phone readings): right in top-3 >= 95 %, **wrong and not flagged <= 2 %**.

**Step 2 (1-2 days): both engines at once + per-segment arbitration.** First an offline check on held-out
landmarks: how often the word model says `_none` on spelling and the letter model commits on word signs.
Then phone fps. Only if both pass does arbitration replace the question-based switch.

**Step 3 (1 day): gaps.** `Gap` evidence, LLM gap suggestions as confirmed-only chips, gap log for training.

**LLM cost and latency:** at most 2 calls per exchange (Context Assist after the hearing turn, the interpreter
at the end of the signer turn). Today sentence assist can call several times per turn and the demo starts a
`writeAnswer` call in parallel with every unclear question even when the match then succeeds; both go away.

## 7. Accuracy limits to state plainly

- Words: 77.5 % natural / 60.8 % back-to-back on held-out DEV, 9-12 % wrong; few words checked on the phone.
- Letters: about 10.5 % held-letter CER on held-out signers; an 11-letter word is exactly right about 30 % of
  the time before matching; 2-3 letter codes are fragile and always confirmed.
- Arbitration accuracy is unknown until step 2's offline check.
- The LLM can rank and phrase; it cannot see the hands. Anything it adds beyond the evidence is shown as
  inferred and needs the signer.
- No numbers; the vocabulary misses LIBRARY, CLASS, NAME, LEARN, ME/MY, THANK-YOU.

## 8. Decisions for the user

1. Step 1 on the Live Lab engines (recommended) or the old demo engine?
2. Fingerspelled words join the WORD sentence (recommended: yes, needed for mixed answers).
3. Who checks the school file (UCN section names, other schools' programs)?
4. Keep the scripted demo as a Settings fallback for the evaluation (recommended: yes).

## 9. Step 1 implemented (2026-11-11, branch `claude/recognition-orchestrator-step1`)

Branch from `claude/recognition-live-deploy-4c4232` @ 8155646d (Live words + Live fingerspelling). Flag
`-PturnInterpreter=true` (needs `conversationFlowV2`); off = no change.

What a spelled answer does now:

1. The hearing person's question is classified by the coordination rules, extended with PROGRAM, COLLEGE,
   SECTION and SUBJECT (`recognition_coordination_policy.json`); these questions switch to FINGERSPELL like
   NAME and PLACE do. PLACE questions are refined to SCHOOL / DESTINATION / PLACE by their words.
2. The letters settle (0.9 s) -> `SpellingResolver` compares them with `assets/interpret/school_cn_v1.json`
   (UCN and Mabini Colleges programs, UCN colleges, CN schools, the 12 towns, campus places). Costs follow the
   Live engine's held-out errors (I/J swaps, a stray first letter, missed letters).
3. Clear match -> shown at once, no AI call. Unclear -> the closest match is shown marked "check at SAY IT", and
   one Gemini call (llmFallback hedge) picks among the matches, keeps the letters, or gives a cleaned spelling
   that must stay within the same letter budget (`SpelledAnswerCheck`). Names and section letters never go to
   the AI.
4. RECOGNIZED shows the sentence ("I'm taking Criminology."), the line under it what was signed and what was
   inferred ("Signed: C-R-I-M-N-O-L-G-Y · matched: Criminology · BS Criminology · Mabini Colleges"), and the
   existing use-signed chip.
5. SAY IT opens the existing spelling confirm dialog, now as a choice: the suggestion, other matches, or the
   letters as signed. The chosen sentence is said and stays in the conversation.

Changed from the plan: spelled words do not yet join a WORD sentence (that needs both engines running at once,
step 2), and the guided demo is unchanged. To show this, run the conversation with the demo off.

Offline gate (`SpelledAnswersTest`, synthetic errors slightly worse than the measured held-letter CER):
program names n=925: right first 99 %, in top 3 99 %, sure 91 %, wrong and sure 0.0 %; abbreviations n=450:
in top 3 95 %, wrong and sure 0.2 %. Limits: synthetic errors only; the engine reads natural (unheld)
fingerspelling at about 98 % letter errors, so the signer must hold each letter.

Phone checklist (Live Lab APK, demo off, mic on):

- [ ] "What course are you taking?" -> FINGERSPELL by itself; spell CRIMINOLOGY (one letter missed is fine)
      -> "I'm taking Criminology." with the Signed line; SAY IT lists it first; it is said.
- [ ] Same question, spell IT -> "check at SAY IT"; SAY IT offers Information Technology, Information Systems, I-T.
- [ ] Spell a course not in the file -> letters kept (or an AI spelling marked check); nothing else invented.
- [ ] "Which college are you in?" -> CCMS; "Where are you going?" -> L-I-B -> library.
- [ ] "What is your name?" -> the letters as signed, no AI call (logcat `AppHearInterpret`).
- [ ] Airplane mode: the phone match still appears; no crash.
- [ ] Use-signed chip -> SAY IT says the letters as before.

## 10. Step 2 (part 1): the app notices fingerspelling by itself (2026-11-11)

Offline study first (`tools/orchestrator/arbitration_study.py`, result
`I:/AppHear-Orchestrator/evidence/arbitration_study.json`). Held-out signers only; thresholds fitted on one half of
the signers, numbers below from the other half (172 FSboard DEV phrases, 477 word signs from the 236-word DEV clips;
FSboard has no body pose, so the word model itself was not run on spelling):

| Detector | Held-letter spelling found | Natural-speed spelling found | False alarms on word signs |
|---|---|---|---|
| letter engine commits 2+ letters in 3 s | 100 % (median 2.2 s) | 8 % | 6.5 % natural / 18 % back-to-back |
| hand stays in place (wrist <= 0.6 hand sizes in 1 s) while its shape changes | 100 % (1.8 s) | 99 % (0.6 s) | 11 % / 8 % |
| **both** (used) | **99 % (2.4 s)** | 6 % | **0.4 % / 0.6 %** (0.2-0.4 per minute) |

The letter engine also commits 8-12 junk letters per minute while words are signed, so its letters are used only as
a signal in WORD mode, never shown.

Built (flag `turnInterpreter`): `live/fingerspell/SpellingSpotter` (Kotlin twin of the "both" detector). In WORD
mode the Live fingerspelling runtime watches every frame (`FingerspellOwner.watch`, no snapshots published); when
spelling is noticed the coordinator switches to FINGERSPELL (`RecognitionCoordinator.spellingSeen`, timeline
`mode_spelling_noticed`) and the letters already read are kept. A mode chosen by hand blocks it for the rest of that
hearing turn; it never runs during a guided demo. Step 1's interpretation then applies as before.

Not yet: switching back to WORD by itself (SAY IT or the pill do it), spelled words joining a WORD sentence, and a
"hold each letter" hint when the hand looks like natural-speed spelling (the hand-only detector finds 99 % of it).
No Python/Kotlin parity fixture for the spotter yet (logic mirrored by hand, unit-tested).

Phone checklist addition:
- [ ] Demo off, WORD mode, no question: hold L, I, B in one place -> FINGERSPELL by itself within about 3 s, the
      letters already held stay.
- [ ] Sign HELLO, GOOD, TIRED, HOT back to back for a minute: no switch to FINGERSPELL.
- [ ] Tap WORD on the pill, then spell: no automatic switch until the next question.

## 11. The team's Q&A bank (2026-11-11)

Source: "AppHear Question and Answer Bank: University Conversations" (team document; 560 questions in 19 sections, answer
templates with placeholders, and a dictionary saying which values are fingerspelled F, number-signed N or word-signed W).

How it is used, without changing the design (answers still come only from what the signer signs):

- **Question kinds.** Every question whose answer the dictionary marks as fingerspelled now gets an answer kind:
  names (nickname, adviser, professor, dean, registrar, classmate, leader, group members), program (+ "and year
  level"), college/department, section, subjects (taking, difficult, next class), address / hometown / where the
  university is, the university's name, and meeting places ("Where do we meet?"). 53 of 560 questions; the rules
  are in `recognition_coordination_policy.json`, so these questions also switch to FINGERSPELL by themselves.
- **No false switches.** The other 507 questions (greetings, numbers, dates, times, yes/no, word-sign answers) must
  never switch to fingerspelling: `SpelledAnswersTest.teamQuestionBankKinds` checks all 560
  (`src/test/resources/interpret/qa_bank_university_v1.json`, questions only, with the dictionary's example values).
- **Sentence words from the question.** "Who is your adviser?" + spelled ANA -> "My adviser is Ana."; "Who is the
  registrar?" -> "The registrar is Ana."; "Where do we meet?" + L-I-B -> "At the library.".
- **Known values.** The dictionary's fingerspelled campus places (main building, faculty room, auditorium, bookstore,
  printing shop, main gate, guard house, lost and found, bulletin board) and subject examples (Rizal, Programming,
  Statistics) were added to `school_cn_v1.json`.

Not used: the answer templates are never said for the signer, and N / W slots (numbers, dates, times, word signs
outside the 236-word vocabulary) are not interpreted; the bank's own testing notes (Part 4) suit the phone checks.

## 12. Literal spelled answers by default (2026-11-15)

The user does not want the app to autocomplete what the signer spelled. Default now: a spelled answer is the
letters exactly as read, in the question's sentence ("I'm taking Crimnolgy."); no known-value matching, no AI call,
nothing to choose, so auto-say says it. The step 1 matching and AI correction stay in the code behind
`-PspelledAutocomplete=true` (off).

Other places that change or add to what the signer signed (not changed yet, user to decide):

| Where | What it does | Said aloud? |
|---|---|---|
| Sentence assist (prompt_v2) | builds a sentence from word signs; adds grammar words and at most one pronoun. Swapping a sign for a top-5 alternative is **off** in turnInterpreter builds since 2026-11-15 (user): no alternatives are offered and any reported swap is rejected; `-PsentenceSwaps=true` restores it | yes (auto-say says the AI sentence) |
| Context Assist (`contextPhraseAssist=gemini`) | after each question, Gemini predicts 3-5 likely replies, shown as a row above the sentence while signing; may show a "context supported" reply | no (display only) |
| Turn interpreter sentence frame | the words around a spelled value come from the question ("I'm taking ...", "My adviser is ...") | yes |
| Scripted demo scenarios | scripted answers; Gemini picks values ({room}, {time}) and cleans spelled names | yes (scripted mode only) |

Not autocompleting: the Live word engine (commit gate, repeat block), the Live letter engine (a held I/D followed by
the J/Z motion becomes J/Z), the spelling-detected switch, and AppHear Live's word suggestions (not used in V3).

# Avatar vocabulary v4: fingerspell less (2026-11-27)

Goal: Text-to-ASL signs common everyday, school and classroom words and phrases instead of fingerspelling them.
Plan (approved 2026-11-27): audit, proposed vocabulary in 5 phases (141 new authored signs), phrase table, production
approach and gates — https://claude.ai/artifact/XSucA9erwVBRz2sLCKxT2c (private doc). Original character only; the
New character (25 words, own rig) is unchanged.

Flag: `-PavatarVocabV4=true` (needs `-PavatarWordsV3=true`). Off = the v3 app, unchanged.

## Phase 0: text rules + synonyms (no new clips)

**Text rules** (`AslGlossRules`, used by `AslPhrasePlanner` in dictionary-sequence mode). ASL does not sign English
filler, so it is no longer fingerspelled:

| Rule | Example |
|---|---|
| contractions (with or without the apostrophe): I'm, you're, that's, what's, I'll, I've ... -> the pronoun / word; let's -> nothing. "don't", "can't" stay whole | "I'm hungry" -> I HUNGRY |
| dropped: a, an, the, am, is, are, was, were, be, been, being, to, of, at, and | "I am a student" -> I STUDENT |
| do / does / did right before a subject pronoun | "Do you want to eat?" -> YOU WANT EAT |
| word forms -> the base sign, only when the base word has a sign (plural, -ing, -ed, common irregular verbs) | "I wanted the books" -> I WANT BOOK, "went" -> GO |

Never changed: negation words (kept, fingerspelled until DON'T / NOT exist in phase 1), multi-word signs that contain
filler ("play a game"), names after "my name is" (rules stop where the name starts, so "My name is Hope" spells
H-O-P-E). Input made only of filler ("the") is spelled as before. Word order stays the English order; ASL order comes
with the phrase table (phase 5).

**Synonyms onto existing signs** (`vocab-v4.json` in `android/app/src/avatarVocabV4/assets`, applied by
`AslAvatarVocabV4`; each checked on Lifeprint):

| English | Sign | Lifeprint |
|---|---|---|
| done, finished, already | FINISH | FINISH covers over / done / already |
| nice | CLEAN | NICE and CLEAN are one sign |
| true, really | SURE | SURE uses the TRUE sign; REALLY is a version of it |
| start | BEGIN | "BEGIN or START", one sign |
| correct | RIGHT | RIGHT / CORRECT / ACCURATE (our RIGHT clip is that sense: index down onto index) |
| okay | OK | spelling variant |
| me too, same here | SAME | SAME moved between you and me |

Not added (Lifeprint does not confirm the same sign): job (own sign JOB), glad, large, kid, quick, purchase, of course.

**Removed alias:** "for" played LIKE (`like_affection_for`); FOR is its own sign. It is fingerspelled until FOR exists.

Any error in the file rejects the whole overlay (logged); the v3 catalog is kept.

### Result

Measured with the real planner (`AslVocabV4FallbackReportTest`, Original word list from the committed manifests):

| Sentence set | Words fingerspelled, before -> phase 0 | Sentences with any fingerspelling |
|---|---|---|
| everyday / school / classroom (364, `src/test/resources/avatar_vocab_v4/`) | 44.3 % -> 25.5 % | 84.1 % -> 63.7 % |
| guided-demo sentences already in the app (776, held out) | 52.2 % -> 30.1 % | 92.7 % -> 83.8 % |

Most spelled after phase 0: can, it / there / that, for, on, sign, test, question, library, exam, subject, will -- the
phase 1-3 signs. "for" is now spelled (8 / 24 times) instead of playing LIKE; FOR joins phase 1.

Tests: full unit suite 549, 8 skipped, 7 failed = the known avatar-GLB OutOfMemory tests (same as every Live Lab
branch); `AslAvatarVocabV4Test` (8) and the report test pass. APK (Live Lab combined flags + `-PavatarWordsV3=true
-PavatarVocabV4=true`, no private keys: this worktree has no key file): `I:/AppHear-AvatarVocabV4/apks/apphear-livelab-vocabv4-phase0-nokeys.apk`.
Build: `I:/AppHear-AvatarVocabV4/build-lab.ps1` (copy the round-2 GLB, sha 33cee630, into `src/avatarSignsV2/assets` first).

## Phase 1: conversation core (41 new signs, 2026-11-28)

NOT, DON'T, CAN, CAN'T, WILL (future), IX (it / this / there), THAT, WE, ALSO, FINE, LATER, NIGHT, MAYBE, WONDERFUL,
AGREE, DISAGREE, REMEMBER, FORGET, HAPPEN, PROBLEM, WORRY, CAREFUL, FUN, DON'T-KNOW, NOT-YET, WHAT'S-UP, I-LOVE-YOU,
SIGN, LANGUAGE, TALK, WITH, ABOUT, VERY, BUT, NEXT, LAST, BEFORE, AFTER, STILL, HOPE, FOR. Per sign (English forms,
reference, numbers, notes): [avatar-vocab-v4-tracker.md](avatar-vocab-v4-tracker.md).

**How they are made** (`tools/avatar_signs_v2/`): `signs_v4_p1.py` / `signs_v4_p1b.py` author each sign from its
Lifeprint (or HandSpeak) description with signkit keys; the round-2 finishing pass is unchanged. `vocab_v4.py`:
`verify` (contact / direction per key + metrics), `sheet` (front, three-quarter, face and hand close-ups),
`build` (copies the approved round-2 GLB, sha 33cee630, and appends `SIGN_<ID>_V4` actions; manifest section
`wordsV4`), `check` (every round-2 action byte-identical). New in `v4kit.py`:

- `feasible(h)`: a contact key (tip on the body) keeps its contact point and turns to the nearest orientation the
  forearm can follow from a natural elbow (the finishing pass's own elbow and wrist-limit costs, plus a winged-elbow
  term), checked against the avatar's body mesh. Without it FINE (thumb on the chest, palm left) needed a 30+ deg
  radial bend from every elbow, so the finish flattened the hand and swung the elbow out. `feasible_left` mirrors it.
- handshapes `10` (thumb up) and `4`.

Every sign was rendered and looked at (front, three-quarter, face / hand close-ups) and fixed until it read as the
sign: e.g. ABOUT (flat-O fingertips aimed by the palm normal), REMEMBER / WORRY / HOPE (hands off the face),
FOR / FORGET / DON'T-KNOW (end at chin-shoulder height, not with the forearm raised), BEFORE (right hand clearly
behind the left), neutral-space signs lifted 3-5 cm. Flagged for your judgement: FINE (fingers ~30 deg up, the wrist
limit), NOT-YET (beside the hip by nature); DON'T, WE, FUN, WORRY, HOPE, VERY had no written description on
Lifeprint / HandSpeak (authored from the standard form).

**App:** the loader reads `wordsV4` from the v2 manifest and adds the signs as words (`AslAvatarVocabV4.Word`), after
the phase-0 synonyms; any bad entry rejects the whole overlay (v3 catalog kept, logged). Removed English forms that
would mistranslate: "so", "yet", "tonight", "see you later", "sign language", "asl" (they need phrases or spelling).

**Result** (real planner, `AslVocabV4FallbackReportTest`; Original word list = clips on its own rig):

| Sentence set | Words fingerspelled: before -> phase 0 -> phase 1 |
|---|---|
| everyday / school / classroom (364) | 46.7 % -> 27.0 % -> 16.7 % |
| guided-demo sentences (776, held out) | 53.9 % -> 31.3 % -> 23.3 % |

(The phase-0 row above used a looser word list; these are the corrected numbers.) Checks: model-viewer (audit tool)
41 clean / 0 warnings / 0 errors; regression: 1105 round-2 actions identical. Review in the audit tool: filter
"new v4 only" (badge **new v4**).

## v4b: review fixes and the quality standard (2026-11-28)

Your review of phase 1: 35 OK; AFTER, AGREE, ALSO, LAST "hands / elbows through the body", CAREFUL, IX "elbows too
tucked in". Build sha 940e30bb.

**Root cause (shared, not per sign).** The finishing pass chose each elbow only for a natural wrist, preferring the
lowest elbow, and the body check only tested hand points. With the hands near the midline the hanging elbow sat in the
waist and the forearm came out of the torso. A scan of every live word clip found 40 of 273 with an elbow or forearm
inside the torso -- older v3 clips too (READ, READY, FROM, LET, TIME ...), not only the new ones.

**Fixed at the source** (`cleanup.py`, used by every authored or cleaned clip from now on):
- a torso model from the avatar's own mesh (radial outline per 1 cm slice, so the hollow between chest and side counts
  as outside) and `arm_clearance` (elbow, forearm distance to it);
- the elbow choice (`natural_elbow`) keeps elbow >= 7 cm and forearm >= 4.5 cm from the torso (`ELBOW_CLEAR`,
  `FOREARM_CLEAR`, `ARM_W`);
- `clear_arms`: after the hand / body passes, an elbow-only swing about the shoulder-wrist line where an arm is still in
  the body; the hand keeps its exact position and orientation, the wrist stays inside the anatomical limits;
- a gate in `vocab_v4.py verify` (`arm in body`: elbow < 5 cm or forearm < 1.5 cm while no hand touches the body).
The six flagged signs were rebuilt with it and their neutral-space hands moved 4-5 cm forward (elbows 6.5-9 cm,
forearms 4.5-8.7 cm clear). Intended contact (a hand on the body) is never pushed.

**Existing clips** (approved ones included): elbow-only repair where an arm actually enters the body outside a
hand-on-body contact -- 57 older clips and 13 phase-1 signs. Hands moved at most 0.15 mm (checked), wrist bend and hand
flips unchanged within a few degrees, elbow paths smooth. Repaired: any, become, bed, big, book, buy, class, clean, cold, computer, day, door, drive, evening, every, excuse_me, get, hard_solid, he_she, hour, key, learn, let, letter, little_small, mean, mean_meaning, meet_many_people, moment, money, more, most, move, old, parents, person, prefer, ready, restaurant, road, same, send, show_someone, slow, stop, table, tomorrow, use, water, week, when, which, why, world, year, you, your_yours; phase 1: not, dont, that, with, about, later, night, remember, worry, hope, whats_up, language, but.

**Non-manual markers, now standard** (`nmm.py`): every sign has a reviewed face decision -- markers from the table or
listed neutral; the build refuses a new sign without one. Markers follow the references (WH-question brows down and
head slightly back; rhetorical WHAT with raised brows; negation head shake + slight frown; affirmation nod; mouth
morphemes OO = small, CHA = big, TH in NOT-YET) and meaning-carrying faces for emotion / attitude signs, kept moderate
(weights 0.2-0.6). They ease in just before the sign and out after it; signs authored with their own head movement keep
it. Applied to 32 older clips and 16 phase-1 signs:
- affirm: sure, yes, AGREE(v4)
- careful: CAREFUL(v4)
- cha: big
- cold: cold
- concern: PROBLEM(v4)
- delight: beautiful, congratulations, WONDERFUL(v4)
- dislike: bad, wrong
- happy: happy, FUN(v4)
- neg: no, NOT(v4), DONT_KNOW(v4), CANT(v4), DONT(v4), NOT_YET(v4), DISAGREE(v4)
- oo: little_small
- pleasant: bye, hello, like_affection_for, love, please, welcome, I_LOVE_YOU(v4)
- polite: excuse_me, HOPE(v4)
- sad: sad, sorry
- th: NOT_YET(v4)
- thanks: thank_you
- tired: exhausted, tired
- unsure: MAYBE(v4)
- unwell: sick
- wh: how, what, when, where, which, who, why, WHATS_UP(v4)
- worry: WORRY(v4)
- yn: what_rhetorical

Everything else stays neutral (the hands carry the meaning). Sources: Lifeprint non-manual markers and negation pages,
HandSpeak topics 72 / 73 / 95 / 192 (links only). The references give no intensity for emotion faces: review them.

**Validation.** `vocab_v4.py check`: 1023 round-2 actions byte-identical; 82 upgraded with only arm / Neck / Head /
morph channels changed. `compare` sheets (before / after, worst-clearance frame, front and side; face close-ups)
looked at for every changed clip. Model-viewer (audit tool): the 123 changed or new clips 0 errors, 0 warnings.
Audit tool: filter "changed in v4b (arms / face)", badge **v4b**.

**Standard for every new sign** (so the same problems do not come back):
1. author from a written reference; contact keys through `v4kit.feasible`; neutral-space hands ~30-35 cm in front;
2. `vocab_v4.py verify`: no `key`, `metric`, `elbow high`, `body push` or `arm in body` flag;
3. a face decision in `nmm.py` (markers or NEUTRAL);
4. `sheet` (front, three-quarter, face, hand) and `compare` looked at;
5. `build` + `check` (approved clips byte-identical except the listed upgrades) + model-viewer 0 / 0;
6. your review in the audit tool, then `freeze` the approved signs.

## Phase 2: numbers, days, school and classroom (42 new signs, 2026-11-28)

Made with the baseline in [avatar-lessons-learned.md](avatar-lessons-learned.md) from the start: every sign passed
the quality gate before the build. Code: `tools/avatar_signs_v2/signs_v4_p2a.py` (numbers, days),
`signs_v4_p2b.py` (school, classroom). Per-sign values: [tracker](avatar-vocab-v4-tracker.md#phase-2-2026-11-28-numbers-days-school-and-classroom-42-new-signs).

- **Numbers** ONE-TEN: in front of the right shoulder, 1-5 palm back, 6-9 palm forward (new handshape `7`), TEN a
  thumbs-up with a small twist.
- **Days** MONDAY-SATURDAY: initialized handshape circling in front of the shoulder (M / T palm forward-left as
  fingerspelled, THURSDAY H pointing up); SUNDAY two open hands circling; WEEKEND = WEEK + END.
- **School / classroom** (24): QUESTION, ANSWER, TEST, HOMEWORK, STUDY, PAGE, PENCIL, LIBRARY, BATHROOM, LUNCH,
  BREAKFAST, GROUP, GRADE, SCIENCE, ENGLISH, HISTORY, COLLEGE, UNIVERSITY, PRACTICE, EXPLAIN, ATTENTION (face: focus),
  QUIET (face: shh), STAND, LATE.
- **Still fingerspelled**: PEN, BUS (Lifeprint: fingerspelled); PARTNER, PROJECT, COPY, CHECK, NOTES (no reliable
  written description); ART, MATH (drafts failed the visual review / gate).

**Pipeline additions.** The gate gained `body_in_mm` (hand points inside the avatar's mesh) and `audit_pen_mm` (the
audit tool's own torso / head check, ported to Python): ANSWER passed every earlier metric but model-viewer found a
fingertip 4 cm inside the torso; the gate now catches that before the build. `compare` uses the approved base as
"before". Audit tool: filter "new in phase 2".

**Validation.** `gate`: 42 PASS (LATE: wrist-low exception, signed beside the hip like NOT-YET). `build` on the
approved v4b base (sha 940e30bb48cbb213) -> sha c442aac8adb9; `check`: 1146 approved actions byte-identical, 42 added.
Model-viewer: 42 clips, 0 errors, 0 warnings, deepest penetration 0 cm. Front / three-quarter / side / face / hand
sheets looked at for every sign. Unit tests: 552, 0 failed, 8 skipped; assembleDebug OK (APK with no keys, not
installed). Note: the GLB tests parse the whole avatar JSON and ran out of Gradle's default 512 MB test heap with
1188 actions; the local build passes `-I I:\AppHear-AvatarVocabV4\test-heap.gradle` (test `maxHeapSize` 3 g).

## Phase 3: college / university (12 new signs + 1 synonym, 2026-11-28)

Phase 2 approved by the user (all 42 OK) and frozen: its build is the new base (`BASE_GLB` approved-p2, sha
c442aac8adb9). Code: `tools/avatar_signs_v2/signs_v4_p3.py`. Per-sign values:
[tracker](avatar-vocab-v4-tracker.md#phase-3-2026-11-28-college--university-12-new-signs).

- **New signs**: SEMESTER, LOSE (misplace), SCHEDULE, JOIN, GRADUATE, NUMBER, COST (price, fee), PICTURE (photo),
  DORM, FIRST, INTERNET (online, web), FLOOR. All from Lifeprint's written descriptions (FLOOR: its caption).
- **Synonym**: should / ought to / have to / has to -> NEED (Lifeprint: one sign).
- **Still fingerspelled**: CHANGE, BORROW (images / video only; the drafts did not read as the signs on the sheets, so
  they were not shipped); SUBMIT, RETURN, REQUIRE, DEADLINE, SUBJECT, SECOND (no written description on Lifeprint or
  HandSpeak; SigningSavvy text is members-only); ON (Lifeprint: usually left out), OR (body shift or fingerspelled).
  Professor / instructor were not mapped to TEACHER (no reference found that says they are the same sign).

**Review loop (as the pipeline says).** Gate first: SCHEDULE (forearm 1.3 cm), NUMBER (contact orientation no forearm
could follow; fixed with `feasible`), DORM (cheek contact 28 mm), CHANGE (elbow in the body) failed and were fixed.
Then the sheets: GRADUATE (no somersault, did not land), COST (struck the fingertips), PICTURE (C in front of the
eye), LOSE (fingers hanging at the belt), INTERNET (hands at chin height) were reworked; CHANGE and BORROW were dropped.

**Validation.** `gate`: 12 PASS. `build` on approved-p2 -> sha d8f006f496d8; `check`: 1188 approved actions
byte-identical, 12 added. Model-viewer: 12 clips, 0 errors, 0 warnings, deepest penetration 0 cm. Unit tests: 552,
0 failed, 8 skipped (`testDebugUnitTest --rerun`: the tests read the assets at run time, so Gradle reports the task
UP-TO-DATE after an asset-only change); assembleDebug OK (APK with no keys, not installed).

## Phase 4: feelings, needs, actions (8 new signs, 2026-11-28)

Phase 3 approved by the user and frozen: approved-p3 (sha d8f006f496d8) is the base. Code:
`tools/avatar_signs_v2/signs_v4_p4.py`; new moderate faces in `nmm.py`: `angry` (Lifeprint: the angry face is
"very important"), `pain` (HURT: the face shows how much it hurts), `bored` (kept for a later BORED).
Per-sign values: [tracker](avatar-vocab-v4-tracker.md#phase-4-2026-11-28-feelings-needs-actions-8-new-signs).

- **New signs**: ANGRY (mad; angry face), NERVOUS (worried face; "anxious" stays with WORRY), FULL, HURT (pain; pained face), SHARE,
  BIRTHDAY (pleasant face), PATIENT (be patient), PUT (place).
- **Drafted, not shipped**: EXCITED (open-8 hands rose to the face, or the wrist bent past the limit), BORED (nose),
  THIRSTY (throat), MISS (chin), REST (crossed hands on the chest): contact keys at the face / neck / chest failed
  the gate after three rounds (see the limit in the lessons doc).
- **Still fingerspelled**: SCARED, FOLLOW, BRING, HURRY, HEAD (Lifeprint images only), CONFUSED (no page), LIGHT
  (several signs, ambiguous in text), BREAK (evolving use). TOGETHER = WITH (Lifeprint): needs the WITH entry to take
  the form (follow-up).

**Validation.** `gate`: 8 PASS. `build` on approved-p3 -> sha ce566ea9cfce; `check`: 1200 approved actions
byte-identical, 8 added. Model-viewer: 8 clips, 0 errors, 0 warnings, deepest penetration 0 cm. Sheets (front,
three-quarter, side, face close-ups) looked at for every sign; ANGRY, HURT, SHARE reworked after the first sheets.
`build` now also refuses a sign whose English form another sign already owns (NERVOUS / "anxious" was caught by
the Kotlin test first). Unit tests (`--rerun`): 552, 0 failed, 8 skipped; assembleDebug OK (APK with no keys, not
installed). Fallback report (app planner, all v4 phases, 103 signs): words fingerspelled 46.7 % -> 9.6 %
(364 everyday / school sentences), 53.9 % -> 18.8 % (776 held-out demo sentences).

## Phase 5a: directional phrase clips (5 new, 2026-11-29)

In ASL these verbs show who acts on whom by their direction: "help me" is one HELP movement toward the signer, not
HELP + ME. Code: `tools/avatar_signs_v2/signs_v4_p5.py`. Per-sign values:
[tracker](avatar-vocab-v4-tracker.md#phase-5a-2026-11-29-directional-phrase-clips-5-new).

- **New clips**: HELP-ME (help me, you help me, please help me), SHOW-ME, GIVE-ME (give me, give it to me, hand me),
  ASK-ME (you ask me), I-ASK-YOU (ask you, let me ask you). Lifeprint's written directional forms; HELP and SHOW use
  the approved v3 handshapes.
- **How they play**: the English forms are multi-word aliases, matched longest first inside any sentence, so "Can
  you help me with my homework?" plays ... HELP-ME ... (unit test `directionalPhrasesPlayAsOneClipInsideASentence`).
- **Not authored**: TELL-ME, WASH-HANDS (Lifeprint images / video only).

**Validation.** Built on approved-p3 with phase 4 unchanged (phase 4 is still awaiting your review): `check` 1200
approved actions identical; against build-p4 1208 identical, 5 added -> sha 7e25a89ce59b. `gate` 5 PASS (GIVE-ME and
ASK-ME reworked: hand turn, elbow). Model-viewer, phase 4 + 5a: 13 clips, 0 errors, 0 warnings. Unit tests (`--rerun`): 553, 0 failed, 8 skipped;
assembleDebug OK (APK with no keys, not installed). Words fingerspelled (all v4, 108 signs): 9.4 % everyday / school,
18.7 % held-out demo.

## Phase 5b: yes/no-question brows (17 derived clips, 2026-11-29)

Lifeprint (yes/no facial expression, non-manual markers) and HandSpeak topic 72: a yes/no question raises the
eyebrows "near the end of" the question, eyes a little wider, head tilted forward. The player plays one clip at a
time, so the brows go on the last sign: `<id>_q` is that sign with the `yn` marker. Code:
`tools/avatar_signs_v2/signs_v4_q.py` (`vocab_v4.build_questions`).
- **Derived, not re-authored**: the approved clip's channels are reused as they are (shared accessors: the hands
  are byte-identical to what you approved); only Neck / Head (4 deg forward lean) and face weights are new. A copy is
  refused when the lean takes a hand deeper into the body than the approved clip (+3 mm, gate 10 mm).
- **Copies**: YOU, UNDERSTAND, FINISH, READY, OK, HELP, AGAIN, RIGHT, QUESTION, HUNGRY, TIRED, EAT, HERE, HARD,
  WATER, BOOK, STUDENT (the most common last signs of yes/no questions in both sentence sets).
- **App**: `wordsV4` entries with `questionOf` and no English forms (`AslAvatarVocabV4.Word.questionOf`, marker
  `yes_no_question`); `AslPhrasePlanner` swaps the last sign of a yes/no question (no WH word) for its copy.
  "Do you understand?" -> YOU UNDERSTAND(q); "I understand." and "What do you understand?" keep the plain sign.
- **Rocketbox M**: the same copy from its own approved clip (`library.py build derived`), 16 / 17 (OK: no OK clip on
  that signer yet). Its brow shapes move 5-10 mm at full weight where the Original's move 13-15 mm, so the marker
  weights are scaled per shape (`library.face_gain`, 1.5-3x, capped at 1).
- **Base**: approved-p3h = approved-p3 + the HOW fix from the second-signer review (sha 1afce1c4900f; only
  SIGN_HOW_V3 differs). Phase 4 and 5a rebuild byte-identical to build-p5.

## Phase 5c: phrase table (2026-11-29)

`AslGlossRules.PHRASES`: whole questions in the ASL order a written source gives, WH sign at the end (Lifeprint
lessons 1-5: longer WH questions "often" end with the WH sign; HandSpeak topic 73 "you name what?"). WH-first
English order is also correct ASL, so only sourced phrases change. Used inside any sentence, and only when the
catalog (this signer) has every sign of the phrase.

| English | Signs | Source |
|---|---|---|
| what is / what's your name | YOU NAME WHAT | HandSpeak topic 73 |
| where do you live / work | YOU LIVE WHERE / YOU WORK WHERE | Lifeprint lesson 2 |
| where did you learn sign (language) | YOU LEARN SIGN WHERE | Lifeprint lesson 1 |
| why are you learning sign (language / ASL) | YOU LEARN SIGN WHY | Lifeprint lesson 1 |
| why are you sad | YOU SAD WHY | Lifeprint lesson 4 |
| where does it hurt | YOU HURT WHERE | Lifeprint lesson 4 |
| where do you want to go | YOU WANT GO WHERE | Lifeprint lesson 5 |
| how do you get / come to school | YOU COME SCHOOL HOW | Lifeprint lesson 5 |
| who do you love | YOU LOVE WHO | Lifeprint lesson 4 |

The plan's other rows needed no table entry (word order already right after phase 0, e.g. HOW YOU, NICE MEET YOU)
or no source gives the order (time-first: HandSpeak topic 145 shows both orders; "TOMORROW TEST ME HAVE" is in no
source read). The validated-phrase registry (`grammar_asl.json`, LINGUISTICALLY_VALIDATED) is unchanged: it needs a
linguistic reviewer for every clip.

## Phase 6: everyday / school words (9 new signs + 4 text rules, 2026-11-29)

Chosen from the fallback report's most fingerspelled words. Code: `tools/avatar_signs_v2/signs_v4_p6.py`. Built for
both signers in one pass (Original `vocab_v4.py build`, Rocketbox M `library.py build authored`). Per-sign values:
[tracker](avatar-vocab-v4-tracker.md#phase-6-2026-11-29-everyday--school-words-9-new-signs).
- **New signs** (Lifeprint written descriptions): UP, DOWN, MAJOR, MATH, RIDE, TWENTY, ONLY (just, only),
  PRINCIPAL (NURSE was built here and removed in phase 7: see below).
- **Text rules**: ON dropped (Lifeprint: "most of the time you do NOT need" it; the most fingerspelled word);
  synonyms TOGETHER -> WITH, JOB -> WORK, REAL -> TRUE / SURE (Lifeprint).
- **Not shipped**: REVIEW (contact reached, wrist 0.6-0.8 deg over the bend limit after three rounds); NOON, LONG,
  HANDS (elbow on the base hand / contact along the forearm: not placeable yet); LIGHT, LUCK, CAFETERIA (chin
  contacts, known limit); OUT, TOPIC / SUBJECT, PROJECT, PROGRAM, REQUIRE, DEPARTMENT, RETURN, HOLD (images only);
  PROFESSOR = TEACHER, COURSE = CLASS, QUICK = FAST (no written evidence).

**Validation (5b, 5c, 6).** Original: `build` on approved-p3h -> build-p6 sha eed795bb0d46; `check` 1200 approved
actions identical; against build-p5 only SIGN_HOW_V3 differs (the fix). Gate: 9 PASS (REVIEW deferred; MAJOR, RIDE,
NURSE, TWENTY, ONLY, DOWN reworked after gate / sheets). Rocketbox M: 9 / 9 PASS first run, 16 / 17 question
copies; signer GLB 379 clips, 19.2 MB. Sheets: every new sign front / three-quarter / hand on the Original, both
signers side by side (`tools/avatar_second_signer/both_sheet.py`). Model-viewer (audit tool, both characters,
phases 5 + 6): Original 31 clips, Rocketbox M 30 clips, 0 errors, 0 warnings, 0 cm inside the body.
Words fingerspelled (app planner, all v4): 9.4 % -> 7.3 % everyday / school (364 sentences), 18.7 % -> 17.5 % held-out
demo (776). What is left is mostly names, Filipino words, acronyms and images-only signs (SUBJECT, PROGRAM, SECTION).
Synonyms may now name a v4 sign (`AslAvatarVocabV4.apply`; found by the unit tests). Unit tests (`--rerun`): 560,
0 failed, 8 skipped; assembleDebug OK (APK with no keys, both signers, not installed).

## Phase 7: school words from HandSpeak (5 new signs, 2026-11-29)

Lifeprint has images only for these, so HandSpeak's written description is the second source. Code:
`tools/avatar_signs_v2/signs_v4_p7.py`. Per-sign values:
[tracker](avatar-vocab-v4-tracker.md#phase-7-2026-11-29-school-words-from-handspeak-5-new-signs).
- **New signs**: MEETING, REQUIRE (require, requirement, mandatory, compulsory), OUT, HOLD, DUE (due, deadline:
  HandSpeak uses DUE for deadline).
- **Gate fix** (found here): a hand-to-hand contact was measured against its authored world position, and only
  counted when it was within 6 cm of the other hand's wrist key. Hands working together are moved as one and turned
  by the wrist limits, so that measure reported false misses (SHOW-ME 12 cm) and missed real ones: contacts on the
  palm were never measured. Now `hand_contact_rel` measures the fingertip against the other hand as posed in the
  shipped clip, and palm / finger contacts count. All 26 unreviewed signs re-gated: SHOW-ME reworked (contact turn
  through `feasible`), NURSE removed (its tap stopped 6.6-7.2 cm short), PEN deferred (9-10 cm). Approved clips were
  not touched.
- **Images / video only on both sites** (still fingerspelled): TOPIC / SUBJECT, PROGRAM, PROJECT, AVAILABLE.

**Validation.** Build-p7 sha a2f055e3a544 on approved-p3h; `check` 1200 approved actions identical; 43 unreviewed
signs. Gate: all 26 authored unreviewed signs PASS with the new contact measure. Rocketbox M: 5 / 5, SHOW-ME with a
per-signer shift (2 cm right, 2 cm forward: 55.4 deg wrist bend otherwise); signer GLB 383 clips, 19.3 MB.
Model-viewer, phases 4-7: Original 43 clips, Rocketbox M 42, 0 errors, 0 warnings, 0 cm inside the body. Unit tests
(`--rerun`): 560, 0 failed, 8 skipped; assembleDebug OK (APK with no keys, not installed). Words fingerspelled:
7.0 % everyday / school, 16.9 % held-out demo.

## Baseline (2026-11-29)

Phases 4-7 approved by the user on both signers and frozen: `BASE_GLB` = approved-p7 (sha a2f055e3a544). Recovery
point: [baseline-2026-11-29-avatar.md](baseline-2026-11-29-avatar.md).

## Next phases

Your review of phases 4-7 on both signers (audit tool: character menu, filters "new in phase 4 / 5 / 6 / 7"), then
freeze. After that: the deferred signs (face / neck / chest contacts, CHANGE, BORROW, REVIEW, NOON, LONG, HANDS), the
signs with images only (a second written source is needed), more question copies and phrases from the reports.
Each: authored with the same tools, gate PASS on both signers, sheets looked at, build on the approved base + check,
model-viewer 0 / 0, your review, freeze.

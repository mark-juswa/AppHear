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

## Phase 5b / 5c (planned)

The app's reviewed-phrase registry (`grammar_asl.json`, `ReviewedAslPhrase`) plays a whole-sentence phrase in ASL
order only when the record is LINGUISTICALLY_VALIDATED with a complete review (reviewer, sources, meaning, non-manual
and playback evidence), every clip is validated, and a question's brows are embedded in its clips.
- **5b**: raised-brow (yes/no question) copies of the common last signs (YOU, UNDERSTAND, FINISH, WANT, NEED, HAVE,
  HUNGRY, TIRED, READY, OK, where they exist), with the marker recorded as embedded.
- **5c**: the phrase table (~40 phrases from the plan) as candidate records in a v4 grammar file behind the flag;
  each is promoted to LINGUISTICALLY_VALIDATED only after your review, with you as the reviewer.

## Next phases

After phase 5: the deferred signs (face / neck / chest contacts, CHANGE, BORROW), TOGETHER -> WITH, and the second
signer ([avatar-second-signer-plan.md](avatar-second-signer-plan.md)). Each: authored with the same tools, gate PASS,
sheets looked at, build on the approved base + check, model-viewer 0 / 0, your review in the audit tool, freeze.

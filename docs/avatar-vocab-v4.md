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

## Next phases

2. school + classroom, days, numbers (51), 3. college / university (21), 4. feelings, needs, actions (22),
5. phrase clips (7) + phrase table. Each: authored with the same tools, render checks, model-viewer checks 0 / 0,
regression check against the previous build, your review in the audit tool, freeze.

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

## Next phases

1. Conversation core (40 authored signs + FOR), 2. school + classroom, days, numbers (51), 3. college / university (21),
4. feelings, needs, actions (22), 5. phrase clips (7) + phrase table. Each: authored with the round-2 toolkit, render
checks, model-viewer checks 0 / 0, regression check against the round-2 GLB, user review in the audit tool, freeze.

# Avatar words v3: fixing the audited avatar clips (2026-11-27)

Input: the full audit of the Original character in `tools/avatar_audit` (258 clips reviewed: 173 needs fix, 37 minor,
48 OK; reviews in `I:\AppHear-AvatarAudit\reviews.json`). Every clip rated **needs fix** or **minor** gets a v3 clip
(210 clips: 204 words, the 5 flagged v2 question signs, letters G / H / K). Clips rated **OK** are kept exactly as they
are. Per-clip results: [avatar-words-v3-tracker.md](avatar-words-v3-tracker.md).

Flag: `-PavatarWordsV3=true` (needs `-PavatarSignsV2=true`). Off = the v2 catalog, unchanged. The v3 clips are extra
`*_V3` actions in the same git-ignored v2 GLB; the manifest's `fixesV3` names the action each one replaces, so any
mismatch keeps the old clip (`AslAvatarWordsV3`, logged and ignored if the list does not verify).

## Root causes (shared by most clips)

Measured on the source clips (`tools/avatar_signs_v2/cleanup.py` header):

| What you saw | Cause in the data |
|---|---|
| "shaky", "goes crazy" | the word clips are 30 fps per-frame captures retargeted with no cleanup: the wrist position jitters 10-20 mm on every frame, plus one-frame orientation spikes |
| "the wrist looks fractured / twisted" | the retarget put the forearm in the wrong place, so the hand is bent 90-170 deg off the forearm (99 of the 799 clips in the GLB past 60 deg, 25 past 90 deg) and up to 146 deg of twist sits in the wrist skin (candy-wrapper) |
| "fingers like spaghetti / broken" | finger PIP / DIP joints rotate about every axis (up to 180 deg off their hinge) instead of only bending |
| "goes wide before signing", "takes 2 s before signing" | every batch clip holds a capture idle pose (elbows out) for 1-3 s before and after the sign |
| "hand goes through the body" | captured hands inside the torso, no collision |
| "can't tell it is the word", "movement limited", "wrong sign" | the captured motion itself is not the sign (or barely moves) |

## The fixes

**Cleanup (every captured clip, `cleanup.py`).** Keeps the captured sign (its path, timing, handshapes) and fixes only
what is physically wrong:
1. resample at 30 fps; remove spikes (median) and capture noise (zero-phase low-pass, 3-5 Hz);
2. hand orientation smoothed in world space; the **elbow is re-chosen** (swivel about the shoulder-wrist line) so the
   wrist can stay close to straight for the same hand position and orientation, preferring a lowered elbow;
3. wrist limits (flex 70, extension 55, deviation 28 deg, elliptic) with the pronation / supination moved into the
   forearm instead of the wrist skin;
4. fingers as hinges: PIP / DIP bend only, MCP bend + spread (no roll), all within joint limits; thumb without roll;
5. hands pushed out of the torso / neck / head using slices of the avatar's own mesh (arm IK, smooth offsets);
6. the capture idle is cut: the clip starts in the app's rest pose, moves straight (forward arc, arm IK) into the sign
   joining it at its own speed, and returns to rest the same way.

**Re-authoring (signs the capture could not give, `signkit.py` + `wordsigns.py`, `signs_b2-4.py`).** 116 signs
written from Lifeprint descriptions as keys (handshape, contact point, finger and palm direction per hand), then put
through the same finishing pass. Contact points (fingertip on the chin, palm on the chest, index on the left palm)
are held by an anchor pass after the wrist limits, so a limited wrist never moves the contact. WH-question signs get
the question brows. `words.py verify` reports, per key, how far each contact point and hand direction ended up from
the spec (all contacts within 3 cm, most within 1 cm).

**Letters G / H / K.** G and H are held further left with the elbow out, so the wrist bend drops from 81 to 38 deg
(the bind pose itself is 18); K is turned slightly so the middle finger and thumb read.

## Results (build sha 9fb124ce, 2026-11-27)

Measured on the 210 clips as the app plays them (`tracker.py`, per clip in the tracker):

| Metric | Before (median / worst) | After (median / worst) |
|---|---|---|
| wrist jitter above 7 Hz (mm) | 2.7 / 8 | 0.4 / 1 |
| hand-to-forearm bend (deg; bind pose = 18) | 57 / 175 | 31 / 82 |
| sideways twist of finger hinges (deg) | 34 / 180 | 0 / 0 |
| largest hand turn between two frames (deg) | 38 / 180 | 16 / 29 |

Audit tool automatic checks, run in model-viewer (the app's player) on the same GLB:

| | Clean | Warnings only | Errors |
|---|---|---|---|
| the 210 clips before v3 | 32 | 50 | 128 |
| the 210 v3 clips | 207 | 3 | 0 |

Remaining warnings: OUR (middle fingertip 1.6 cm into the chest at the left-chest touch), BABY (cradling arm pressed
to the torso, a pinky knuckle at -36 deg), LEARN (wrist 86 deg while the flat-O reaches the forehead).
Tracker status: 119 re-authored and 80 cleaned clips resolved pending your review; 11 cleaned clips "partial"
(motion fixed, but your note questioned the sign itself and the capture's shape is kept).

APK: `I:/AppHear-AvatarSignsV2/apks/apphear-livelab-avatarv3-private-v1.apk` (Live Lab combined flags +
`-PavatarSignsV2=true -PavatarWordsV3=true`, private keys: stays on I: and the phone). Unit tests: 540 run, the same
7 known GLB out-of-memory failures as before, the new `AslAvatarWordsV3Test` passes. Phone check pending.

## v3 review round 2 (2026-11-27)

Your review of the 210 v3 clips: 160 OK, 25 fix, 19 minor, 1 wrong, 1 tags only; 4 not reviewed (G, H, K, OLD).
The 164 clips rated OK or not reviewed are **frozen**: `v3_targets.json` marks them `"keep": true` and the build
reuses them byte-for-byte from `I:/AppHear-AvatarSignsV2/v3-frozen` (the build checks: 1059 of 1105 actions
identical to the first v3 build; only the 46 reworked clips differ). The 46 others were reworked.

Shared causes found in the 46 (and fixed once, in the toolkit):

| Your notes | Root cause | Fix |
|---|---|---|
| "wrist bent / fractured" (20 clips) | Authored keys asked for a hand direction the forearm cannot follow from that wrist position (e.g. fingers down at the waist, a roof at chest height), so the wrist bent 50-115 deg; flat-O fingers were curled 92 deg, so a level hand already looked like it was hanging | Authoring kit moves the wrist (<= 10 cm, half-way) to where the forearm can carry the hand; contact keys keep their exact place, two hands move together. Wrist limits now anatomical (flex 38, extension 40, toward the thumb 12, toward the little finger 22 deg from the bind). Elbow choice scores the wrist angles it leaves and avoids elbows near shoulder height. Flat O re-shaped (knuckle bend, thumb on the finger pads: thumb miss 36 -> 1 mm) and flat-O keys re-aimed |
| "thumb looks broken" (7 clips) | The flat-B thumb target was 5 cm from the thumb base, so the solver folded the thumb joints 50-60 deg (hooked) | Thumb target straight alongside the index (joint bends 23-27 deg); same for bent-B |
| "hand goes through the other hand" (10 clips) | No hand-to-hand collision at all | Capsule model of both hands (palm rays, every finger and thumb bone); overlaps pushed apart with arm IK, the moving hand taking 70 %; then the body check runs again |
| "arm / hand through the body" | The hands' push could move a hand into the torso after the body check | Body check runs again after the hands' separation |
| "remake" / "wrong sign" / "different sign" | Captured clips that are not the sign | Re-authored from Lifeprint: BABY, BECOME, EVENING (two hands now), HOSPITAL, FEW, LET, ROAD, STORE (save), COLD, HOUSE, FAMILY, MEANING |

Signs re-aimed individually: CITY (a real roof, tips touching, tapping to the side), SELL / STORE (shop), NEED, MUST,
EAT, HOW (bent hands pivot on the touching knuckles), MONEY (back of the flat O on the palm), MORE (fingertips meet),
LEARN (flat O sideways to the forehead), TIRED (hands droop on the chest, elbows down), TOMORROW (clear arc forward),
TURN, WHY (Y lands at the chin), YOUR (chest height), BUY (short arc), READ (V stops short of the palm), MEANING.

Validation: every reworked clip rendered from the front and three-quarter view (and hand close-ups for the thumbs)
and compared with the note; checked in model-viewer with the audit tool's checks (see the tracker).
Known partial: HOSPITAL -- the hanging left arm sits beside the chest, so the H-fingers reach the front of the left
shoulder but stop ~3 cm short of touching it.

## Build and check

```
python -I tools/avatar_signs_v2/build.py <out dir> --words        # v2 letters/questions + the 210 v3 clips (~30 min)
python -I tools/avatar_signs_v2/words.py verify [word ...]        # authored signs: contact / direction errors
python -I tools/avatar_signs_v2/words.py sheet <out.jpg> upper 5 <ANIM or word ...> [--new]   # frames, old vs new
python -I tools/avatar_signs_v2/tracker.py <glb> <json> I:/AppHear-AvatarAudit/reviews.json docs/avatar-words-v3-tracker.md I:/AppHear-AvatarAudit/v3-tracker.csv
```

Review in the audit tool: rebuild the inventory (`tools/avatar_audit/inventory.py`), then the list shows the fixed
clips (badge **v3**, filter "fixed v3 only"); **Compare versions** (c) jumps to the clip it replaced (badge
**before v3**). The v3 clips are unreviewed: give them your verdicts the same way.

## Limits

- Authored signs follow written descriptions; non-manual markers other than WH brows (mouth morphemes, eye gaze) are
  not authored. Sign variants (e.g. regional) follow Lifeprint's main entry.
- Cleaned clips keep the captured handshape and path. Where your note said the sign itself was unclear and the clip
  was cleaned rather than re-authored, the tracker marks it "partial".
- Hand-to-hand collision is resolved in the clips rebuilt in round 2 (and only there: the frozen clips were approved
  as they are). The collision model is capsules, so touching hands end ~1-2 cm apart surface to surface at most.
- Forearms are not in the collision model (hands and fingers are).

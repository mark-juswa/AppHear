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

APK: `I:\AppHear-AvatarSignsV2pkspphear-livelab-avatarv3-private-v1.apk` (Live Lab combined flags +
`-PavatarSignsV2=true -PavatarWordsV3=true`, private keys: stays on I: and the phone). Unit tests: 540 run, the same
7 known GLB out-of-memory failures as before, the new `AslAvatarWordsV3Test` passes. Phone check pending.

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
- Hand-to-hand contact is authored for re-authored signs; in cleaned clips only hand-to-body collision is resolved.

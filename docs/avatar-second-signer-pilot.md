# Second signer: shortlist, retarget pilot and full-transfer plan (2026-11-29)

Status: pilot only. Nothing changed in the app, the Original signer, its approved GLB (sha d8f006f496d8, read only)
or the vocabulary build. The new signer is an extra choice for later; it replaces nothing.
Read with [avatar-second-signer-plan.md](avatar-second-signer-plan.md) (feasibility plan) and
[avatar-lessons-learned.md](avatar-lessons-learned.md) (quality baseline; the same gate is used here).

## Choice (user, 2026-11-29)

Shortlist page (renders with identical cameras of 5 candidates): https://claude.ai/artifact/7ND1t2SCLroorV1KY3NoFJ
(private). The user chose **Rocketbox M** (Microsoft Rocketbox `Business_Male_02`, MIT) for the pilot, and wants a
**Filipina-looking signer later**: Rocketbox `Female_Adult_03` was downloaded and rendered (see "Later" below).
The MetaHuman-style "New" character was rejected and not used.

| | Rocketbox M | Original |
|---|---|---|
| Mesh | 7,448 triangles, 3 materials (body, head, hair / lashes alpha) | 5,573 triangles, 1 material |
| Face | ARKit 52 + 15 visemes (+ FACS, dropped); renamed to the Original's names | ARKit + visemes (63) |
| Skeleton | 3ds Max biped, 80 bones (incl. 26 facial) -> converted to the Original's 67 Mixamo joints | Mixamo 67 |
| Height | 1.82 m | ~1.7 m |
| Licence | MIT (app licence screen must carry "Copyright (c) 2020 Microsoft") | in use |

Model files, textures and every build stay on `I:/AppHear-SecondSigner/` (never in git).

## Method (tools/avatar_second_signer/)

| Step | File | What it does |
|---|---|---|
| previews | `preview.py` (Blender) | same cameras for any candidate (.blend / .glb / .fbx, Mixamo or biped): body, face, ARKit expression, signing pose, hands |
| MPFB candidates | `build_mpfb.py` (Blender + MPFB 2.0.18) | Mixamo rig, ARKit face units, dark clothes (shortlist only) |
| export | `rb_export.py` (Blender) | Rocketbox FBX -> GLB; face shapes renamed to the Original's names (`AK_03_BrowInnerUp` -> `browInnerUp`, `AA_VI_06_CH` -> `viseme_CH`), the Original's 5 combined shapes added (mouthOpen, mouthSmile, eyesClosed, eyesLookUp, eyesLookDown), FACS / Headbox shapes dropped |
| skeleton | `convert.py` | new skeleton with the Original's 67 names, hierarchy, bone-axis conventions and rest rotations (below); weights remapped; the Original's neutral clip copied |
| toolkit on a new body | `signer_profile.py`, `sigmesh.py` | runs `tools/avatar_signs_v2` unchanged on the new body, in-process only (below) |
| pilot | `pilot.py` | gate, side-by-side sheets, rotation-clip retarget, pilot GLB |
| audit tool | `audit_inventory.py` | inventory for `tools/avatar_audit` with the pilot GLB (own data dir) |

### Skeleton conversion (convert.py)

The toolkit reads hand / finger directions from bone axes (local +Y along the bone, hand +Z out of the palm,
fingers flex about local X) and limits wrists, fingers and thumbs relative to the rest rotations. So the new skeleton
is built to mean the same thing on the new body:

1. Joint positions from the biped joints; the joints the biped lacks (fingertips, head top, toe ends) are placed from
   the mesh where they sit on the Original's mesh (share of the last segment's reach; head top turned with the eyes).
   Left / right joints mirrored exactly (the biped was up to 15 mm asymmetric; the left hand is solved mirrored).
2. Bone axes: for limbs and hands, an anatomical frame (Y = toward the child joint, X = forward, the knuckle line,
   or the palm normal for the thumb) is measured on both bodies; the new bind rotation = new anatomy x (Original
   anatomy^-1 x Original bone). Trunk, neck and head copy the Original's world orientation (joint-to-joint
   directions differ between a biped and Mixamo: the first try tilted the upper body ~6 cm back).
3. Node rest rotations = the Original's; the bind pose lives in the inverse bind matrices. Rest-relative rules (wrist
   limits, finger fan `PARALLEL`, thumb limits) then behave as on the Original, and the Original's
   `SIGN_RELAXED_NEUTRAL` is copied unchanged (same local rotations = same posture).
4. Weights: biped bone -> its Mixamo joint; 26 facial bones -> Head (the face moves by morph targets).

### Toolkit on the new body (signer_profile.py)

Process-local, no toolkit file changes:
- **Landmarks** measured on both meshes the same way (rays from the skull centre / spine to the surface, in the
  head / chest bone's frame, keeping each `signkit.LOC` point's offset from the surface), then a **thin-plate warp**
  fitted to them + main joints + signing-space points (scaled by arm length) + points just in front of the face.
  Every key position goes through it: a key on the Original's chin lands on the new chin. Directions are kept; the
  finishing passes (natural elbow, wrist limits, contact fix, body / hand collision, arm clearance) re-solve on the new
  body.
- **Thumb targets** scaled by hand length (new hand 0.89x).
- **Gate**: same limits; the wrist-height floor (1.08 m) is warped to this body. Caches and "frozen" clips use this
  signer's own folders (no Original clip is reused).
- **Low-poly body**: the toolkit's body model cuts the mesh in 1 cm slices; on a 7k-triangle mesh most slices were
  empty (torso outline only 1.52-1.71 m, arm clearance never measured). `MultiMesh.densify` adds surface points on
  the torso / neck / head triangles (45k points, render unchanged): outline 0.90-1.74 m.
- **Audit volumes**: the audit tool (and the gate's `audit_pen_mm`, its port) scale the torso ellipse and head sphere
  by shoulder width. This man's shoulders are 1.57x the Original's but his head is the same width, so the stock
  check puts its head sphere around the chin (38-65 mm false "inside the head" on every face contact).
  `audit_pen_body_mm` uses the measured chest / head widths instead; the pilot gate uses it.

## Pilot results (Rocketbox M, 2026-11-29)

Visual review page (private): https://claude.ai/artifact/8XYu8XsChGwHyv1jBq6Bue

12 authored signs re-solved from their keys (no re-authoring, no edits to `signs_v4_*.py`) + 2 rotation clips.
Build: `I:/AppHear-SecondSigner/rb_m/pilot/signer-rb_m-pilot.glb` (30.7 MB, 12 clips; textures uncompressed).
Numbers: `I:/AppHear-SecondSigner/rb_m/work/gate.json`, `rot-copy.json`, `rot-warp.json`. Sheets (Original row
above the new row, same moments, same shots): `rb_m/work/sheet_body.jpg` (front, q34, side),
`sheet_close.jpg` (face, right hand), `sheet_rot.jpg` (rotation clips).

### Gate (same limits as the vocabulary gate; Original values from the phase-5a build for comparison)

| Sign | Covers | Result | contact mm | contact dir deg | wrist bend deg | flip deg | elbow / forearm clearance m | Original contact / bend / elbow |
|---|---|---|---|---|---|---|---|---|
| answer | face contact (chin) | PASS | 2 | 14 | 20 | 13.6 | 0.065 / 0.044 | 18 / 20.4 / 0.068 |
| quiet | face contact (lips) | PASS | 5 | 12 | 18 | 14.9 | 0.074 / 0.056 | 6 / 15.8 / 0.086 |
| patient | face contact (chin), A-thumb | PASS | 2 | 24 | 19 | 15.0 | 0.077 / 0.046 | 5 / 21.1 / 0.076 |
| help | two hands, chest (v3) | FAIL face_decision only | 0 | 0 | 22 | 14.7 | 0.069 / 0.058 | v3, no gate values |
| share | two hands | PASS | 0 | 0 | 30 | 12.1 | 0.070 / 0.087 | 0 / 46.3 / 0.069 |
| full | two hands, chest | PASS | 0 | 0 | 20 | 15.2 | 0.067 / 0.081 | 0 / 20.1 / 0.074 |
| three | number handshape | PASS | 0 | 0 | 30 | 17.0 | 0.068 / 0.096 | 0 / 33.1 / 0.068 |
| seven | number handshape (thumb on ring) | PASS | 0 | 0 | 22 | 18.7 | 0.091 / 0.096 | 0 / 22.3 / 0.088 |
| angry | NMM face, claw hands at stomach | FAIL arm_elbow_m 0.042 < 0.05 | 0 | 0 | 49 | 15.8 | 0.042 / 0.043 | 0 / 54.7 / 0.052 |
| hurt | NMM face, two index fingers | PASS | 0 | 0 | 49 | 11.8 | 0.095 / 0.099 | 0 / 45.9 / 0.098 |
| nervous | NMM face, shaking hands | PASS | 0 | 0 | 18 | 12.8 | 0.095 / 0.099 | 0 / 19.8 / 0.089 |
| what | WH-question face | PASS | 0 | 0 | 10 | 15.3 | 0.086 / 0.093 | v2 |

All: shake <= 0.8 mm, finger twist 0 deg, body push <= 1.9 mm, inside body <= 2 mm, elbows >= 12 cm below the
shoulder, wrists above the warped floor (1.04 m), per-body audit volumes 0 mm. Stock `audit_pen_mm` (shoulder
scaled): 38-44 mm on the three face contacts, 0 elsewhere (see "Audit volumes" above).

### Rotation clips (captures, joint rotations only)

| Clip | Copy rotations only | Copy + hand-path warp (`pilot.warp_paths`) | Original shipped |
|---|---|---|---|
| DRINK | metrics clean (bend 18, flip 13), but the C-hand stops in front of the shoulder and never reaches the mouth | reaches the mouth; bend 13, flip 14, elbow 0.069 / forearm 0.066 m | bend 26, flip 16 |
| BOOK | hands land a few cm off | matches the Original; bend 13, flip 13, elbow 0.048 m (just under 0.05) | bend 38, flip 17 |

Copying rotations is not enough on a body with other arm lengths: every endpoint moves, the metrics stay clean, and
only the sheets show it. The path warp (Original palm path -> body warp -> arm IK, hand orientation kept, elbow toward
the warped Original elbow) fixes it; then the captured-clip finishing runs as before.

### Model-viewer (audit tool; `.claude/launch.json` "signer-audit", data `I:/AppHear-SecondSigner/audit`)

13 clips (12 + neutral): **0 errors, 0 warnings** with the character's measured body scale (`bodyScale` torso 0.922,
head 0.986 in the inventory; `tools/avatar_audit/audit.js` now reads it, and characters without it behave exactly as
before). Without it: 2 errors + 1 warning, all "inside the torso" on ANSWER / PATIENT / QUIET (the shoulder-scaled
volumes). One run in a hidden browser pane flagged two clips "almost no motion": a sampling artefact, gone on the
next run. Visual check in model-viewer: QUIET (finger at the lips) and the ANGRY face (brows down, lips pressed)
render correctly with textures and hair.

## Findings

What transfers well:
- **Authored signs** re-solve from their keys on the new body with landmark-measured contacts: face contacts 2-5 mm
  from target (Original 5-18 mm), wrist bends equal to or lower than the Original's, no shaking, no finger twist.
  10 / 12 pass the full gate on the first run; one more fails only the face-decision policy.
- **Faces**: ARKit names drive the new face unchanged (`nmm.py` untouched); the Original's 5 combined shapes are
  built from ARKit units.
- **Skeleton conversion** is automatic for any Rocketbox avatar (same biped): the Filipina candidate goes through
  the same `rb_export.py` -> `convert.py`.

What needs work before a full transfer:
1. **ANGRY**: elbow 4.2 cm from the (wider, suit-jacket) waist, limit 5 cm: the stomach keys pin the hands. Needs a
   per-signer key nudge (hands about 2 cm further forward on this body), not a change of the Original's sign.
2. **Rotation clips** must use the path warp; each contact capture still needs a look (BOOK's elbow 4.8 cm).
3. **HELP** (v3) has no face decision in `nmm.py`; the Original ships it as an approved v3 clip outside the gate. A
   second signer needs a decision for every v3 sign (or the same exemption list).
4. **Audit volumes**: shoulder-width scaling misfires on a broad-shouldered signer; the gate's `audit_pen_mm` should
   take the same per-signer `bodyScale` as the audit tool (today the pilot reports both).
5. **Low-poly meshes**: `densify` is needed for the toolkit's body model; the torso slice range is fixed at
   0.90-1.75 m in `cleanup.use_torso` (this body's crown is 1.80 m: fine for contacts; a parameter for taller
   signers).
6. **Hands**: Rocketbox hands are low-poly (angular knuckles in close-ups); the hand is 0.89x the Original's, thumb
   targets scaled. Fine at phone size; a close-up review should confirm the number / letter handshapes.
7. **Size**: 7 PNG textures (2K base colour, normal and specular for body and head, plus hair, ~27 MB) dominate the
   30.7 MB pilot GLB; hair / lashes are alpha BLEND.

## Full-transfer plan

| Step | Work | Done when |
|---|---|---|
| T1 asset | textures to JPEG / KTX2 (2K face, 1K body and normals; specular dropped if no visible change), hair to alpha MASK; mesh unchanged (7.4k triangles) | Blender + model-viewer look unchanged; mesh + textures <= 6 MB |
| T2 toolkit | signer profile as a first-class option (`--signer rb_m` for `vocab_v4.py gate / sheet / build`), per-signer key overrides (ANGRY), per-signer `bodyScale` in the gate's audit check, torso range parameter; the Original path proven byte-identical (`check`) | Original rebuild identical; pilot numbers reproduced |
| T3 authored | all 218 authored clips (123 v3 + 95 v4) re-solved + gate (~11 s per sign) | gate PASS per shipped clip; failures get an override or stay Original-only |
| T4 rotation | ~136 rotation clips (88 cleaned v3 captures, 24 older words, 24 v2 letters, idle) through copy + path warp + finishing; v2 letters via `letters.py` positions through the warp | gate metrics PASS + contact sheets reviewed |
| T5 compression | animation quantization / meshopt for the new GLB; phone frame rate measured on the Xiaomi | APK growth and fps within budget |
| T6 app | third choice in Settings (flag), per-signer catalog; a sign missing for a signer is fingerspelled by that signer | unit tests, phone check |
| T7 vocabulary | every new sign built for both signers in one step (both gates) | phase 5b onwards |

### Later: Filipina-looking signer (user request)

Candidate: Rocketbox `Female_Adult_03` (MIT; black hair, Southeast-Asian face), downloaded to
`I:/AppHear-SecondSigner/dl/rb_Female_Adult_03`, previews in `previews/rb_Female_Adult_03`. Same pipeline
(`rb_export.py`, `convert.py`, `pilot.py`). Needs: the purple top and bare arms repainted as a dark long-sleeve top
in the body texture (hand contrast; bracelets and the shoulder tattoo painted out), optionally a warmer skin tone,
then the pilot set again. Alternatives if the look is not close enough: Rocketbox `Medical_Female_01` (warmer skin,
white scrubs to recolour) or `Sports_Female_02`.

## Full transfer (Rocketbox M, 2026-11-29)

The user's rule: **extra signers are added, never a replacement.** The Original stays the default and unchanged
(its GLB, sign files and approved clips were only read).

### Library

`tools/avatar_second_signer/library.py` builds every clip the Original plays (its catalog in the build under review,
`build-p5`: 26 letters, 6 WH words, 210 v3 fixes, 108 v4 words incl. phase 4 / 5a, 23 older v1 words; 374 clips).

| Way | Clips | How |
|---|---|---|
| authored | 241 (v4 108, v3 128, WH 5) | keys re-solved on the new body (signer_profile), the vocabulary gate per sign; signs whose hands touch are built twice (touching hands warped as a pair / each on its own) and the better clip kept |
| rotation | 133 (cleaned v3 captures, letters, v1 words, 1 WH) | the Original's shipped clip, rotations copied, hand paths re-aimed through the body warp, captured-clip finishing, the gate's metric checks |

Verdict per clip: v4 signs pass the gate as the vocabulary build requires. Older signs that were approved before the
gate existed (v3, v1, letters, WH, phase-1 v4 without gate values) may not be worse than the Original's own clip on
that check (+10 %; heights compared after the body warp, 3 cm). The Original's own values were measured in an
isolated cache (`I:/AppHear-SecondSigner/orig_check`). Exceptions are listed with a reason (`library.EXCEPTIONS`:
letter P, 0.4 deg over the wrist-bend limit; the alphabet must be complete). Per-signer key overrides with reasons
are in `signer_profile.OVERRIDES` (ANGRY: hands 5 cm further apart on this wider body).

**Result: 354 of 374 clips (95 %)**: all 26 letters, all 6 WH words, 107 / 108 v4, 194 / 210 v3, 20 / 23 v1, idle.
Refused (the app fingerspells them with Rocketbox M): PAGE (v4: hands 56 mm apart where they touch); v3 BAG, BED,
BOSS, FROM, GIVE, HUSBAND, KNOW, LOVE, NEIGHBOR, SICK, SLEEP, SURE, THANKS, TIME, WANT, WELCOME (elbows nearer the
broader waist than on the Original, hands lower, or contacts off); v1 FEEL, OK, DIVORCE. Details per clip:
`android/app/src/avatarSigners/assets/asl_animations/signers/rb_m/signer-rb_m.json` (`refused`) and
`I:/AppHear-SecondSigner/rb_m/work/lib/results*.jsonl`.

Size: **18.2 MB** GLB (body 6.2 MB + 354 clips): textures JPEG / PNG (T1), no translation / scale channels, rotation keys
thinned to 0.25 deg (`library.reduce_keys`). The Original's GLB is 111 MB.

Audit tool (model-viewer, measured body scale): **354 clips, 0 errors, 0 warnings.**

### App (flag `avatarSigners`, needs `avatarVocabV4`)

- Settings: a "Text-to-ASL signer" row (Original (default) / Rocketbox M (preview)); shown only when a signer's files
  are in the build. Unset / unknown / flag off = the Original.
- `AndroidAssetAslCatalogLoader`: after the v2 / v3 / v4 catalog is built, `AslSigners.apply` moves every asset of the
  Original's GLB to the chosen signer's GLB by animation name (durations from the signer manifest), drops the signs
  the signer lacks (so the planner fingerspells them with the same signer), and gives signer assets no fallback, so
  playback never switches back to the Original mid-sentence. All 26 letters and the idle pose are required; any
  mismatch (manifest, sha256, letters) keeps the Original catalog (logged). Text-to-ASL and the conversation reply
  avatar use the same loader; both preload the chosen signer's GLB. The two-device web receiver is not changed.
- Files: `domain/texttoasl/AslSigners.kt`, `data/settings/AslSignerSettings.kt`, `ui/settings/SettingsContent.kt`,
  layouts / strings, `AslSignersTest` (5 tests).
- Build: `python -I tools/avatar_second_signer/library.py glb android/app/src/avatarSigners/assets/asl_animations/signers/rb_m`
  (git-ignored output), then Gradle with `-PavatarSignsV2=true -PavatarWordsV3=true -PavatarVocabV4=true -PavatarSigners=true`.
  Unit tests: 558, 0 failures, 8 skipped (`I:/AppHear-SecondSigner/build-lab.ps1`). APK (no keys, not installed):
  `I:/AppHear-SecondSigner/apks/apphear-signers-rbm-nokeys.apk`.

### Still to do

- Phone check on the Xiaomi (frame rate, loading time, switching signer) and the user's review of the Rocketbox M
  clips (all unreviewed; the audit tool's data dir `I:/AppHear-SecondSigner/audit` has every clip).
- Rework of the 20 refused clips, common words first (THANKS, WANT, WELCOME, KNOW, TIME, LOVE, SLEEP): per-signer
  overrides like ANGRY's.
- New vocabulary phases: build each new sign for both signers (`library.py` picks up new manifest entries).
- The Filipina-looking signer (below): same pipeline, a third choice in the same Settings row.

## User review and the HOW fix (2026-11-29)

The user reviewed Rocketbox M in the audit tool (`review_inventory.py`, both signers in the character menu) and
**approved all clips**, asking for one fix on both signers: **HOW, "the arm rotates"**.

Cause: `signs_b3.how` rolled the palms down -> *forward* -> up. For a hand pointing to the midline that is the roll
backward and the long way round: the right forearm twisted 0 -> -250 deg and returned to rest by continuing to -360
(a full spin). Lifeprint HOW rolls the knuckle arch *forward*: each palm goes down -> toward the signer -> up. The
middle key now has the palm toward the signer.

| | forearm twist (right) | hand gap at the knuckles | gate |
|---|---|---|---|
| Original before | 0 -> -250 -> -360 (full spin) | 100 mm | pre-gate v3 clip |
| Original after | -43 -> +123 -> 0 | 77 mm | all checks within limits except the pre-gate hand gap (better than before) |
| Rocketbox M after | -48 -> +99 -> 0 | 68 mm | no worse than the Original |

Original: `original_patch.py` writes a **patched copy** of the approved GLB (`I:/AppHear-SecondSigner/original-howfix`,
sha 1afce1c4900f; only SIGN_HOW_V3's channels replaced, the other 1199 actions checked byte-identical, manifest
`patches` entry). The approved file `approved-p3` (d8f006f496d8) is untouched; the vocabulary build should take the
patched copy as its next base (`BASE_GLB` / `BASE_SHA`), since `signs_b3.how` changed. Rocketbox M: HOW rebuilt in the
library (both HOW clips).

## New vocabulary on both signers (2026-11-29, vocabulary phases 5b / 6)

Every new sign is built for Rocketbox M in the same pass as the Original (lessons doc, pipeline step 8):
`ORIGINAL_REVIEW_GLB=<vocabulary build> library.py build authored` (new keys re-solved, same gate), `build derived`
(phase-5b question copies from this signer's own approved clips), `glb`; `both_sheet.py` for side-by-side sheets;
`review_inventory.py` for the audit tool. Phase 6: 9 / 9 PASS on the first run; question copies 16 / 17 (OK has no
clip here). Signer GLB: 379 clips, 19.2 MB, model-viewer 0 / 0.
Found: this face's brow shapes move 5-10 mm at full weight (Original 13-15 mm), so markers looked weaker;
`library.face_gain` scales the markers a new clip adds, per shape (1.5-3x, weight capped at 1). The approved clips'
faces are unchanged (follow-up: the same gain for every Rocketbox M clip with a marker, after your review).
Phase 7: 5 / 5 PASS; SHOW-ME (phase 5a, reworked) needed a per-signer shift on this body (`OVERRIDES['rb_m']['show_me']`:
hands 2 cm right and forward; wrist 55.4 deg otherwise). Signer GLB 383 clips, 19.3 MB, model-viewer 0 / 0.

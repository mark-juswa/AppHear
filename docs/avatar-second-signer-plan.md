# A second, more human-like signer: feasibility and plan (2026-11-28)

Status: assessment and plan. Pilot done 2026-11-29 (Rocketbox M): see [avatar-second-signer-pilot.md](avatar-second-signer-pilot.md). Nothing changed in the app. Read with
[avatar-lessons-learned.md](avatar-lessons-learned.md) (the quality baseline every signer must meet).

## Short answer

Feasible, without starting over, **if the new signer uses the same skeleton as the Original signer (Mixamo bone names
and hierarchy, 4 joints per finger) and ARKit face shape names**. Then the whole toolkit (rig loader, IK, cleanup,
gate, non-manual markers, sheets, build / check) runs on the new body with one change: body landmarks and the torso
outline must be measured on the new body instead of being fixed numbers for the Original.

Recommended: a **dual-signer system** (the app already has a character choice in Settings) with a new signer made in
**MPFB2** (MakeHuman for Blender): CC0 assets, a Mixamo rig option, an ARKit face-unit pack. Pilot 30 signs first.

## What we have (measured 2026-11-28)

| | Original (default) | "New" (Settings option, since 2026-09) |
|---|---|---|
| Model | Wolf3D / Ready Player Me style, 1 mesh | MetaHuman-style "FemaleASL", 8+ meshes, LODs |
| Skeleton | Mixamo: 67 joints, 4 per finger | Unreal: 341 body joints (corrective, twist, metacarpal) + 843 face joints |
| Face | 63 morph targets (ARKit + visemes) - our NMM use them | no morph targets; face driven by joints |
| Clips | 1200 (A-Z, 330 live words incl. 95 v4) | 52 (A-Z, 25 words, idle) of unknown review status |
| Size | 111 MB GLB (animation data dominates) | 62 MB (meshopt + KTX2 compressed) |
| Rights | in use | supplied by the supervisor; redistribution clearance not established (docs/team-external-artifacts.md) |

Our library is two kinds of data:
- **Authored signs (218 live clips: 123 v3 + 95 v4)**: key poses in world space (hand position, finger / palm
  direction, contact tip) relative to body landmarks, solved by IK on the rig. These can be **re-solved on any new body
  of the same skeleton**: no re-authoring, contacts land on the new body's chin / cheek / palm.
- **Rotation clips (~136: 88 cleaned v3 captures, 24 older words, 24 v2 letters, idle)**: joint rotations only. They
  need retargeting (rest-pose aware), then the same contact, body and arm passes, then the gate.

## Conditions for reuse

1. **Skeleton**: Mixamo names / hierarchy / finger count. Any other skeleton (Unreal, Rocketbox biped) needs a bone
   map, a retarget layer and its corrective joints driven separately: possible, but every lesson's fix (wrist limits,
   elbow choice, finger hinges) was tuned on Mixamo local axes and would have to be re-verified.
2. **Rest pose**: T or A pose, clean bind; the retarget works on world-space bone directions, so the rest pose can
   differ, proportions too.
3. **Proportions**: arm length, shoulder width, head size and chest depth change every contact. Needed per signer:
   body landmarks (`signkit.LOC`, now fixed numbers), torso outline (`cleanup.use_torso`, already measured from the
   mesh), the audit tool's torso / head check scale (already scaled by shoulder width).
4. **Hands**: separate, well-weighted fingers (knuckles, thumb base, palm), no shared cuffs over the wrist; finger
   hinge axes checked once against `cleanup.fingers`.
5. **Face**: ARKit 52 morph names (visemes optional): `nmm.py` then works unchanged. A joint-driven face (MetaHuman)
   needs every marker re-expressed as joint poses.
6. **Phone budget**: a second signer is a second GLB. The mesh must stay light (about 30-50k triangles, 2K
   textures), and the animation data should be compressed (meshopt / quantized) so the APK does not grow by another
   ~100 MB. Model-viewer (WebGL) frame rate on the user's Xiaomi must be measured.
7. **Rights**: the repository is public; the model and its textures stay out of git (on I:, like the GLBs today),
   and the license must allow use in a distributed app.

## Candidate models

| Candidate | Looks | Skeleton / face | License | Verdict |
|---|---|---|---|---|
| **MPFB2 / MakeHuman** (Blender add-on) | realistic, fully adjustable (age, build, skin, hair, clothes) | Mixamo rig option (experimental: weights need touching up at shoulders / hands); ARKit face-unit pack (52-54 shape keys, "may need polishing") | assets CC0; add-on GPL (only the tool) | **recommended pilot**: maximum reuse, no rights risk |
| Existing "New" (MetaHuman-style) | most human-like | Unreal skeleton + joint face; 62 MB for 52 clips | MetaHuman license allows other engines since mid-2025, but this asset's provenance is not cleared | upgrade later only after clearance and a phone performance test |
| Microsoft Rocketbox | realistic, older game style, 115 avatars | 3ds Max biped skeleton (bone map needed); ARKit blendshapes released 2022 | MIT | fallback if MPFB looks too plain |
| Reallusion Character Creator 4 | very realistic | own skeleton (map), ARKit expression set | paid, export license | only if the free options are not good enough |
| Photo-based (Avaturn etc.) | realistic | Mixamo-like + ARKit | terms unclear; a real person's likeness | not recommended |

## Approach (answers "retarget, adjust the rig, rebuild parts, or dual model?")

All four, each where it fits:
- **Dual model**: keep the Original as default; the new signer is an extra choice in the existing Settings row,
  behind a build flag; it never replaces anything until you approve it.
- **Conform the rig first**: build the new signer on the Mixamo skeleton (MPFB rig option, weights fixed in Blender),
  so the toolkit needs no bone map.
- **Rebuild (automatically) the authored signs**: re-solve all 218 authored clips from their keys on the new body.
- **Retarget the rest**: rotation clips through a rest-pose retarget, then the existing contact / body / arm passes.
- One quality gate for both signers: a sign ships for a signer only if it passes the gate on that signer.

## Phases

| Phase | Work | Done when |
|---|---|---|
| S0 | your choice of candidate; download MPFB2 + its CC0 asset packs into Blender (needs your OK) | installed |
| S1 | make the signer in Blender: human look, clothes that contrast with the hands, ARKit face units, Mixamo rig, A pose; fix weights; export GLB | turntable + hand / face close-ups approved by you |
| S2 | toolkit: `--signer` profile (GLB, landmarks measured from the mesh, torso, neutral pose); rotation retarget for non-authored clips | the Original rebuilds byte-identically through the new code path |
| S3 | pilot 30 signs (face / chest contacts, two hands, numbers, letters, NMM faces) on the new signer | gate PASS; side-by-side sheets; model-viewer 0 / 0; your review |
| S4 | full library (A-Z, 330 words, idle) + compression + phone frame-rate test | gate PASS for all shipped clips; size / fps within budget |
| S5 | app: third choice in Settings (flag), per-signer catalog; a sign missing for a signer is fingerspelled by that signer (never a mid-sentence switch of signer) | unit tests, phone check |
| S6 | vocabulary phases 4-5 and later build every new sign for both signers in one step | both gates PASS per sign |

## Validation (per signer, per clip)

Existing gate (contacts, hand contact, contact direction, wrist bend, flips, finger twist, shake, elbow height, body
push, body / audit-tool penetration, elbow / forearm clearance, wrist height, duration, face decision), plus
side-by-side sheets Original vs new (front, three-quarter, side, face, hand) and the audit tool with a character
entry for the new signer. Expected trouble spots, checked first: face contacts (head size), two-hand contacts (arm
length), thumbs (MakeHuman thumb base), shoulders under the clothing, face units needing polish.

## Risks

- MPFB's Mixamo rig weights are called experimental: shoulder / wrist deformation needs hand work in S1.
- "More human" can look uncanny when the face moves; non-manual markers stay moderate and get your review.
- APK size and phone performance: a second 100 MB GLB is not acceptable; compression is part of S4.
- Rotation clips will need more fixing than authored ones; any that fail the gate are re-authored or left to the
  Original signer only.

Sources: [MPFB2](https://github.com/makehumancommunity/mpfb2), [MPFB 2.0.16 release notes](https://static.makehumancommunity.org/mpfb/releases/release_2016.html),
[MPFB in CG Channel 2025](https://www.cgchannel.com/2025/03/check-out-open-source-blender-character-generation-plugin-mpfb-2),
[Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox), [MetaHuman license](https://www.metahuman.com/license),
[CG Channel on the 2025 MetaHuman license change](https://www.cgchannel.com/?p=167592).

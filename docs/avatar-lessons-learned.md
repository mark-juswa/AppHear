# Avatar animation: lessons learned and the quality baseline (2026-11-28)

Read this before creating or changing any avatar sign. It condenses every review so far (audit 2026-11-27, v3 rounds 1
and 2, vocabulary v4 phase 1, v4b) into root causes, the fix that worked, and where the fix now lives in the pipeline,
so that a new sign starts at the quality the reviews reached instead of repeating the same mistakes.
Details: [avatar-words-v3.md](avatar-words-v3.md), [avatar-vocab-v4.md](avatar-vocab-v4.md).

## The baseline, problem by problem

| What the user saw | Root cause | Proven solution | Where it is enforced |
|---|---|---|---|
| "shaky", "goes crazy" | 30 fps captures retargeted with no cleanup: 10-20 mm wrist jitter, one-frame orientation spikes | resample, median despike, zero-phase low-pass; hand orientation smoothed in world space; finger speed limit | `cleanup.smooth_pose`, `final_smooth`; gate `shake_mm` <= 1.5, `flip_deg` <= 25 |
| "wrist looks fractured / twisted" | forearm in the wrong place (hand 90-170 deg off the forearm); twist left in the wrist skin; authored keys asking for hand directions no forearm can follow | elbow re-chosen for a natural wrist; anatomical wrist limits (flex 38, ext 40, radial 12, ulnar 22 deg); twist moved into the forearm; comfort shift for non-contact keys; `v4kit.feasible` turns contact keys to an orientation the forearm can follow | `cleanup.natural_elbow`, `wrist_limits` (`WRIST_V3B`), `signkit.Kit.comfort_shift`, `v4kit.feasible`; gate `bend_deg` <= 55 |
| "fingers like spaghetti / broken", "thumb looks broken" | PIP / DIP joints rotating about every axis; thumb targets 5 cm off (hooked thumb); flat-O fingers curled 92 deg | fingers as hinges within joint limits; thumb straight alongside the index for flat / bent-B; real flat-O (knuckle bend, thumb on the pads; fingertips point along the palm normal: aim `p` where the tips go) | `cleanup.fingers`, `signkit._SH`; gate `twist_deg` <= 5 |
| "wrong handshape", "can't tell it is the word", "wrong sign" | captured clip was not the sign | author from a written reference (Lifeprint, HandSpeak) as keys; never ship a capture whose shape is wrong | `signs_*.py` docstrings name the reference; `V4` entries carry the link |
| "goes wide before signing", "takes 2 s" | capture idle pose (elbows out) before and after the sign | clip starts at the app's rest pose, moves straight into the sign at its own speed, returns the same way | `cleanup.retime`, `cartesian_transitions` |
| "hand goes through the body / the other hand" | no body or hand-hand collision; then the hands' push moved a hand back into the body | body check on the avatar's own mesh slices; capsule model of both hands (moving hand takes 70 %); body check again afterwards; contact keys end 1-2 cm apart | `cleanup.resolve_body`, `resolve_hands`; gate `push_mm` <= 15 |
| "elbows go through the body", "elbows too tucked in" (v4) | elbow chosen only for the wrist, preferring the lowest elbow; body check only on hand points: with the hands near the midline the elbow sat in the waist, the forearm came out of the torso (40 of 273 clips) | torso outline from the mesh (radial, so the hollow beside the chest is outside); elbow choice keeps elbow >= 7 cm and forearm >= 4.5 cm clear; `clear_arms` elbow-only swing afterwards (hands exact); neutral-space hands ~30-35 cm in front of the body | `cleanup.use_torso`, `natural_elbow`, `clear_arms`; gate `arm_elbow_m` >= 0.05, `arm_forearm_m` >= 0.015 |
| "arm raised / strained", hands at the hips | keys at head height with the forearm upright; neutral space authored too low | elbow cost against heights near the shoulder; signing space chest to face, sign endings at chin-shoulder height, not with the arm raised; no hip-level hands | gate `elbow_high_m` <= 0.03, `wrist_low_m` >= 1.08 (exceptions listed with a reason) |
| "hand covers the face" (v4) | contact keys solved with the hand in front of the eyes | temple / side contacts where the reference allows; `feasible` checks the body; look at the face view | sheet `face` view (visual) |
| expressionless signing (v4b) | faces were only on WH questions | non-manual markers as standard: reviewed table per sign (WH / rhetorical brows, negation shake + frown, nod, OO / CHA / TH, moderate emotion faces); everything else explicitly neutral | `nmm.py`; build refuses a sign with no face decision |
| fingertip inside the torso in model-viewer while every Python metric passed (phase 2, ANSWER) | the gate's mesh check and the audit tool measure the body differently (mesh slices vs an elliptic torso); a hand at the chin with the fingers curled back toward the chest passed one and failed the other | the gate runs the audit tool's own check (`audit_penetration`, a port of audit.js) next to the mesh check; contacts at the mouth / chin sit below the lip, fingers pointing up and away from the chest | gate `body_in_mm` <= 10, `audit_pen_mm` <= 15 |
| app refuses the catalog: "Alias 'anxious' on two signs" (phase 4) | a new sign took an English form that an existing sign already owns; only the Kotlin unit test noticed | `build` collects every form the app already plays (main, original words, synonyms, approved v4) and refuses a new sign that takes one | `vocab_v4.alias_owners`, `build` |
| contact on the base hand missed by 6-9 cm while the solver reported 3 mm (phase 6 REVIEW) | the comfort shift moved the base hand (a non-contact key) to a more comfortable place after the contact points were computed from where it was authored | a base hand that receives a contact is authored in an orientation it holds naturally and pinned with `fixed` | `signkit.fixed`; gate `hand_contact_mm` |
| a sign that reads as another (phase 6 TWENTY = pointing at someone, ONLY in front of the face) | metrics pass; the handshape / direction reads differently from the camera | look at every sheet; prefer the form the reference calls most common | sheets (visual) |
| weak question face on the second signer (phase 5b) | its face shapes move less at the same weight (Rocketbox brows 5-10 mm vs 13-15 mm) | per-signer, per-shape face gain measured against the Original (capped at weight 1) | `library.face_gain` |
| question brows needed without re-authoring approved signs (phase 5b) | the player plays one clip at a time | derived copy: the approved channels reused byte for byte, only head lean + face added; refused when the lean brings a hand deeper into the face | `signs_v4_q.derive`, `vocab_v4.build_questions`, `library.build_derived` |
| fingertip hovering 7-10 cm above the base hand while the gate passed (phase 6 NURSE; phase 7 PEN) | the gate compared a hand-hand contact with its authored world position and only near the other hand's wrist key; hands working together are moved as one and turned by the wrist limits, so the measure missed real misses and reported false ones | measure the fingertip against the other hand's skeleton as posed in the shipped clip; count contacts on the palm / fingers; tip-to-tip within 4 cm | `vocab_v4.hand_contact_rel`, `contact_keys`; gate `hand_contact_mm` |
| a sign fails on one signer only, by a hair (SHOW-ME on Rocketbox M: wrist 55.4 deg) | a broader body puts the same keys across the midline | per-signer key shift with its reason; the Original's sign unchanged | `signer_profile.OVERRIDES` |
| a synonym that names a v4 sign (TOGETHER -> WITH) rejected the whole v4 overlay (phase 6, unit tests) | synonyms were checked against the catalog before the v4 signs were added | `AslAvatarVocabV4.apply` adds the v4 signs first, then checks and applies synonyms over all of them | `AslAvatarVocabV4.apply`; `AslAvatarVocabV4Test` |
| every vocabulary APK ran the old recognizer (found 2026-11-29) | recognition models are git-ignored; this worktree never provisioned them; the app falls back silently and the parity tests skip | provision (`tools/live/provision_live_assets.py` + V4 candidates); the build script refuses to build without them; read the skipped-test list | `I:/AppHear-AvatarVocabV4/build-lab.ps1`; docs/baseline-2026-11-29-avatar.md |
| the phone rejected the whole v4 overlay: "Duplicate ASL alias 'stand' maps to both 'idle' and 'stand'" (found 2026-11-29 on device; every APK since phase 2 STAND) | the neutral pose holds "stand"; `AslAvatarVocabV4.apply` skipped pose aliases in its own check but `AslAnimationCatalog` registers them; STAND predates the main-manifest owner check and no test loaded the real manifests together | `apply` hands a pose form to a new sign (poses are never planned from text) except the pose's own id, then checks every alias incl. poses; `alias_owners` knows the poses (`pose:idle`, incl. the Kotlin-only neutral pose) and `aliases` audits every approved v4 form against the Original catalog | `AslAvatarVocabV4.apply`; `AslVocabV4PoseAliasTest`; `vocab_v4.py aliases` (exit 1 on conflict); `AslVocabV4DeviceInstrumentedTest` |
| approved clips changing by accident | rebuilding from code that moved on | freeze approved work: frozen npz, then the whole approved GLB as the base (`BASE_GLB`, sha checked); every build proves all base actions byte-identical | `vocab_v4.py build` / `check` |

## How a new sign is made (the pipeline)

1. **Reference first.** Read the Lifeprint entry (HandSpeak when Lifeprint has no text); note handshape, location,
   palm / finger direction, movement, repetition, two-hand roles, non-manual markers. If neither has text, use the
   standard dictionary form and say so in the docstring and the tracker.
2. **Author keys** (`signs_v4_*.py`): `@v4(id, english, gloss, meaning, reference)`; contact keys with a `tip`
   through `v4kit.feasible` (`feasible_left` for the left hand); approach keys off the body; neutral space ~30-35 cm in
   front, chest height (y 1.22-1.35); base hand still; ends at chin-shoulder height at most.
3. **Face decision** in `nmm.py`: markers in `SIGNS`, or the id in `NEUTRAL`.
4. **Gate**: `python -I tools/avatar_signs_v2/vocab_v4.py gate <id ...>` must PASS (exceptions only in
   `GATE_EXCEPTIONS`, with the reason).
5. **Look**: `sheet <out.jpg> <ids> --views=front,q34,side` and `--views=face,hand`; compare with the reference; fix
   and repeat. Metrics alone missed what the user saw.
6. **Build** (appends to the approved base; refuses gate failures) + **check** (base byte-identical) + **aliases**
   (every v4 English form vs the Original catalog, poses included; must report 0 conflicts) + model-viewer
   checks in the audit tool (0 errors, 0 warnings).
7. **App**: the manifest's `wordsV4` is read by `AslAvatarVocabV4`; unit tests (`AslAvatarVocabV4Test`,
   `AslVocabV4FallbackReportTest`).
8. **Every signer**: `library.py build authored` (and `derived`) re-solves the new keys on each extra signer with the
   same gate; `library.py glb` writes its GLB; `both_sheet.py` puts both signers side by side; the audit tool checks
   both characters (`review_inventory.py`). A sign that fails on a signer is fingerspelled by that signer only.
9. **User review** in the audit tool; approved -> freeze (the next approved build becomes `BASE_GLB`).

## Known limits

- Approved signs from before the gate (AFTER-era phase 1, older v3 clips) are frozen as approved; 14 phase-1 signs
  fall short of the new arm / bend targets by small margins (elbows 2-5 cm from the torso, bends 55-59 deg). They are
  not changed unless the user asks.
- Faces for emotion signs follow meaning; the references give no intensity, so they are moderate and need review.
- Fingertip contacts on the nose, throat or chin with the finger pointing into the body, and hands crossed flat on
  the chest (phase 4: BORED, THIRSTY, MISS, REST) do not pass the gate yet: the forearm cannot follow the
  orientation, or the audit tool's simple torso / head shapes count the hand as inside. Proven workaround where the
  reference allows: contact from the side or below (ANSWER, QUIET, PATIENT), or stop the tips 1-2 cm off the body.
  These signs stay fingerspelled until a contact-aware solver for the face / neck exists.
- A fingertip resting on the base hand while the dominant hand's bulk sits over it (NURSE, PEN) is pushed off by the
  hand-collision pass: deferred until `cleanup.resolve_hands` lets the touching finger through.
- A sign that fails the gate or the sheets after three rounds is deferred, not forced (phase 3 CHANGE, BORROW;
  phase 4 EXCITED and the four above).
- Gradle unit tests read the assets at run time: after an asset-only change run `testDebugUnitTest --rerun`.
- Non-manual markers on single words only; sentence-level markers (yes/no question brows across a phrase) need the
  phrase phase.

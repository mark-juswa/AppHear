# Avatar audit: view, check and review every deployed avatar clip

Tool: `tools/avatar_audit/` (2026-11-27). Local only; nothing is uploaded. Data (inventory, thumbnails, check results,
your reviews): `I:\AppHear-AvatarAudit`.

## Start

```
python -I tools/avatar_audit/inventory.py I:/AppHear-AvatarAudit
python -I tools/avatar_audit/thumbs.py I:/AppHear-AvatarAudit        (optional, ~1 min, Original character)
python -I tools/avatar_audit/serve.py I:/AppHear-AvatarAudit
```

Open http://127.0.0.1:8770/tools/avatar_audit/audit.html in Chrome (a wide window works best).

## What it covers

- **Original character** (default; Text-to-ASL, SIGN IT replies, two-device receiver): every clip in the catalog —
  226 words, the 6 v2 question signs, 26 v2 letters, the neutral pose — plus the 32 v1 clips that v2 replaced,
  for comparison. All play from the same GLB as the app (`fingerspelling-avatar-v2.glb`).
- **New character** (Settings option): its 52 clips in `vnext/shared-alphabet.glb` (meshopt/KTX2, same decoders as
  the app).

## How to review

- Left list: filters (type, in the app now / replaced v1, check result, review state), search, "worst checks first"
  sort, 4-frame thumbnails (Original).
- Centre: the clip in model-viewer 4.3.1 (the app's player): play/pause, 0.1–1× speed, frame step, scrubber, loop,
  cameras (front, sides, 3/4, hand close-up, face), **Follow hand** (camera tracks the dominant hand) and
  **Compare v1/v2**, and **then rest** (r): after the clip, blend into the relaxed pose the way the app does after the
  last sign. Letter clips end with the hand still raised on purpose (letters chain without dropping the arm); the
  return to rest is played by the app: Text-to-ASL and the two-device receiver blend to rest in ~0.22 s after the last
  sign; the SIGN IT / conversation reply hides the avatar when it finishes. The timeline shows wrist speed (cyan), hand-in-body depth (red) and finger hyperextension
  (yellow); flag ticks on top; click to seek.
- Right: references (Lifeprint, HandSpeak, SigningSavvy), automatic flags (click = jump to that moment), and your
  review: OK / Minor / Needs fix / Wrong sign, issue tags (handshape, fingers, thumb, palm, location, movement,
  timing, two hands, wrist twist, hand through body, mesh distortion, face, start/end pose, wrong sign) and notes.
  Saved automatically to `reviews.json` (previous copy kept as `.bak`). **Export CSV** = everything in one table.
- **◀ Prev / Next ▶ / Next unreviewed ▶▶** (keys ↑/↓ or p/n, u): walk the list as filtered and sorted. Every move saves
  the current review first (verdict and tags save at once, notes after 0.5 s or on leaving the box; "saved ✓ time"
  shows it). Closing the tab saves too, and the browser keeps a copy that is merged back if a save failed.
- The tool reopens on the clip you were on, with the same character, filters, sort and search.
- Other keys: space play, `,` `.` frame, 1–4 verdict, f follow hand, c compare, r then rest.

## Automatic checks ("Run checks", ~30 s per character)

Sampled at 30 fps on model-viewer's own skeleton (both rigs). They point at frames to look at; they do not judge
whether the sign is correct ASL.

| Check | Flags when |
|---|---|
| finger bends backwards | a finger joint is hyperextended (MCP < -35°, PIP/DIP < -25°) |
| finger over-bent | MCP > 105°, PIP > 125°, DIP > 100° |
| fingers spread apart | neighbouring straight fingers > 40° apart in the palm plane |
| finger snaps | a finger bone turns > 40° in one frame relative to its parent segment (2026-11-27: was a signed bend angle, which flipped sign on sideways bends and over-reported) |
| hand turns | the hand rotates > 45° in one frame |
| arm jumps | wrist faster than 3 m/s (natural signing peaks ~1–2.5) |
| wrist bent | hand > 80° from the forearm line |
| hand inside body/head | wrist, palm or a fingertip > 1.5 cm inside an approximate torso / head volume |
| no motion / arm still | word clips where nothing or only the fingers move |
| letter placement | letters held low or across the body; left hand doing the signing |
| start / end away from rest | word clips (hard-cut by the player) that do not start/end near the rest pose |
| duration | catalog clock vs clip length |

## First results (2026-11-27, live clips only)

| Character | Clips | No flags | With errors | Warnings only | Errors by check |
|---|---|---|---|---|---|
| Original | 259 | 65 | 137 | 51 | finger snaps 83, bends backwards 81, arm jumps 42, hand turns 35, spread 30, wrist 24, over-bent 10, in body 6 |
| New | 52 | 2 | 18 | 32 | arm jumps 10, finger snaps 10, bends backwards 8, spread 6, wrist 3, over-bent 2, in body 1 |

Spot checks of rendered frames confirmed the flags are real: e.g. HELLO and WHEN v1 jump from rest to the sign in
1–2 frames; ALL has a middle fingertip rotated ~160°; COUNTRY puts the hand ~9 cm into the chest; ANY, CLEAN,
THING, LET, BECOME show broken finger rotations. The v2 letters and questions have no errors except WHEN v2
(wrist bent 120° while circling; worth fixing) and G/H (81°, borderline).

Next: review the flagged clips by eye in the tool (sort "worst checks first"), mark verdicts, then fix in priority
order (pops and broken fingers first, they read as glitches).

## v3 fixes (2026-11-27)

The audited clips rated needs fix / minor have v3 versions ([avatar-words-v3.md](avatar-words-v3.md)). After
rebuilding the inventory the list shows them with the badge **v3** (filter "fixed v3 only"); the clips they replace
are "before v3" and hidden from "in the app now". **Compare versions** (c) switches between them.

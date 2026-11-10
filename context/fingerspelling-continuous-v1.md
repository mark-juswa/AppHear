# Fingerspell automatic held-letter runtime v1

Approved October5 baseline `b48594c4942d9e9ac0d94ff96396e80b9f049c0a`.
Authoritative app source:
`C:/Users/Gigabyte/.codex/worktrees/fingerspell-continuous-oct05/5. Apphear3`,
branch `codex/fingerspell-continuous-oct05`. Do not patch the preserved manual worktree.

Supervisor-approved automatic held letters, no Start/Done, persistent Settings selection,
exclusive WORD/FINGERSPELL owners. Use confirms the spelling draft. Not fluent-spelling accuracy.

Frozen V2.1 epoch034 geometry/Adapter.v1 `[T,405]` unchanged. Decoder:
`apphear.fingerspelling.single_letter_ctc.v1`; exact singleton CTC, blank27/.5 once, empty/SPACE
refusal. Beam10/greedy remain intact in manual rollback. No model or feature change.

`HeldLetterPolicy` consumes deep-copied CommonObservation raw, retains chronological genuine
observations and masks, and requests a bounded window. A fresh frozen Adapter v1 recomputes
dt/motion for every requested window. No generated landmarks or forward fill.

`ContinuousFingerspell` has exactly one inference worker, no backlog, generation/epoch result
guards; state returns to the camera executor. Transition to WORD joins actual in-flight invocation
via the inference lock. WORD consume remains synchronous and unchanged; no WORD frames enter
the fingerspell model. Shared Candidate01 remains the same perception producer.

Policy asset `fingerspelling/continuous_policy.json`,
`apphear.fingerspelling.held_letter_policy.v1`: window4000ms/max64; minspan1000ms/min4usable;
interval500ms;3same decodes/min1000ms; repeated-letter rearm800ms/min3missing observations.
Operational timing defaults, not correctness confidence or calibrated acceptance thresholds.
Tracking loss can resemble deliberate lowering. Wrong letters can stabilize; confirmation required.

Settings choice defaults WORD and is available only in opted-in fingerspell builds. Unsupported
saved modes fall back to WORD; a failed selected fingerspell model never silently routes to WORD.
Row present in both Profile and Settings. Flags `fingerspell=true`, `fingerspellContinuous=true`;
default/release false. Continuous=false restores manual flow in the same October5 shell.

Engineering gates:169 private/default unit checks;54 exact singleton parity fixtures;
14 model/1246Adapter raw device checks;2device Settings/automatic-owner tests;3local Context Assist
checks; protected sources/models/237priorAPK assets identical. Supervisor confirms automatic flow
and WORD restoration. No qualified signer/all26 accuracy or fluent evaluation. No retraining.

Gate report `docs/apphear-fingerspelling-continuous-gate-2026-10-08.md`; evidence
`artifacts/fingerspelling_continuous_01/summary.json` in the research workspace.


## Fingerspell presentation clarification — 2026-10-08

CURRENT SIGN = presentation-only latest valid singleton decode (`currentLetter`); RECOGNIZED =
confirmed + stabilized draft spelling. Tentative letter does not change accumulation. No new feature
schema, threshold or decoding policy. Missing/empty/reset clears current display; stale results
cannot overwrite it. This supersedes earlier hiding of CURRENT SIGN. Controls remain hidden.
Source: HeldLetterPolicy / FingerspellSnapshot / ContinuousFingerspell.emit / Activity renderer,
active October5 checkout.170host and5Xiaomi checks pass. WORD/model/camera contracts unchanged.

## Streaming letter commits (experimental flag) - 2026-11-10

Problem: held-letter mode waits >=2 s per letter (minspan1000 + 3 decodes 500 ms apart over >=1000 ms)
and a handshape change in place does not commit: the window grows from the last commit and keeps the
old letter, so the singleton grammar returns the latched letter or empty until hand absence (rearm)
clears it. Recorded session `fingerspelling_long_spelling_01/reported_session.json`: after A commits,
decodes stay A then empty for ~17 s; Y decodes at once after the hand left the camera.

Flag `-PfingerspellStreaming=true` (needs fingerspell + fingerspellContinuous; default/release false)
selects `StreamingLetterPolicy`. Asset `fingerspelling/streaming_policy.json`
(`apphear.fingerspelling.streaming_letter_policy.v1`, debug assets): whole segment (<=64 obs) decoded
every observation with the frozen model's greedy CTC path (blank27/.5); each letter carries its onset
time; letters older than freeze1500ms freeze, newer ones form a revisable tail shown at once.
Same letter again only with usable-hand blank frames between runs, or after hand absence (800 ms/3 obs).
Same frozen model, Adapter, perception and single worker. Held-letter flow unchanged when flag is off.

Offline replay `tools/fingerspelling/streaming_policy_replay.py` (FSBoard DEV phone view, held-out
signers, report half 128 sequences, no-SPACE CER): full-sequence greedy 41.8%, held-letter 96.8%
(emits 3% of letters), streaming 43.7%. 3x slowed proxy: 43.4% / 83.9% / 52.7%. Not live accuracy;
the model ceiling (~40% CER) and ~6 obs/s phone cadence remain the accuracy limits.

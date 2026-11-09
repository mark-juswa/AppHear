# Guided demo flow v2: analysis and redesign (2026-11-09)

Status: proposal, not built. Replaces the pacing rules in `guided-conversation-demo-plan.md`
sections 12-18 once approved. The question bank, matcher, answer choice and settings stay.

## 1. What went wrong in testing, and why

| Concern | Cause in the current build |
|---|---|
| Turn-taking (palitan) is confusing | Every hand-off is guessed from a sensor: end of speech, hands up = signer started, hands down = finished, auto-say countdown, listening restarts. When one guess is wrong the turn flips at the wrong moment, and nothing on screen says clearly whose turn it is. |
| Words appear too fast while signing | CURRENT SIGN words are paced by every camera frame with a raised arm (`activeFrames`), about 1.7 words per second regardless of what the signer is doing. It does not follow signs. |
| Answer ended early / late (many rounds of fixes) | The end of the answer was inferred from hand detection, then hand + pose, then sign counts. The recognizer is too slow to help (6-12 s per sign at ~4 fps), so every rule was a compromise. |
| Long wait after the answer | Auto-say waits for 3.5 s of stillness, then counts down 3 s, so the answer is spoken 6-7 s after it appears (log: `demo_message` then `auto_say` 6.5 s later). |
| Popups, mode switches, dialogs | Name answers switch to fingerspelling and back; the spelling-review dialog and "Word mode" popups leaked in (since fixed, but the switching itself is fragile). |
| Fingerspelled names incomplete | The fingerspelling model reads one letter every 3-4 s at the phone's frame rate; fast spelling gives 1-2 letters. |
| Mic and signing overlap | Listening restarts by itself after "not heard" while the signer may already be signing; nothing stops the mic once signing starts. |
| Too many controls | SAY IT, STOP, LISTEN, TYPE REPLY, SIGN IT, card buttons, volume keys, chevron tray. |

The common root: the simulation tries to infer each step from noisy signals, and the real recognizer is
too slow to drive it. For a scripted simulation, the flow should be **simple and predictable**, with
only two signals it can trust: the hearing person's speech finishing, and the signer's arms being up or
down (body pose, which works at 4 fps).

## 2. Redesigned flow: three clear turns

One big status line at the top of the sheet always says whose turn it is.

1. **ASK** (hearing person). Status: "Ask a question". Mic on, live words shown. Ends when speech
   recognition returns the final text (reliable), or SEND when typing. The question is matched; if it is
   not in the list: "Not in this conversation - ask another" and the mic stays on.
2. **SIGN** (Deaf signer). Status: "Your turn to sign". Mic **off** for the whole turn. The question stays
   visible at the top so the signer can read it.
   - Nothing appears until the signer raises their arms.
   - The answer is split into **beats, one per sign** (e.g. `ME | LEARN | I-T` gives
     `I am | taking | Information Technology`). While the arms are up, one beat appears about every
     1.2 s (one sign's length). If the arms drop, it pauses. So the words follow the signing rhythm
     instead of every camera frame.
   - When the arms go down after the last beat (about 1 s), or stay down for 2 s with beats left, the
     rest appears and the answer is complete.
   - CURRENT SIGN and MESSAGE show the same sentence at the end, as now.
3. **SPEAK** (app). The complete sentence is spoken right away (no stillness wait, no countdown), then
   the app goes straight back to **ASK**.

The presenter can always move things on: volume-down (or a clicker) = reveal the next beat now /
finish the answer; volume-up = redo the answer. With "Presenter control only" on, beats appear only on
the key, which is the most reliable for the defense.

## 3. Simplifications

- **Names and places:** no switch to fingerspelling mode. The name is listed in the bank (`known`, one
  per question for the demo) and revealed letter by letter at fingerspelling pace (about 0.7 s per letter
  while the arms are up). This removes the mode switching, popups and partial readings.
  Alternatively keep real fingerspelling for names only (slower, may be incomplete).
- **Which answer:** if a question has alternatives, the presenter picks before signing (a small row of
  choices on the card), or the first one is used. Gemini choosing from 1-2 recognized signs is unreliable
  at 4 fps and adds a delay; it stays only for matching unclear spoken questions.
- **Recognizer:** keeps running (honest: the camera is live), but its output is not used for pacing.
- **Controls during the demo:** one primary pill whose label follows the turn (LISTENING / SIGNING /
  SPEAKING), plus TYPE and END on the card. SIGN IT (avatar) only on request.
- **Timings in one file** (`assets/guided_demo/pacing_v1.json`): seconds per beat, per letter, rest to
  finish, so they can be tuned without code.

## 4. What stays

Question bank and any-order matching (phone first, Gemini when unsure), online speech recognition,
MESSAGE showing the answer only after signing, no on-screen "scripted" label, offline operation
(except Gemini question matching), Settings switch, Recognition tool tray.

## 5. Build steps

1. Pure turn/beat model (`DemoTurn`: ASK / SIGN / SPEAK, beat timing) with unit tests for: beats pause
   when arms drop, finish rules, key overrides, mic never on during SIGN.
2. Bank: `beats` split in answers (`" | "` in the answer text; even split when missing), names in `known`.
3. Replace the pacing code in `GuidedDemoController`; remove the demo's fingerspelling mode switch and
   the auto-say countdown in demo mode; status line in the sheet.
4. Pacing file, phone test, log events per turn.

## 6. Decisions for the user

1. Pacing: arms-up beats with key override (recommended), or presenter keys only?
2. Names: listed name revealed letter by letter (recommended), or real fingerspelling reading?
3. Alternatives: presenter picks before signing, or always the first answer?

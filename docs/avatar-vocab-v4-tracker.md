# Avatar vocabulary v4: phase 1 tracker (2026-11-28)

41 new authored signs (`SIGN_<ID>_V4`), build sha a44f02a0ba27 (round-2 GLB + 41 actions; all 1105 round-2 actions byte-identical). Model-viewer checks in the audit tool: 41 clean, 0 warnings, 0 errors. Status of every sign: **awaiting your review** (audit tool, filter "new v4 only").

Columns (`tools/avatar_signs_v2/vocab_v4.py verify`): contact = worst error of a contact key (mm; approach keys that sit off the body on purpose and touching hands held 1-3 cm apart by the hand collision show here too), push = how far the body check moved a hand (mm), bend = largest hand-to-forearm angle (deg; bind pose 18, approved round-2 clips up to 72), flip = largest hand turn between frames (deg; approved up to 23), elbow = highest elbow vs its shoulder (m; approved forehead signs reach +0.03).

| Gloss | English forms | Reference | Contact mm | Push mm | Bend deg | Flip deg | Elbow m | Notes for review |
|---|---|---|---|---|---|---|---|---|
| NOT | not | [ref](https://www.lifeprint.com/asl101/pages-signs/n/not.htm) | 4 | 0 | 17 | 13 | -0.22 |  |
| FUTURE | will, future, gonna | [ref](https://www.lifeprint.com/asl101/pages-signs/w/will.htm) | 0 | 0 | 18 | 16 | -0.11 |  |
| FINE | fine | [ref](https://www.lifeprint.com/asl101/pages-signs/f/fine.htm) | 4 | 0 | 10 | 15 | -0.21 | Fingers end ~30 deg above horizontal (not straight up): the 12 deg radial wrist limit does not allow more with the thumb on the chest. Your call. |
| IX | it, this, there | [ref](https://www.lifeprint.com/asl101/pages-signs/i/it.htm) | 0 | 0 | 24 | 16 | -0.20 | Pointing sign for it / this / there; points to the right side (no set referent). |
| WE | we | [ref](https://www.lifeprint.com/asl101/pages-signs/w/we.htm) | 30 | 20 | 54 | 19 | -0.18 | Lifeprint gives images only; authored as US with an index finger (right chest to left chest). |
| FOR | for | [ref](https://www.lifeprint.com/asl101/pages-signs/f/for.htm) | 8 | 7 | 32 | 17 | -0.10 |  |
| TALK | talk, speak with voice | [ref](https://www.lifeprint.com/asl101/pages-signs/t/talk.htm) | 5 | 0 | 10 | 16 | -0.21 |  |
| I-LOVE-YOU | i love you, love you | [ref](https://www.handspeak.com/word/1098/) | 0 | 0 | 22 | 18 | -0.20 |  |
| FORGET | forget, forgot, forgotten | [ref](https://www.lifeprint.com/asl101/pages-signs/f/forget.htm) | 4 | 0 | 22 | 20 | -0.03 |  |
| DON'T-KNOW | don't know, dont know, do not know, dunno | [ref](https://www.lifeprint.com/asl101/pages-signs/d/dont-know.htm) | 7 | 7 | 39 | 21 | -0.12 |  |
| CAN | can, could, able, possible | [ref](https://www.lifeprint.com/asl101/pages-signs/c/can.htm) | 0 | 0 | 26 | 14 | -0.20 |  |
| CAN'T | can't, cant, cannot, can not, couldn't, couldnt | [ref](https://www.lifeprint.com/asl101/pages-signs/c/cant.htm) | 24 | 0 | 33 | 13 | -0.20 |  |
| DON'T | don't, dont, do not, doesn't, doesnt, didn't, didnt | [ref](https://www.lifeprint.com/asl101/pages-signs/d/dont.htm) | 0 | 0 | 29 | 14 | -0.19 | Lifeprint gives images only; authored from the standard form (crossed flat hands sweep apart) + head shake. |
| NOT-YET | not yet | [ref](https://www.lifeprint.com/asl101/pages-signs/n/not-yet.htm) | 6 | 0 | 50 | 16 | -0.17 | Located beside the hip by nature (as LATE); the forearm swings back, TH mouth, slight head shake. |
| THAT | that | [ref](https://www.lifeprint.com/asl101/pages-signs/t/that.htm) | 44 | 0 | 38 | 16 | -0.21 |  |
| ALSO | also, too, as well | [ref](https://www.lifeprint.com/asl101/pages-signs/a/also.htm) | 0 | 0 | 28 | 15 | -0.20 |  |
| WITH | with, together with | [ref](https://www.lifeprint.com/asl101/pages-signs/w/with.htm) | 0 | 0 | 14 | 14 | -0.22 |  |
| ABOUT | about | [ref](https://www.lifeprint.com/asl101/pages-signs/a/about.htm) | 14 | 0 | 55 | 14 | -0.21 |  |
| LATER | later, after a while | [ref](https://www.lifeprint.com/asl101/pages-signs/l/later.htm) | 51 | 0 | 21 | 18 | -0.22 |  |
| NIGHT | night | [ref](https://www.lifeprint.com/asl101/pages-signs/n/night.htm) | 0 | 0 | 54 | 16 | -0.14 |  |
| NEXT | next | [ref](https://www.lifeprint.com/asl101/pages-signs/n/next.htm) | 0 | 0 | 59 | 14 | -0.17 | Wrist bend 59 deg at the top of the arc (approved clips go up to 72). |
| LAST | last, final, finally | [ref](https://www.lifeprint.com/asl101/pages-signs/l/last.htm) | 64 | 0 | 38 | 13 | -0.15 |  |
| BEFORE | before, earlier, prior | [ref](https://www.handspeak.com/word/177/) | 75 | 6 | 37 | 15 | -0.22 |  |
| AFTER | after, afterward, afterwards | [ref](https://www.lifeprint.com/asl101/pages-signs/a/after.htm) | 0 | 0 | 22 | 15 | -0.14 |  |
| STILL | still | [ref](https://www.lifeprint.com/asl101/pages-signs/s/still.htm) | 0 | 0 | 20 | 17 | -0.18 |  |
| REMEMBER | remember, remembered, recall | [ref](https://www.handspeak.com/word/1797/) | 55 | 0 | 19 | 18 | -0.08 | Fist at the temple (HandSpeak), elbow down; raised arm like FATHER / KNOW. |
| AGREE | agree, agreed | [ref](https://www.handspeak.com/word/54/) | 9 | 12 | 37 | 20 | -0.16 |  |
| DISAGREE | disagree, disagreed | [ref](https://www.handspeak.com/word/584/) | 8 | 6 | 45 | 17 | -0.16 |  |
| HAPPEN | happen, happened, happens, occur | [ref](https://www.lifeprint.com/asl101/pages-signs/h/happen.htm) | 0 | 0 | 19 | 21 | -0.19 |  |
| PROBLEM | problem, problems, trouble | [ref](https://www.lifeprint.com/asl101/pages-signs/p/problem.htm) | 0 | 0 | 44 | 14 | -0.17 |  |
| WORRY | worry, worried, worrying, anxious | [ref](https://www.lifeprint.com/asl101/pages-signs/w/worry.htm) | 0 | 0 | 22 | 14 | -0.21 | Lifeprint gives no handshape; authored as flat hands circling alternately, kept below the face. |
| CAREFUL | careful, be careful, carefully, take care | [ref](https://www.lifeprint.com/asl101/pages-signs/c/careful.htm) | 0 | 0 | 35 | 11 | -0.20 | Tap version (K on K, twice), which Lifeprint gives for "take care"; also used for "careful". |
| FUN | fun | [ref](https://www.lifeprint.com/asl101/pages-signs/f/fun.htm) | 30 | 0 | 55 | 19 | -0.17 | Lifeprint gives images only; authored from the standard form (H from the nose down onto the left H). |
| HOPE | hope, hoping, hoped | [ref](https://www.lifeprint.com/asl101/pages-signs/h/hope.htm) | 6 | 1 | 28 | 17 | -0.13 | Lifeprint page is empty; authored from the formal form (index at forehead, then facing flat hands that bend twice). |
| MAYBE | maybe, perhaps, might, possibly | [ref](https://www.lifeprint.com/asl101/pages-signs/m/maybe.htm) | 0 | 0 | 16 | 17 | -0.20 |  |
| WONDERFUL | wonderful, great, amazing, awesome, excellent | [ref](https://www.lifeprint.com/asl101/pages-signs/w/wonderful.htm) | 0 | 0 | 22 | 20 | -0.21 |  |
| WHAT'S-UP | what's up, whats up, sup, what's new, whats new | [ref](https://www.lifeprint.com/asl101/pages-signs/w/whats-up.htm) | 0 | 0 | 51 | 20 | -0.21 |  |
| SIGN | sign, signs, signing | [ref](https://www.lifeprint.com/asl101/pages-signs/s/sign.htm) | 0 | 0 | 22 | 19 | -0.22 | Older index-finger circles form (Lifeprint) - easier to read on the avatar than the S-5 flick. |
| LANGUAGE | language, languages | [ref](https://www.lifeprint.com/asl101/pages-signs/l/language.htm) | 0 | 0 | 22 | 20 | -0.20 |  |
| VERY | very | [ref](https://www.lifeprint.com/asl101/pages-signs/v/very.htm) | 0 | 0 | 22 | 25 | -0.21 | Lifeprint names the handshape only; authored as V fingertips meeting, then arcing apart. |
| BUT | but, however | [ref](https://www.handspeak.com/word/290/) | 0 | 0 | 23 | 21 | -0.20 |  |

## v4b (2026-11-28): your review of phase 1

35 OK (frozen as reviewed; 13 of them got an elbow-only repair and / or a face, hands unchanged). Reworked with the
arm-clearance finishing pass and hands moved 4-5 cm forward:

| Sign | Your note | Elbow / forearm clearance before -> after (cm) |
|---|---|---|
| AFTER | hands go through the body | -2.5 / -5.3 -> +6.7 / +6.6 |
| AGREE | hands go through the body (both elbows) | -2.3 / -0.7 -> +6.2 / +7.1 |
| ALSO | both hands go through the body | -5.7 / -3.4 -> +6.7 / +7.5 |
| LAST | hand goes through the body | -1.3 / -6.9 -> +7.1 / +6.0 |
| CAREFUL | elbows too tucked in | -0.9 / +1.3 -> +7.0 / +8.0 |
| IX | arm to elbow too tucked in | -5.6 / +1.0 -> +6.5 / +8.7 |

Faces (non-manual markers) added to phase-1 signs: see docs/avatar-vocab-v4.md (v4b). All need your review: audit tool
filter "changed in v4b".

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

## Phase 2 (2026-11-28): numbers, days, school and classroom (42 new signs)

Build sha c442aac8adb9: the approved v4b GLB + 42 actions; all 1146 approved actions byte-identical (`check`). Every
sign passed the quality gate (`vocab_v4.py gate`) before the build; model-viewer checks in the audit tool: 42 clean,
0 errors, 0 warnings. Status of every sign: **awaiting your review** (audit tool, filter "new in phase 2").

Columns: face = non-manual markers (`nmm.py`), contact / hand = worst body / hand-to-hand contact error (mm),
bend = hand-to-forearm angle (deg, limit 55), flip = largest hand turn between frames (deg, limit 25),
elbow / forearm = clearance from the torso (cm, limits 5 / 1.5), s = duration.

| Gloss | English forms | Reference | Face | Contact mm | Hand mm | Bend | Flip | Elbow cm | Forearm cm | s | Notes for review |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ONE | one, 1 | [ref](https://www.lifeprint.com/asl101/pages-signs/n/numbers1-10.htm) | neutral | 0 | 0 | 33 | 17.9 | 7 | 9 | 1.6 |  |
| TWO | two, 2 | [ref](https://www.lifeprint.com/asl101/pages-signs/n/numbers1-10.htm) | neutral | 0 | 0 | 33 | 17.9 | 7 | 9 | 1.6 |  |
| THREE | three, 3 | [ref](https://www.lifeprint.com/asl101/pages-signs/n/numbers1-10.htm) | neutral | 0 | 0 | 33 | 17.9 | 7 | 9 | 1.6 |  |
| FOUR | four, 4 | [ref](https://www.lifeprint.com/asl101/pages-signs/n/numbers1-10.htm) | neutral | 0 | 0 | 33 | 17.9 | 7 | 9 | 1.6 |  |
| FIVE | five, 5 | [ref](https://www.lifeprint.com/asl101/pages-signs/n/numbers1-10.htm) | neutral | 0 | 0 | 33 | 17.9 | 7 | 9 | 1.6 |  |
| SIX | six, 6 | [ref](https://www.lifeprint.com/asl101/pages-signs/n/numbers1-10.htm) | neutral | 0 | 0 | 22 | 19.3 | 9 | 10 | 1.6 | Lifeprint shows 6-9 in images only: standard forms (thumb on little / ring / middle / index finger), palm forward. |
| SEVEN | seven, 7 | [ref](https://www.lifeprint.com/asl101/pages-signs/n/numbers1-10.htm) | neutral | 0 | 0 | 22 | 19.3 | 9 | 10 | 1.6 |  |
| EIGHT | eight, 8 | [ref](https://www.lifeprint.com/asl101/pages-signs/n/numbers1-10.htm) | neutral | 0 | 0 | 22 | 19.3 | 9 | 10 | 1.6 |  |
| NINE | nine, 9 | [ref](https://www.lifeprint.com/asl101/pages-signs/n/numbers1-10.htm) | neutral | 0 | 0 | 22 | 19.3 | 9 | 10 | 1.6 |  |
| TEN | ten, 10 | [ref](https://www.handspeak.com/word/3357/) | neutral | 0 | 0 | 10 | 13.3 | 8 | 9 | 1.8 |  |
| MONDAY | monday | [ref](https://www.lifeprint.com/asl101/pages-signs/m/monday.htm) | neutral | 0 | 0 | 22 | 18.1 | 9 | 10 | 2.5 | Palm forward-left, as the fingerspelled M (easier to read than palm back). |
| TUESDAY | tuesday | [ref](https://www.lifeprint.com/asl101/pages-signs/t/tuesday.htm) | neutral | 0 | 0 | 22 | 18.1 | 9 | 10 | 2.5 | Palm forward-left, as the fingerspelled T. |
| WEDNESDAY | wednesday | [ref](https://www.lifeprint.com/asl101/pages-signs/w/wednesday.htm) | neutral | 0 | 0 | 38 | 17.7 | 7 | 9 | 2.6 |  |
| THURSDAY | thursday | [ref](https://www.lifeprint.com/asl101/pages-signs/t/thursday.htm) | neutral | 0 | 0 | 36 | 17.5 | 6 | 9 | 2.6 | Lifeprint: H pointing up (U shape with the fingers up), small circles. |
| FRIDAY | friday | [ref](https://www.lifeprint.com/asl101/pages-signs/f/friday.htm) | neutral | 0 | 0 | 22 | 18.1 | 9 | 10 | 2.5 |  |
| SATURDAY | saturday | [ref](https://www.lifeprint.com/asl101/pages-signs/s/saturday.htm) | neutral | 0 | 0 | 22 | 18.1 | 9 | 10 | 2.6 |  |
| SUNDAY | sunday | [ref](https://www.lifeprint.com/asl101/pages-signs/s/sunday.htm) | neutral | 0 | 0 | 22 | 18.5 | 7 | 7 | 3.0 |  |
| WEEKEND | weekend | [ref](https://www.lifeprint.com/asl101/pages-signs/w/weekend.htm) | neutral | 0 | 32 | 32 | 15.6 | 7 | 5 | 2.1 |  |
| QUESTION | question, questions | [ref](https://www.handspeak.com/word/1754/) | neutral | 0 | 0 | 22 | 19.5 | 7 | 7 | 2.0 |  |
| ANSWER | answer, answers, reply, respond, response | [ref](https://www.handspeak.com/word/90/) | neutral | 18 | 0 | 20 | 13.9 | 7 | 5 | 1.9 | Contact below the lower lip (model-viewer had found the fingertip 4 cm inside the torso; fixed). |
| TEST | test, tests, exam, exams, quiz | [ref](https://www.lifeprint.com/asl101/pages-signs/t/test.htm) | neutral | 0 | 0 | 23 | 17.9 | 7 | 8 | 2.0 |  |
| HOMEWORK | homework, assignment, assignments | [ref](https://www.lifeprint.com/asl101/pages-signs/h/homework.htm) | neutral | 2 | 0 | 32 | 16.0 | 7 | 7 | 2.1 |  |
| STUDY | study, studying, studied | [ref](https://www.lifeprint.com/asl101/pages-signs/s/study.htm) | neutral | 0 | 0 | 33 | 13.2 | 9 | 9 | 2.1 |  |
| PAGE | page, pages | [ref](https://www.lifeprint.com/asl101/pages-signs/p/page.htm) | neutral | 0 | 28 | 16 | 16.0 | 7 | 8 | 1.9 |  |
| PENCIL | pencil, pencils | [ref](https://www.lifeprint.com/asl101/pages-signs/p/pencil.htm) | neutral | 0 | 0 | 24 | 15.4 | 6 | 5 | 2.2 |  |
| LIBRARY | library, libraries | [ref](https://www.lifeprint.com/asl101/pages-signs/l/library.htm) | neutral | 0 | 0 | 22 | 18.1 | 8 | 8 | 2.2 |  |
| BATHROOM | bathroom, restroom, toilet, washroom, comfort room, cr | [ref](https://www.lifeprint.com/asl101/pages-signs/b/bathroom.htm) | neutral | 0 | 0 | 22 | 18.1 | 9 | 10 | 2.0 |  |
| LUNCH | lunch | [ref](https://www.lifeprint.com/asl101/pages-signs/l/lunch.htm) | neutral | 3 | 0 | 12 | 15.1 | 7 | 7 | 1.8 |  |
| BREAKFAST | breakfast | [ref](https://www.lifeprint.com/asl101/pages-signs/b/breakfast.htm) | neutral | 0 | 0 | 13 | 17.7 | 9 | 10 | 2.5 |  |
| GROUP | group, groups, team | [ref](https://www.lifeprint.com/asl101/pages-signs/g/group.htm) | neutral | 0 | 0 | 23 | 13.0 | 7 | 8 | 2.0 |  |
| GRADE | grade, grades, grade level | [ref](https://www.lifeprint.com/asl101/pages-signs/g/grade.htm) | neutral | 0 | 0 | 12 | 13.2 | 7 | 7 | 2.0 |  |
| SCIENCE | science, sciences | [ref](https://www.lifeprint.com/asl101/pages-signs/s/science.htm) | neutral | 0 | 0 | 34 | 22.4 | 9 | 10 | 2.6 | Lifeprint images only: standard dictionary form. |
| ENGLISH | english | [ref](https://www.lifeprint.com/asl101/pages-signs/e/english.htm) | neutral | 0 | 0 | 29 | 13.1 | 9 | 8 | 1.9 | Lifeprint images only: standard dictionary form. |
| HISTORY | history | [ref](https://www.lifeprint.com/asl101/pages-signs/h/history.htm) | neutral | 0 | 0 | 20 | 11.2 | 9 | 11 | 1.9 |  |
| COLLEGE | college, colleges | [ref](https://www.lifeprint.com/asl101/pages-signs/c/college.htm) | neutral | 0 | 0 | 17 | 13.9 | 7 | 7 | 2.2 |  |
| UNIVERSITY | university, universities | [ref](https://www.lifeprint.com/asl101/pages-signs/u/university.htm) | neutral | 0 | 0 | 17 | 13.9 | 7 | 7 | 2.2 |  |
| PRACTICE | practice, practicing, rehearse, exercise | [ref](https://www.lifeprint.com/asl101/pages-signs/p/practice.htm) | neutral | 0 | 0 | 28 | 12.4 | 7 | 7 | 2.1 |  |
| EXPLAIN | explain, explained, explanation, describe, describe | [ref](https://www.lifeprint.com/asl101/pages-signs/e/explain.htm) | neutral | 0 | 0 | 21 | 13.9 | 6 | 6 | 2.2 |  |
| ATTENTION | attention, pay attention, focus, concentrate | [ref](https://www.lifeprint.com/asl101/pages-signs/a/attention.htm) | focus | 0 | 0 | 17 | 14.2 | 7 | 7 | 1.9 |  |
| QUIET | quiet, be quiet, shh, silent, hush | [ref](https://www.lifeprint.com/asl101/pages-signs/q/quiet.htm) | shh | 6 | 0 | 16 | 14.6 | 9 | 4 | 1.8 |  |
| STAND | stand, stand up, standing | [ref](https://www.lifeprint.com/asl101/pages-signs/s/stand.htm) | neutral | 0 | 0 | 30 | 14.9 | 7 | 6 | 1.7 | Lifeprint images only: standard dictionary form (V standing on the left palm). |
| LATE | late | [ref](https://www.handspeak.com/word/1236/) | neutral | 0 | 0 | 50 | 16.1 | 9 | 11 | 1.8 | Signed beside the hip like NOT-YET (gate exception: wrist low, by design). |

Not authored in phase 2 (still fingerspelled): PEN and BUS (Lifeprint: fingerspelled), PARTNER, PROJECT, COPY,
CHECK, NOTES (no reliable written description found), ART and MATH (drafts did not pass the visual review: ART did
not read as the sign, MATH's elbows sat in the body). Candidates to retry with a better reference.

## Phase 3 (2026-11-28): college / university (12 new signs)

Built on the approved phase-2 base (sha c442aac8adb9; all 1188 actions byte-identical) -> sha d8f006f496d8. Gate:
12 PASS; model-viewer: 12 clean, 0 errors, 0 warnings. Status: **awaiting your review** (audit tool, filter "new in
phase 3"). Columns as phase 2.

| Gloss | English forms | Reference | Face | Contact mm | Hand mm | Bend | Flip | Elbow cm | Forearm cm | s | Notes for review |
|---|---|---|---|---|---|---|---|---|---|---|---|
| SEMESTER | semester, semesters, term, terms | [ref](https://www.lifeprint.com/asl101/pages-signs/s/semester.htm) | neutral | 0 | 0 | 22 | 16.8 | 7 | 7 | 2.0 | Two-hand version (base B palm right). |
| LOSE | lose, lost, loses, losing, misplace, misplaced | [ref](https://www.lifeprint.com/asl101/pages-signs/l/lose.htm) | neutral | 0 | 0 | 32 | 12.5 | 7 | 8 | 2.0 | Misplace sense (MORE, then palms drop open); the competition sense (V onto the palm) is a different sign. |
| SCHEDULE | schedule, schedules, timetable | [ref](https://www.lifeprint.com/asl101/pages-signs/s/schedule.htm) | neutral | 0 | 0 | 55 | 19.5 | 6 | 3 | 2.2 |  |
| JOIN | join, joined, joining, enroll, enrolled, participate | [ref](https://www.lifeprint.com/asl101/pages-signs/j/join.htm) | neutral | 0 | 0 | 31 | 11.8 | 7 | 8 | 1.9 |  |
| GRADUATE | graduate, graduated, graduates, graduation | [ref](https://www.lifeprint.com/asl101/pages-signs/g/graduate.htm) | neutral | 0 | 0 | 22 | 13.7 | 7 | 7 | 2.2 |  |
| NUMBER | number, numbers, amount | [ref](https://www.lifeprint.com/asl101/pages-signs/n/number.htm) | neutral | 0 | 30 | 19 | 14.4 | 7 | 6 | 1.9 | Lifeprint: touch, separate, twist, touch again. |
| COST | cost, costs, price, prices, fee, fees | [ref](https://www.lifeprint.com/asl101/pages-signs/c/cost.htm) | neutral | 0 | 0 | 35 | 13.1 | 7 | 8 | 1.8 | Fee / price sense (X strikes the base palm). |
| PICTURE | picture, pictures, photo, photos, photograph | [ref](https://www.lifeprint.com/asl101/pages-signs/p/picture.htm) | neutral | 0 | 0 | 23 | 15.0 | 7 | 7 | 1.9 | C starts beside the jaw, not in front of the face. |
| DORM | dorm, dorms, dormitory, dormitories | [ref](https://www.lifeprint.com/asl101/pages-signs/d/dorm.htm) | neutral | 6 | 0 | 20 | 15.2 | 8 | 6 | 1.9 | D-initialized HOME (cheek near the mouth, then near the ear). |
| FIRST | first, firstly, first place | [ref](https://www.lifeprint.com/asl101/pages-signs/f/first.htm) | neutral | 0 | 39 | 49 | 13.2 | 7 | 8 | 1.8 | Right index strikes the left thumb (the first item of a list). |
| INTERNET | internet, online, web | [ref](https://www.lifeprint.com/asl101/pages-signs/i/internet.htm) | neutral | 0 | 0 | 21 | 13.0 | 6 | 7 | 2.2 | Also plays for online / web (Lifeprint: sign INTERNET for online). |
| FLOOR | floor, floors, ground | [ref](https://www.lifeprint.com/asl101/pages-signs/f/floor.htm) | neutral | 0 | 0 | 21 | 13.7 | 6 | 7 | 1.7 | Lifeprint caption only (show a low, flat surface): low two-hand form. |

New synonym (text only): should / ought to / have to / has to -> NEED (Lifeprint: one sign).
Still fingerspelled: CHANGE, BORROW (images / video only; drafts did not read as the signs), SUBMIT, RETURN, REQUIRE,
DEADLINE, SUBJECT, SECOND (no written description on Lifeprint or HandSpeak), ON (Lifeprint: usually left out), OR
(Lifeprint: a body shift, or fingerspelled).

## Phase 4 (2026-11-28): feelings, needs, actions (8 new signs)

Built on the approved phase-3 base (sha d8f006f496d8; all 1200 actions byte-identical) -> sha ce566ea9cfce. Gate: 8
PASS; model-viewer: 8 clean, 0 errors, 0 warnings. Status: **awaiting your review** (audit tool, filter "new in
phase 4"). Columns as phase 2.

| Gloss | English forms | Reference | Face | Contact mm | Hand mm | Bend | Flip | Elbow cm | Forearm cm | s | Notes for review |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ANGRY | angry, mad, anger, furious | [ref](https://www.lifeprint.com/asl101/pages-signs/a/angry.htm) | angry | 0 | 0 | 55 | 20.5 | 5 | 3 | 1.7 | Lifeprint starts with the fingertips against the stomach; here they start just in front of the lower chest (the stomach contact failed the arm-clearance gate). Angry face (moderate). |
| NERVOUS | nervous | [ref](https://www.lifeprint.com/asl101/pages-signs/n/nervous.htm) | worry | 0 | 0 | 20 | 13.7 | 9 | 10 | 2.4 | Hands palms down, shaking at about 4-5 Hz; worried face. |
| FULL | full, stuffed, full stomach | [ref](https://www.lifeprint.com/asl101/pages-signs/f/full.htm) | neutral | 0 | 0 | 20 | 14.6 | 7 | 8 | 1.9 |  |
| HURT | hurt, hurts, pain, ache, painful, injured | [ref](https://www.lifeprint.com/asl101/pages-signs/h/hurt.htm) | pain | 0 | 0 | 46 | 13.4 | 10 | 11 | 1.7 | Index tips jab toward each other twice and stop ~6 cm apart (the hand collision keeps touching tips apart); pained face. |
| SHARE | share, sharing, shared | [ref](https://www.lifeprint.com/asl101/pages-signs/s/share.htm) | neutral | 0 | 0 | 46 | 11.3 | 7 | 8 | 2.0 | Right little-finger edge brushes along the left index edge (small gap, as other two-hand contacts). |
| BIRTHDAY | birthday, birthdays, happy birthday | [ref](https://www.lifeprint.com/asl101/pages-signs/b/birthday.htm) | pleasant | 0 | 0 | 40 | 17.0 | 6 | 2 | 1.8 | Lifeprint version: middle finger chin, then heart; pleasant face. |
| PATIENT | patient, be patient, patience | [ref](https://www.lifeprint.com/asl101/pages-signs/p/patient.htm) | neutral | 5 | 0 | 21 | 14.6 | 8 | 4 | 1.9 | Able-to-wait sense (thumbnail down the chin), not the medical patient. |
| PUT | put, place, putting | [ref](https://www.lifeprint.com/asl101/pages-signs/p/put.htm) | neutral | 0 | 0 | 27 | 14.5 | 7 | 8 | 1.8 | Handshape from Lifeprint; the forward-down movement is the standard dictionary form. |

Drafted, not shipped (failed the gate or the sheets after three rounds): EXCITED, BORED, THIRSTY, MISS, REST.
Not authored (still fingerspelled): SCARED, FOLLOW, BRING, HURRY, HEAD (images only), CONFUSED (no page), LIGHT
(ambiguous), BREAK (evolving use). TOGETHER = WITH (Lifeprint): follow-up, needs the WITH entry to take the form.

## Phase 5a (2026-11-29): directional phrase clips (5 new)

Built on the approved phase-3 base with phase 4 unchanged (phase-4 actions byte-identical to build-p4) -> sha
7e25a89ce59b. Gate: 5 PASS; model-viewer: phase 4 + 5a, 13 clean, 0 errors, 0 warnings. Status: **awaiting your
review** (audit tool, filter "new in phase 5"). The English forms are multi-word aliases, so each plays inside a
sentence ("can you help me with my homework" -> ... HELP-ME ...). Columns as phase 2.

| Gloss | English forms | Reference | Face | Contact mm | Hand mm | Bend | Flip | Elbow cm | Forearm cm | s | Notes for review |
|---|---|---|---|---|---|---|---|---|---|---|---|
| HELP-ME | help me, you help me, please help me | [ref](https://www.lifeprint.com/asl101/pages-signs/h/help.htm) | neutral | 0 | 0 | 22 | 13.6 | 7 | 8 | 2.0 | A on the left palm; both start out toward the other person and come in to the signer. |
| SHOW-ME | show me | [ref](https://www.lifeprint.com/asl101/pages-signs/s/show.htm) | neutral | 0 | 0 | 30 | 13.7 | 7 | 7 | 2.0 | Index on the held-up left palm; both move from out to in. |
| GIVE-ME | give me, give it to me, give that to me, hand me | [ref](https://www.lifeprint.com/asl101/pages-signs/g/give.htm) | neutral | 0 | 0 | 25 | 23.9 | 9 | 8 | 2.0 | Lifeprint X-hand version, palm up, from arm length to the chest. |
| ASK-ME | ask me, you ask me | [ref](https://www.lifeprint.com/asl101/pages-signs/a/ask.htm) | neutral | 0 | 0 | 23 | 13.4 | 7 | 9 | 1.9 | Index to X moving in; palm sideways-back (fully toward the signer sank the elbow into the body). |
| I-ASK-YOU | ask you, i ask you, let me ask you | [ref](https://www.lifeprint.com/asl101/pages-signs/a/ask.htm) | neutral | 0 | 0 | 22 | 19.3 | 7 | 7 | 1.9 | Index to X moving out toward the other person. |

Not authored: TELL-ME, WASH-HANDS (Lifeprint images / video only).

## Phase 5b (2026-11-29): yes/no-question copies (17 derived)

Approved clip + `yn` marker (brows up, eyes wider, head 4 deg forward); hands byte-identical (shared accessors).
Hand depth = deepest hand point inside the body / face, approved clip -> copy (refused above +3 mm or 10 mm).
Rocketbox M: the same copy from its own clip, brow weights scaled per shape (face gain 1.5-3x).

| Copy | Base clip | Hand depth mm (Original) | Rocketbox M | Notes for review |
|---|---|---|---|---|
| YOU? | SIGN_YOU_HUMAN_RETARGETED_PREVIEW_V3 | 0 -> 0 | yes, 0 -> 0 | |
| UNDERSTAND? | SIGN_UNDERSTAND_HUMAN_AUTHORED_PREVIEW_V3 | 1.8 -> 3.6 | yes, 0 -> 7.2 | hand at the forehead: look at the lean |
| FINISH? | SIGN_FINISH_HUMAN_AUTHORED_PREVIEW_V3 | 0 -> 0 | yes | |
| READY? | SIGN_READY_V3 | 0 -> 0 | yes | |
| OK? | SIGN_OK | 0 -> 0 | no (no OK clip on that signer) | |
| HELP? | SIGN_HELP_V3 | 0 -> 0 | yes | |
| AGAIN? | SIGN_AGAIN_HUMAN_RETARGETED_PREVIEW_V3 | 0 -> 0 | yes | |
| RIGHT? | SIGN_RIGHT_V3 | 0 -> 0 | yes | |
| QUESTION? | SIGN_QUESTION_V4 | 0 -> 0 | yes | |
| HUNGRY? | SIGN_HUNGRY_HUMAN_AUTHORED_PREVIEW_V3 | 1.0 -> 1.0 | yes, 0.5 -> 0.5 | |
| TIRED? | SIGN_TIRED_HUMAN_AUTHORED_PREVIEW_V3 | 0 -> 0 | yes | tired face + question brows |
| EAT? | SIGN_EAT_V3 | 0 -> 2.5 | yes, 0 -> 0 | hand at the mouth |
| HERE? | SIGN_HERE_HUMAN_RETARGETED_PREVIEW_V3 | 0 -> 0 | yes | |
| HARD? | SIGN_HARD_V3 | 0 -> 0 | yes | |
| WATER? | SIGN_WATER_V3 | 0.6 -> 6.5 | yes, 0.9 -> 4.8 | index at the chin: look at the lean |
| BOOK? | SIGN_BOOK_V3 | 0 -> 0 | yes | |
| STUDENT? | SIGN_STUDENT_V3 | 0 -> 0 | yes | |

## Phase 6 (2026-11-29): everyday / school words (9 new signs)

Built on approved-p3h with phases 4, 5a, 5b unchanged in content -> build-p6 sha eed795bb0d46. Gate: 9 PASS on the
Original, 9 PASS on Rocketbox M (last column). Model-viewer: 0 errors, 0 warnings on both. Columns as phase 2 (Hand mm
= hand-to-hand contact).

| Gloss | English forms | Reference | Face | Hand mm | Bend | Flip | Elbow cm | Forearm cm | s | Rocketbox M |
|---|---|---|---|---|---|---|---|---|---|---|
| UP | up | [ref](https://www.lifeprint.com/asl101/pages-signs/u/up.htm) | neutral | 0 | 22 | 19.6 | 7 | 7 | 1.7 | PASS (bend 22, elbow 8 cm) |
| DOWN | down | [ref](https://www.lifeprint.com/asl101/pages-signs/d/down.htm) | neutral | 0 | 34 | 11.4 | 9 | 11 | 1.6 | PASS (bend 30, elbow 9 cm) |
| MAJOR | major, majors, majoring, majored | [ref](https://www.lifeprint.com/asl101/pages-signs/m/major.htm) | neutral | 0 | 19 | 12.1 | 7 | 7 | 1.8 | PASS (bend 20, elbow 7 cm) |
| MATH | math, maths, mathematics | [ref](https://www.lifeprint.com/asl101/pages-signs/m/math.htm) | neutral | 0 | 30 | 14.0 | 6 | 5 | 2.0 | PASS (bend 26, elbow 7 cm) |
| RIDE | ride, rides, riding, rode | [ref](https://www.lifeprint.com/asl101/pages-signs/r/ride.htm) | neutral | 0 | 52 | 12.9 | 6 | 8 | 2.0 | PASS (bend 42, elbow 6 cm) |
| TWENTY | twenty | [ref](https://www.lifeprint.com/asl101/pages-signs/n/numbers11-20.htm) | neutral | 0 | 22 | 19.3 | 9 | 9 | 1.8 | PASS (bend 22, elbow 9 cm) |
| ONLY | just, only | [ref](https://www.lifeprint.com/asl101/pages-signs/j/just.htm) | neutral | 0 | 44 | 21.3 | 5 | 8 | 1.8 | PASS (bend 39, elbow 6 cm) |
| PRINCIPAL | principal, principals | [ref](https://www.lifeprint.com/asl101/pages-signs/p/principal.htm) | neutral | 0 | 31 | 15.1 | 5 | 5 | 2.1 | PASS (bend 30, elbow 7 cm) |

NURSE was built here and removed in phase 7 (the posed-clip hand-contact check: fingertips 6.6-7.2 cm above the
base wrist). Reworked: MAJOR, RIDE (elbows in the waist: hands moved off the midline and forward), TWENTY (G hand pointing forward read as pointing at someone: L hand held up), ONLY (index in front of
the face: lower and to the side), DOWN (pointed forward more than down). Deferred: REVIEW (three rounds).

## Phase 7 (2026-11-29): school words from HandSpeak (5 new signs)

Lifeprint has images only for these; HandSpeak's written description is the source. The gate now measures a
hand-to-hand contact on the clip as it ships (fingertip to the other hand's posed skeleton, `hand_contact_rel`) and
counts contacts on the other hand's palm / fingers, not only near its wrist key. Re-gated with it: every unreviewed
sign (26): SHOW-ME reworked (`feasible` contact turn), NURSE (phase 6) removed, HURT's 6 cm tip gap no longer read as a
contact. Build-p7 sha a2f055e3a544 (1200 approved actions identical, 43 unreviewed signs). Rocketbox M: 5 / 5, plus
SHOW-ME with a per-signer shift (`signer_profile.OVERRIDES`); model-viewer 0 / 0 on both (phases 4-7).

| Gloss | English forms | Reference | Face | Hand mm | Bend | Flip | Elbow cm | Forearm cm | s | Rocketbox M |
|---|---|---|---|---|---|---|---|---|---|---|
| MEETING | meeting, meetings | [ref](https://www.handspeak.com/word/1374/) | neutral | 40 | 19 | 13.2 | 7 | 7 | 1.8 | PASS (hand 30 mm, bend 19) |
| REQUIRE | require, requires, required, requirement, requirements, mandatory, compulsory | [ref](https://www.handspeak.com/word/1804/) | neutral | 40 | 54 | 13.4 | 7 | 7 | 1.9 | PASS (hand 33 mm, bend 48) |
| OUT | out | [ref](https://www.handspeak.com/word/1573/) | neutral | 0 | 24 | 15.0 | 7 | 7 | 1.9 | PASS (hand 0 mm, bend 28) |
| HOLD | hold, holds, holding, held | [ref](https://www.handspeak.com/word/1043/) | neutral | 0 | 10 | 16.2 | 9 | 10 | 1.9 | PASS (hand 0 mm, bend 10) |
| DUE | due, deadline, deadlines | [ref](https://www.handspeak.com/word/6328/) | neutral | 20 | 41 | 14.7 | 7 | 8 | 1.8 | PASS (hand 19 mm, bend 48) |

Deferred: PEN (baby-O tip 9-10 cm above the base palm on the posed clip). Images / video only on both sites (still
fingerspelled): TOPIC / SUBJECT, PROGRAM, PROJECT, AVAILABLE, QUOTE.

# Senya (Apache License 2.0)

AppHear Live recognition (`android/app/src/main/java/com/example/apphear/live/`, copied from the
AppHear Live project @ 13846da) adapts parts of Senya's runtime design and code under the Apache
License 2.0 (see `LICENSE` in this folder):

- the motion segmenter (`live/core/SignSegmenter.kt`), extended from one hand to two;
- the golden-file model check at startup (`live/ml/GoldenCheck.kt`).
- the fingerspelling method (`live/fingerspell/`, AppHear Live @ 3283210): static letter model plus
  hold-vote stabilizer (`LetterStabilizer.kt`), speed segmenter and motion model for J / Z
  (`MotionSegmenter.kt`), retrained on FSboard signers.

Senya itself started from the google-ai-edge/mediapipe-samples hand landmarker example (Apache License 2.0).

The AppHear Live word model weights are derived from ASL Citizen and Sem-Lex data. They are not part
of this repository and must not be committed (see `.gitignore`, `tools/live/provision_live_assets.py`).
The fingerspelling weights are derived from FSboard (Google, CC BY 4.0) signers and are also kept
out of the repository (debug assets `live_fingerspell_01/`, same provision script).

"""Is the low-fps NOT_A_SIGN cliff about sparse rows or about segment boundaries?
DEV clips: (a) official sign span only, (b) span + the segmenter's 150 ms lead pad + 300 ms raise / 200 ms tail,
each at 15 / 8 / 6 / 4 fps (pose held 2 of 3 frames). Reports top-1 correct and argmax == _none rates."""
import json
import sys
from collections import Counter

import numpy as np

sys.path.insert(0, "I:/AppHear-RecognitionReview/eval")
sys.path.insert(0, "I:/AppHearLive/school_vocab/tools")
import fps_sweep as F  # noqa: E402
import streams as S  # noqa: E402
import dev_span_check as D  # noqa: E402
from apphear_live.engine import frames_from_mediapipe, view  # noqa: E402

word = S.load_word()
res = Counter()
for sig, units in D.dev_units(True):
    for c in units[0].clips:
        with np.load(c.path) as d:
            d = {k: d[k] for k in d.files}
        base = frames_from_mediapipe(d, c.width, c.height, fps=30.0, pose_every=1)
        a, b = c.span
        for fps in (15, 8, 6, 4):
            fr = F.resample(base, lambda r, fps=fps: 1000 / fps, 3)
            for name, lo, hi in (("span", a, b), ("padded", a - 450, b + 200)):
                seg = [f for f in fr if lo <= f.t_ms <= hi]
                if sum(f.hand_count > 0 for f in seg) < 2:
                    res[f"{name}/{fps}/empty"] += 1
                    continue
                p = word(view(seg))
                k = int(np.argmax(p))
                res[f"{name}/{fps}/n"] += 1
                res[f"{name}/{fps}/correct"] += int(k == c.label)
                res[f"{name}/{fps}/none"] += int(k == F.NONE)
                res[f"{name}/{fps}/rows"] += len(seg)
out = {}
for name in ("span", "padded"):
    for fps in (15, 8, 6, 4):
        n = res[f"{name}/{fps}/n"]
        out[f"{name}/{fps}"] = dict(n=n, correct=round(res[f"{name}/{fps}/correct"] / n, 3),
                                    none=round(res[f"{name}/{fps}/none"] / n, 3), rows=round(res[f"{name}/{fps}/rows"] / n, 1),
                                    empty=res[f"{name}/{fps}/empty"])
        print(name, fps, json.dumps(out[f"{name}/{fps}"]), flush=True)
open("I:/AppHear-RecognitionReview/eval/span_vs_fps.json", "w").write(json.dumps(out, indent=1))

"""Where do segments fall relative to the official sign span, 15 vs 6 fps (DEV natural)? Per sign: the most
overlapping segment's start / end offset to the span, frames, end reason, model _none prob and decision."""
import json
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, "I:/AppHear-RecognitionReview/eval")
sys.path.insert(0, "I:/AppHearLive/school_vocab/tools")
import fps_sweep as F  # noqa: E402
import streams as S  # noqa: E402
import dev_span_check as D  # noqa: E402
from apphear_live.engine import SegConfig, Segmenter, judge, view  # noqa: E402

orig = S.frames_from_mediapipe
S.frames_from_mediapipe = lambda d, w, h, **kw: orig(d, w, h, fps=30.0, t0=kw.get("t0", 0), pose_every=1)
word = S.load_word()
base = [(sig, *S.build(units, "natural")) for sig, units in D.dev_units(True)]
rows = []
for fps in (15, 6):
    for i, (_, fr, signs) in enumerate(base):
        fr = F.resample(fr, lambda r: 1000 / fps, 3, seed=i)
        seg, segs = Segmenter(SegConfig()), []
        for f in fr:
            s = seg.on_frame(f)
            if s is not None:
                p = word(view(s.frames))
                segs.append((s, p, judge(s.frames, p, 0.30, F.NONE)))
        for sg in signs:
            ov = [(min(s.end_ms, sg["end"]) - max(s.start_ms, sg["start"]), s, p, j) for s, p, j in segs
                  if s.end_ms >= sg["start"] and s.start_ms <= sg["end"]]
            if not ov:
                rows.append(dict(fps=fps, kind="none_seg"))
                continue
            _, s, p, j = max(ov, key=lambda x: x[0])
            rows.append(dict(fps=fps, kind=j[1], n_ov=len(ov), start=s.start_ms - sg["start"], end=s.end_ms - sg["end"],
                             frames=len(s.frames), reason=s.reason, pnone=float(p[F.NONE]),
                             span=sg["end"] - sg["start"], ok=int(j[2][0][0] == sg["label"])))
out = {}
for fps in (15, 6):
    for kind in ("OK", "NOT_A_SIGN"):
        r = [x for x in rows if x["fps"] == fps and x["kind"] == kind]
        if not r:
            continue
        med = lambda k: float(np.median([x[k] for x in r]))  # noqa: E731
        reasons = defaultdict(int)
        for x in r:
            reasons[x["reason"]] += 1
        out[f"{fps}/{kind}"] = dict(n=len(r), start_off=med("start"), end_off=med("end"), frames=med("frames"),
                                     span=med("span"), n_ov=med("n_ov"), multi_seg=sum(x["n_ov"] > 1 for x in r),
                                     reasons=dict(reasons))
        print(fps, kind, json.dumps(out[f"{fps}/{kind}"]), flush=True)
open("I:/AppHear-RecognitionReview/eval/seg_diag.json", "w").write(json.dumps(dict(summary=out, rows=rows)))

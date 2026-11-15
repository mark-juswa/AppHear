"""Does low / jittery phone frame rate alone cause missed signs (NOT_A_SIGN)? DEV streams, app rules (Python twins).

Base frames: MediaPipe VIDEO landmarks at 30 fps, pose every frame. Each condition re-samples them the way the
phone analyser does (KEEP_ONLY_LATEST: next analysed frame >= interval after the previous one) and holds pose for
2 of every 3 kept frames (app: pose every 3rd frame). Then segmenter + view + model + CommitGate + repeat block.
Per sign: correct / wrong / missed, and for missed signs the reason of the overlapping segment(s).
  python -I eval/fps_sweep.py [--mode natural|continuous] [--out PATH]
"""
import argparse
import json
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, "I:/AppHearLive/school_vocab/tools")
import streams as S  # noqa: E402
import dev_span_check as D  # noqa: E402
from apphear_live.engine import SegConfig, Segmenter, judge, view  # noqa: E402

NONE = 236


def resample(frames, interval_fn, pose_every=3, seed=0):
    rng = np.random.default_rng(seed)
    out, last, nxt, held = [], None, 0.0, None
    for f in frames:
        if last is not None and f.t_ms - last < nxt - 1.0:
            continue
        if len(out) % pose_every == 0 or held is None:
            held = (f.body_xy, f.body_vis)
        out.append(replace(f, body_xy=held[0], body_vis=held[1]))
        last, nxt = f.t_ms, interval_fn(rng)
    return out


def run(frames, signs, word, floor=0.30, seg_cfg=None):
    seg = Segmenter(seg_cfg or SegConfig())
    events, lastw, left, nh = [], None, True, None
    for f in frames:
        if f.hand_count == 0:
            nh = f.t_ms if nh is None else nh
            if f.t_ms - nh >= 400:
                left = True
        else:
            nh = None
        s = seg.on_frame(f)
        if s is None:
            continue
        p = word(view(s.frames))
        dec, reason, top = judge(s.frames, p, floor, NONE)
        if dec == "ACCEPT":
            if top[0][0] == lastw and not left:
                dec, reason = "REJECT", "REPEAT"
            else:
                lastw, left = top[0][0], False
        events.append(dict(s=s, dec=dec, reason=reason, top=top[0][0], pnone=float(p[NONE]), n=len(s.frames),
                           dur=s.end_ms - s.start_ms, end=s.reason))
    tot = Counter(signs=0)
    miss = Counter()
    used = set()
    seg_stats = Counter()
    for e in events:
        seg_stats[e["dec"] + ":" + e["reason"]] += 1
    nframes = []
    for sg in signs:
        tot["signs"] += 1
        ov = [k for k, e in enumerate(events) if e["s"].end_ms >= sg["start"] and e["s"].start_ms <= sg["end"]]
        hits = [k for k in ov if events[k]["dec"] == "ACCEPT" and k not in used]
        if not hits:
            tot["missed"] += 1
            if not ov:
                miss["NO_SEGMENT"] += 1
            else:
                best = max(ov, key=lambda k: min(events[k]["s"].end_ms, sg["end"]) - max(events[k]["s"].start_ms, sg["start"]))
                miss[events[best]["reason"]] += 1
            continue
        k = next((k for k in hits if events[k]["top"] == sg["label"]), hits[0])
        used.add(k)
        nframes.append(events[k]["n"])
        tot["correct" if events[k]["top"] == sg["label"] else "wrong"] += 1
    tot["false_words"] = sum(1 for k, e in enumerate(events) if e["dec"] == "ACCEPT" and k not in used)
    return tot, miss, seg_stats


CONDITIONS = {
    "30fps_pose1": (lambda r: 1000 / 30, 1),
    "15fps_pose1": (lambda r: 1000 / 15, 1),
    "15fps": (lambda r: 1000 / 15, 3),
    "12fps": (lambda r: 1000 / 12, 3),
    "10fps": (lambda r: 1000 / 10, 3),
    "8fps": (lambda r: 1000 / 8, 3),
    "6fps": (lambda r: 1000 / 6, 3),
    "4fps": (lambda r: 1000 / 4, 3),
    "3fps": (lambda r: 1000 / 3, 3),
    "jitter_4to14": (lambda r: 1000 / r.uniform(4, 14), 3),
    "jitter_8to14": (lambda r: 1000 / r.uniform(8, 14), 3),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="natural")
    ap.add_argument("--only", default="")
    ap.add_argument("--stop-hold", type=int, default=130)
    ap.add_argument("--out", default="I:/AppHear-RecognitionReview/eval/fps_sweep_natural.json")
    a = ap.parse_args()
    orig = S.frames_from_mediapipe
    S.frames_from_mediapipe = lambda d, w, h, **kw: orig(d, w, h, fps=30.0, t0=kw.get("t0", 0), pose_every=1)
    word = S.load_word()
    base = [(sig, *S.build(units, a.mode)) for sig, units in D.dev_units(True)]
    print("signers", len(base), "signs", sum(len(s) for _, _, s in base), flush=True)
    names = [n for n in CONDITIONS if not a.only or n in a.only.split(",")]
    out = {}
    for name in names:
        fn, pe = CONDITIONS[name]
        tot, miss, segs = Counter(), Counter(), Counter()
        for i, (sig, frames, signs) in enumerate(base):
            fr = resample(frames, fn, pe, seed=i)
            t, m, sg = run(fr, signs, word, seg_cfg=SegConfig(stop_hold_ms=a.stop_hold))
            tot.update(t); miss.update(m); segs.update(sg)
        n = tot["signs"]
        out[name] = dict(signs=n, correct=round(tot["correct"] / n, 4), wrong=round(tot["wrong"] / n, 4),
                         missed=round(tot["missed"] / n, 4), false_words=tot["false_words"],
                         missed_by=dict(miss.most_common()), segments=dict(segs.most_common()))
        print(name, json.dumps(out[name]), flush=True)
        Path(a.out).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

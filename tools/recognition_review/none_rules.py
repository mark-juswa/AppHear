"""How eager is _none? Cache segments + model outputs per frame-rate condition (DEV natural + back-to-back),
then score alternative NOT_A_SIGN rules with the same app decision logic (CommitGate order, floor, repeat block).
  python -I eval/none_rules.py
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, "I:/AppHear-RecognitionReview/eval")
sys.path.insert(0, "I:/AppHearLive/school_vocab/tools")
import fps_sweep as F  # noqa: E402
import streams as S  # noqa: E402
import dev_span_check as D  # noqa: E402
from apphear_live.engine import SegConfig, Segmenter, judge, view  # noqa: E402

NONE = F.NONE


def cache(frames, word):
    seg = Segmenter(SegConfig())
    out, nh, reset = [], None, True
    for f in frames:
        if f.hand_count == 0:
            nh = f.t_ms if nh is None else nh
            if f.t_ms - nh >= 400:
                reset = True
        else:
            nh = None
        s = seg.on_frame(f)
        if s is None:
            continue
        out.append((s, word(view(s.frames)).astype(np.float64), reset))
        reset = False
    return out


def rule_probs(p, rule):
    """Returns probabilities the gate sees. none_t: _none wins only if p_none >= t (else it is zeroed)."""
    if rule == "base":
        return p
    t = float(rule.split("_")[1])
    if p[NONE] >= t:
        return p
    q = p.copy()
    q[NONE] = 0.0
    return q  # not renormalised: the floor still applies to the word's own probability


def score(segs, signs, rule):
    events, last, left = [], None, True
    for s, p, reset in segs:
        if reset:
            left = True
        dec, reason, top = judge(s.frames, rule_probs(p, rule).astype(np.float32), 0.30, NONE)
        if dec == "ACCEPT":
            if top[0][0] == last and not left:
                dec = "REJECT"
            else:
                last, left = top[0][0], False
        events.append((s, dec, top[0][0]))
    t = Counter(signs=0)
    used = set()
    for sg in signs:
        t["signs"] += 1
        hits = [k for k, (s, dec, _) in enumerate(events)
                if dec == "ACCEPT" and s.end_ms >= sg["start"] and s.start_ms <= sg["end"] and k not in used]
        if not hits:
            t["missed"] += 1
            continue
        k = next((k for k in hits if events[k][2] == sg["label"]), hits[0])
        used.add(k)
        t["correct" if events[k][2] == sg["label"] else "wrong"] += 1
    t["false_words"] = sum(1 for k, (s, dec, _) in enumerate(events) if dec == "ACCEPT" and k not in used)
    return t


RULES = ["base", "none_0.5", "none_0.6", "none_0.7", "none_0.8"]
CONDS = ["15fps", "10fps", "6fps", "jitter_4to14"]


def main():
    orig = S.frames_from_mediapipe
    S.frames_from_mediapipe = lambda d, w, h, **kw: orig(d, w, h, fps=30.0, t0=kw.get("t0", 0), pose_every=1)
    word = S.load_word()
    out = {}
    for mode in ("natural", "continuous"):
        base = [(sig, *S.build(units, mode)) for sig, units in D.dev_units(True)]
        minutes = sum((fr[-1].t_ms - fr[0].t_ms) / 60000 for _, fr, _ in base)
        for cond in CONDS:
            fn, pe = F.CONDITIONS[cond]
            cached = [(cache(F.resample(fr, fn, pe, seed=i), word), sg) for i, (_, fr, sg) in enumerate(base)]
            for rule in RULES:
                t = Counter()
                for segs, sg in cached:
                    t.update(score(segs, sg, rule))
                n = t["signs"]
                key = f"{mode}/{cond}/{rule}"
                out[key] = dict(correct=round(t["correct"] / n, 4), wrong=round(t["wrong"] / n, 4),
                                missed=round(t["missed"] / n, 4), false_per_min=round(t["false_words"] / minutes, 2))
                print(key, json.dumps(out[key]), flush=True)
                Path("I:/AppHear-RecognitionReview/eval/none_rules.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

"""Segmenter fixes for low fps, scored like fps_sweep (DEV, app rules otherwise unchanged).
pad: the lead pad also includes the last `pad_frames` frames before start - 150 ms (now: none at <= 6.7 fps).
smooth: start speed = mean of the frame-pair speeds of the last 200 ms (now: last 3 pairs = 500 ms at 6 fps).
tail: also include `tail_frames` frames after the end point (STILL / MAX_LENGTH ends only; NO_HAND has none).
  python -I eval/seg_variants2.py [--modes natural,continuous]
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "I:/AppHear-RecognitionReview/eval")
sys.path.insert(0, "I:/AppHearLive/school_vocab/tools")
import fps_sweep as F  # noqa: E402
import streams as S  # noqa: E402
import dev_span_check as D  # noqa: E402
import apphear_live.engine as E  # noqa: E402


class SegX(E.Segmenter):
    pad_frames = 0
    smooth_ms = 0

    def _speed(self, f):
        if not self.smooth_ms:
            return super()._speed(f)
        n_before = len(self.speeds)
        s = super()._speed(f)
        if s is None:
            self.stamps = []
            return None
        self.stamps = (getattr(self, "stamps", []) + [f.t_ms])[-len(self.speeds):]
        if len(self.stamps) < len(self.speeds):
            self.stamps = [f.t_ms] * (len(self.speeds) - len(self.stamps)) + self.stamps
        keep = [v for v, t in zip(self.speeds, self.stamps) if f.t_ms - t <= self.smooth_ms]
        return sum(keep) / len(keep) if keep else self.speeds[-1]

    def on_frame(self, f):
        seg = super().on_frame(f)
        if seg is None or not self.pad_frames:
            return seg
        lo = seg.start_ms
        if self.pad_frames < 0 and any(h.t_ms < lo + self.cfg.pad_ms for h in seg.frames):
            return seg  # adaptive: the 150 ms pad already holds a frame before the start point
        before = [h for h in self.history if h.t_ms < lo][-abs(self.pad_frames):]
        if not before:
            return seg
        return E.Segment(before[0].t_ms, seg.end_ms, before + seg.frames, seg.reason)


def make(pad, smooth):
    return type("SegV", (SegX,), dict(pad_frames=pad, smooth_ms=smooth))


VARIANTS = {"app": (0, 0), "pad1": (1, 0), "pad1_adaptive": (-1, 0)}
CONDS = ["15fps", "10fps", "8fps", "6fps", "jitter_4to14"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modes", default="natural,continuous")
    a = ap.parse_args()
    orig = S.frames_from_mediapipe
    S.frames_from_mediapipe = lambda d, w, h, **kw: orig(d, w, h, fps=30.0, t0=kw.get("t0", 0), pose_every=1)
    word = S.load_word()
    out = {}
    for mode in a.modes.split(","):
        base = [(sig, *S.build(units, mode)) for sig, units in D.dev_units(True)]
        for cond in CONDS:
            fn, pe = F.CONDITIONS[cond]
            frs = [F.resample(fr, fn, pe, seed=i) for i, (_, fr, _) in enumerate(base)]
            for name, (pad, sm) in VARIANTS.items():
                F.Segmenter = make(pad, sm)
                tot, miss = Counter(), Counter()
                for fr, (_, _, signs) in zip(frs, base):
                    t, m, _ = F.run(fr, signs, word)
                    tot.update(t); miss.update(m)
                n = tot["signs"]
                key = f"{mode}/{cond}/{name}"
                out[key] = dict(correct=round(tot["correct"] / n, 4), wrong=round(tot["wrong"] / n, 4),
                                missed=round(tot["missed"] / n, 4), false_words=tot["false_words"], missed_by=dict(miss))
                print(key, json.dumps(out[key]), flush=True)
                Path("I:/AppHear-RecognitionReview/eval/seg_variants3.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

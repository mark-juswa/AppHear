"""Segmenter variants for low frame rates, scored like fps_sweep (DEV natural + continuous, app rules).
V1 stop_frames=N: a STILL end also needs N consecutive slow frames (now: 1 frame pair >= 130 ms apart,
so at 6 fps one slow pair cuts a sign mid-hold). V2 no_hand_frames=N: a NO_HAND end also needs N missing frames.
  python -I eval/seg_variants.py
"""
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


class Seg2(E.Segmenter):
    stop_frames = 1
    no_hand_frames = 1

    def on_frame(self, f):
        c = self.cfg
        self.history.append(f)
        while f.t_ms - self.history[0].t_ms > c.max_ms + c.pad_ms + c.stop_hold_ms + 500:
            self.history.pop(0)
        smoothed = self._speed(f)
        raw = self.speeds[-1] if smoothed is not None and self.speeds else None
        for side in (0, 1):
            if f.hands[side] is not None:
                self.last_seen[side], self.last_seen_ms[side] = f.hands[side], f.t_ms
        self.prev = f
        if f.hand_count > 0:
            self.last_hand_ms = f.t_ms
            self.missing = 0
        else:
            self.missing = getattr(self, "missing", 0) + 1
        if not self.active:
            if smoothed is not None and smoothed > c.start_speed and f.hand_count > 0:
                self.active, self.start_ms, self.below_since, self.below_n = True, f.t_ms, None, 0
            return None
        end = None
        if f.t_ms - self.start_ms >= c.max_ms:
            end = (f.t_ms, "MAX_LENGTH")
        elif f.hand_count == 0:
            if self.last_hand_ms is not None and f.t_ms - self.last_hand_ms >= c.no_hand_ms and self.missing >= self.no_hand_frames:
                end = (self.last_hand_ms, "NO_HAND")
        elif raw is not None and raw < c.stop_speed:
            if self.below_since is None:
                self.below_since, self.below_n = f.t_ms, 0
            self.below_n += 1
            if f.t_ms - self.below_since >= c.stop_hold_ms and self.below_n > self.stop_frames:
                end = (f.t_ms, "STILL")
        else:
            self.below_since, self.below_n = None, 0
        if end is None:
            return None
        end_ms, reason = end
        lo = self.start_ms - c.pad_ms
        frames = [h for h in self.history if lo <= h.t_ms <= end_ms]
        seg = E.Segment(lo, end_ms, frames, reason) if end_ms - self.start_ms >= c.min_ms else None
        if reason == "MAX_LENGTH":
            self.start_ms, self.below_since, self.below_n = f.t_ms, None, 0
        else:
            self.active, self.below_since, self.below_n = False, None, 0
        return seg


def make(stop_frames, no_hand_frames):
    return type("SegV", (Seg2,), dict(stop_frames=stop_frames, no_hand_frames=no_hand_frames))


VARIANTS = {"app": (1, 1), "stop2": (2, 1), "stop3": (3, 1), "stop2_nohand2": (2, 2)}
CONDS = ["15fps", "8fps", "6fps", "jitter_4to14"]


def main():
    orig = S.frames_from_mediapipe
    S.frames_from_mediapipe = lambda d, w, h, **kw: orig(d, w, h, fps=30.0, t0=kw.get("t0", 0), pose_every=1)
    word = S.load_word()
    out = {}
    for mode in ("natural", "continuous"):
        base = [(sig, *S.build(units, mode)) for sig, units in D.dev_units(True)]
        for cond in CONDS:
            fn, pe = F.CONDITIONS[cond]
            frs = [F.resample(fr, fn, pe, seed=i) for i, (_, fr, _) in enumerate(base)]
            for name, (sf, nf) in VARIANTS.items():
                F.Segmenter = make(sf, nf)  # fps_sweep.run builds its segmenter from this name
                tot, miss = Counter(), Counter()
                for fr, (_, _, signs) in zip(frs, base):
                    t, m, _ = F.run(fr, signs, word)
                    tot.update(t); miss.update(m)
                n = tot["signs"]
                key = f"{mode}/{cond}/{name}"
                out[key] = dict(correct=round(tot["correct"] / n, 4), wrong=round(tot["wrong"] / n, 4),
                                missed=round(tot["missed"] / n, 4), false_words=tot["false_words"], missed_by=dict(miss))
                print(key, json.dumps(out[key]), flush=True)
                Path("I:/AppHear-RecognitionReview/eval/seg_variants.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

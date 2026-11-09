"""Guided demo stroke detector: Python reference, fit and evaluation.

The detector is the same arithmetic as android/.../demo/StrokeDetector.kt (parity fixture:
android/app/src/test/resources/guided_demo/stroke_parity.json, written by `parity`). It counts sign
movements from the body pose only (shoulders, elbows, wrists), which the phone computes every frame. It
works on positions, not speeds, so the count does not depend on how many frames see a movement (frame
rate, signing pace):

- each wrist's position relative to the shoulder midpoint, in shoulder widths (width smoothed), lightly
  smoothed (time constant `smooth_ms`);
- per wrist, the anchor (where the last stroke ended) and the extreme (the farthest point from the anchor
  since then);
- a stroke ends when, while a forearm is raised, a wrist's extreme is at least `distance` from its anchor
  and the wrist has either come back from the extreme by `back` x `distance` (a turn) or stayed within
  `hold_radius` for `hold_ms` (a hold); at least `refractory_ms` between strokes. Both anchors then move to
  the current positions. With the forearms down, anchors follow the wrists (nothing counts).

Fit data: ASLLRP continuous-signing sentences (asllrp_extract.py output; never in this repo), subsampled
to the phone's frame rate at several phases, at the native pace and slowed down (classmates sign more
slowly than the corpus' native signers). Count error = strokes - signs in the sentence.

Usage:
  python -I tools/guided_demo/strokes.py fit  <landmarks dir> [--out policy.json]
  python -I tools/guided_demo/strokes.py eval <landmarks dir> --policy <json>
  python -I tools/guided_demo/strokes.py parity <out json>
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

SHOULDERS = (0, 1)
ELBOWS = (2, 3)
WRISTS = (4, 5)
RAISED_MARGIN = 0.04  # of the image height, as RecognitionActivity.forearmRaised
WIDTH_SMOOTH_MS = 500.0


@dataclass(frozen=True)
class Policy:
    # Defaults = assets/guided_demo/stroke_policy_v1.json (fitted 2026-11-09, see that file).
    distance: float = 0.13
    back: float = 0.65
    hold_ms: float = 150.0
    hold_radius: float = 0.08
    refractory_ms: float = 200.0
    smooth_ms: float = 40.0


class Detector:
    """One instance per camera stream; frame() returns True when a stroke ends at this frame."""

    def __init__(self, policy: Policy):
        self.p = policy
        self.reset()

    def reset(self) -> None:
        self.t = math.nan
        self.width = math.nan
        self.pos = [None, None]     # smoothed wrist positions (shoulder widths)
        self.anchor = [None, None]  # where the last stroke ended
        self.extreme = [None, None] # farthest point from the anchor since
        self.ref = [None, None]     # hold reference point
        self.still = [0.0, 0.0]     # time the wrist came within hold_radius of ref
        self.last = -math.inf
        self.prev_up = False

    def frame(self, t: float, body_xy: list[float], body_valid: list[bool], height: int) -> bool:
        if not (body_valid[0] and body_valid[1]):
            self.reset()
            return False
        width = math.hypot(body_xy[0] - body_xy[2], body_xy[1] - body_xy[3])
        if width <= 1e-3:
            self.reset()
            return False
        midx, midy = (body_xy[0] + body_xy[2]) * 0.5, (body_xy[1] + body_xy[3]) * 0.5
        first = math.isnan(self.t)
        dt = 0.0 if first else t - self.t
        if first:
            self.width = width
        elif dt > 0:
            self.width += (1.0 - math.exp(-dt / WIDTH_SMOOTH_MS)) * (width - self.width)
        a = 1.0 if (first or dt <= 0 or self.p.smooth_ms <= 0) else 1.0 - math.exp(-dt / self.p.smooth_ms)
        up = False
        for side in (0, 1):
            w, e = WRISTS[side], ELBOWS[side]
            if body_valid[e] and body_valid[w] and body_xy[w * 2 + 1] < body_xy[e * 2 + 1] - RAISED_MARGIN * height:
                up = True
        active = up or self.prev_up
        fire = False
        for side in (0, 1):
            w = WRISTS[side]
            if not body_valid[w]:
                continue
            px = (body_xy[w * 2] - midx) / self.width
            py = (body_xy[w * 2 + 1] - midy) / self.width
            old = self.pos[side]
            if old is None:
                point = (px, py)
            else:
                point = (old[0] + a * (px - old[0]), old[1] + a * (py - old[1]))
            self.pos[side] = point
            if old is None or not active:
                self.anchor[side] = self.extreme[side] = self.ref[side] = point
                self.still[side] = t
                continue
            anchor = self.anchor[side]
            if math.dist(point, anchor) > math.dist(self.extreme[side], anchor):
                self.extreme[side] = point
            if math.dist(point, self.ref[side]) > self.p.hold_radius:
                self.ref[side] = point
                self.still[side] = t
            far = math.dist(self.extreme[side], anchor) >= self.p.distance
            turned = math.dist(point, self.extreme[side]) >= self.p.back * self.p.distance
            held = t - self.still[side] >= self.p.hold_ms
            if far and (turned or held) and t - self.last >= self.p.refractory_ms:
                fire = True
        if fire:
            self.last = t
            for side in (0, 1):
                if self.pos[side] is not None:
                    self.anchor[side] = self.extreme[side] = self.pos[side]
        self.t = t
        self.prev_up = up
        return fire


# ---- data ----

def load(directory: Path) -> list[tuple[dict, dict]]:
    found = []
    for meta_path in sorted(directory.glob("*.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        data = dict(np.load(meta_path.with_suffix(".npz")))
        found.append((meta, data))
    if not found:
        raise SystemExit(f"no landmarks in {directory}")
    return found


def subsample(t: np.ndarray, fps: float, phase: float) -> np.ndarray:
    step, keep, nxt = 1000.0 / fps, [], t[0] + phase * 1000.0 / fps
    for i, x in enumerate(t):
        if x >= nxt - 1e-6:
            keep.append(i)
            nxt += step
    return np.asarray(keep, int)


def strokes(policy: Policy, meta: dict, data: dict, fps: float, phase: float, slow: float) -> list[float]:
    """Stroke times (ms, at the original pace) inside the utterance, signing played `slow` times slower."""
    t = data["t_ms"] * slow
    idx = subsample(t, fps, phase)
    body, valid, height = data["body_xy"], data["body_valid"], int(data["size"][1])
    detector = Detector(policy)
    start, end = meta["utterance"]
    found = []
    for i in idx:
        if detector.frame(float(t[i]), body[i].reshape(-1).tolist(), valid[i].tolist(), height):
            original = t[i] / slow
            if start - 200 <= original <= end + 300:
                found.append(original)
    return found


PHASES = (0.0, 0.33, 0.66)
# Classmates sign about 1.5-2x slower than the corpus' native signers; the phone's frame rate with the word
# model paused is not measured yet, so the fit covers a range. Native pace is reported, not fitted.
FIT_PACES = (1.5, 2.0)
FIT_FPS = (6.0, 8.0, 12.0)
REPORT_PACES = (1.0, 1.5, 2.0)


def errors(policy: Policy, sentences, fps_set=FIT_FPS, paces=FIT_PACES) -> np.ndarray:
    out = []
    for meta, data in sentences:
        for fps in fps_set:
            for slow in paces:
                for phase in PHASES:
                    out.append(len(strokes(policy, meta, data, fps, phase, slow)) - len(meta["signs"]))
    return np.asarray(out)


def report(e: np.ndarray) -> dict:
    return {"within_1": round(float(np.mean(np.abs(e) <= 1)), 3), "mean_error": round(float(np.mean(e)), 3),
            "mean_abs_error": round(float(np.mean(np.abs(e))), 3), "over_by_2plus": round(float(np.mean(e >= 2)), 3),
            "n": int(len(e))}


GRID = {
    "distance": [0.09, 0.11, 0.13],
    "back": [0.35, 0.5, 0.65],
    "hold_ms": [150.0, 250.0, 400.0],
    "hold_radius": [0.04, 0.06, 0.08],
    "refractory_ms": [200.0, 250.0, 300.0],
    "smooth_ms": [25.0, 40.0, 60.0],
}


def fit(sentences) -> tuple[Policy, dict]:
    """Most sentences within +-1 sign, minus those over-counted by 2+ (words racing ahead of the signer is
    worse than words catching up at the end); ties: mean |error|."""
    best = None
    for values in itertools.product(*GRID.values()):
        policy = Policy(**dict(zip(GRID.keys(), values)))
        r = report(errors(policy, sentences))
        key = (-(r["within_1"] - r["over_by_2plus"]), r["mean_abs_error"])
        if best is None or key < best[0]:
            best = (key, policy, r)
    return best[1], best[2]


def breakdown(policy: Policy, sentences) -> dict:
    return {f"{fps:g}fps_pace_x{slow:g}": report(errors(policy, sentences, (fps,), (slow,)))
            for fps in FIT_FPS for slow in REPORT_PACES}


# ---- parity fixture (synthetic motion; no corpus data in the repo) ----

def parity(out: Path) -> None:
    rng = np.random.default_rng(7)
    cases = []
    for case, (fps, policy) in enumerate([(8.0, Policy()), (15.0, Policy(0.15, 0.35, 200.0, 0.04, 300.0, 0.0)),
                                          (10.0, Policy(0.09, 0.65, 100.0, 0.08, 200.0, 60.0))]):
        frames, detector, fired = [], Detector(policy), []
        t = 0.0
        for i in range(int(fps * 6)):
            t += 1000.0 / fps * (1.0 + 0.1 * rng.uniform(-1, 1))
            phase = t / 1000.0
            body = np.array([200, 300, 120, 300, 215, 380, 105, 380, 0, 0, 0, 0, 190, 520, 130, 520], float)
            raised = 1.0 < phase < 5.0
            for side, sign in ((0, 1), (1, -1)):
                x = (180 if side == 0 else 140) + 40 * math.sin(phase * (3 + side)) * sign
                y = (330 if raised else 450) + 30 * math.cos(phase * 5.0 + side)
                body[8 + side * 2], body[9 + side * 2] = x + rng.normal(0, 1.5), y + rng.normal(0, 1.5)
            valid = [True] * 8
            if i % 17 == 5:
                valid[5] = False
            if i == int(fps * 3):
                valid[0] = False  # shoulder lost: reset
            body = [float(np.float32(round(float(v), 3))) for v in body]  # the phone's points are float32
            hit = detector.frame(t, body, valid, 640)
            frames.append({"t": round(t, 3), "body": body, "valid": valid})
            fired.append(hit)
        cases.append({"policy": asdict(policy), "height": 640, "frames": frames, "fired": fired})
    out.write_text(json.dumps({"cases": cases}), encoding="utf-8")
    print(f"wrote {out}: {sum(sum(c['fired']) for c in cases)} strokes in {len(cases)} cases")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["fit", "eval", "parity"])
    parser.add_argument("path", type=Path)
    parser.add_argument("--policy", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    if args.command == "parity":
        parity(args.path)
        return 0
    sentences = load(args.path)
    signers = sorted({m["signer"] for m, _ in sentences})
    if args.command == "fit":
        policy, r = fit(sentences)
        result = {"policy": asdict(policy), "fit": r, "breakdown": breakdown(policy, sentences),
                  "signers": signers, "sentences": len(sentences)}
        print(json.dumps(result, indent=1))
        if args.out:
            args.out.write_text(json.dumps(asdict(policy), indent=1) + "\n", encoding="utf-8")
    else:
        policy = Policy(**json.loads(args.policy.read_text(encoding="utf-8")))
        result = {"policy": asdict(policy), "learner_pace": report(errors(policy, sentences)),
                  "breakdown": breakdown(policy, sentences), "signers": signers, "sentences": len(sentences)}
        print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

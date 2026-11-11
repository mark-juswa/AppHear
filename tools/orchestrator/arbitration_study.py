"""Recognition orchestrator step 2a (offline): can the phone tell fingerspelling from word signing by itself?

Held-out data only (DEV signers):
  spelling  FSboard DEV phrases (AppHear Live fingerspelling landmarks), as signed (natural speed, 12 fps)
            and re-timed with held letters (AppHear Live's `held_stream` simulation, 12 fps);
  words     the 236-word DEV clips (MediaPipe VIDEO landmarks) joined into per-signer streams, natural
            (hands down between signs) and continuous (back to back), via AppHear Live's gate code.

Detectors, evaluated on every analysed frame:
  letters   the Live letter engine (static + J/Z models, app stabilizer) commits 2+ letters within 3 s
  still     over the last 1.0 s: one hand in view on >= 80 % of frames, its wrist moved at most
            TRAVEL hand sizes, while the hand shape changed (mean joint move relative to the wrist
            >= SHAPE hand sizes); thresholds fitted on half the signers, reported on the other half
  both      letters AND still

Reported: share of spelling phrases detected (and how fast), false detections during word signs
(per sign and per minute), and letters the engine commits during word streams.

  python -I tools/orchestrator/arbitration_study.py --out I:/AppHear-Orchestrator/evidence/arbitration_study.json

FSboard landmarks have no body pose, so the word model itself cannot be run on spelling here.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

LIVE_ML = Path("I:/AppHearLive/repo/ml")
sys.path.insert(0, str(Path("I:/AppHearDev/worktrees/apphear-v4")))
sys.path.insert(0, str(LIVE_ML))

from fingerspell import data  # noqa: E402
from fingerspell.core import Engine, hand_size  # noqa: E402
from fingerspell.evaluate import subsample  # noqa: E402
from fingerspell.export import Lite  # noqa: E402
from fingerspell.simulate import Cached, held_stream  # noqa: E402

WINDOW_MS = 1000
LETTER_WINDOW_MS = 3000


def half(signer: str) -> str:
    return "fit" if int(hashlib.sha256(signer.encode()).hexdigest(), 16) % 2 == 0 else "report"


def frame_features(t: np.ndarray, hands: list[list]) -> dict:
    """Per frame: one hand present, its wrist, and its shape relative to the wrist (in hand sizes)."""
    n = len(t)
    count = np.array([sum(h is not None for h in hs) for hs in hands])
    wrist = np.full((n, 2), np.nan)
    shape = np.full((n, 21, 2), np.nan)
    size = np.full(n, np.nan)
    for i, hs in enumerate(hands):
        present = [np.asarray(h, np.float32).reshape(21, 2) for h in hs if h is not None]
        if not present:
            continue
        p = max(present, key=lambda q: hand_size(q.reshape(42)))  # the larger (nearer) hand signs
        s = hand_size(p.reshape(42))
        if not np.isfinite(s) or s <= 0:
            continue
        wrist[i], size[i], shape[i] = p[0], s, (p - p[0]) / s
    return {"t": t, "count": count, "wrist": wrist, "shape": shape, "size": size}


def still_flags(f: dict, travel: float, shape_min: float) -> np.ndarray:
    t, out = f["t"], np.zeros(len(f["t"]), bool)
    j = 0
    for i in range(len(t)):
        while t[i] - t[j] > WINDOW_MS:
            j += 1
        idx = np.arange(j, i + 1)
        if len(idx) < 4 or t[i] - t[j] < WINDOW_MS * 0.6:
            continue
        one = np.mean(f["count"][idx] == 1)
        ok = idx[np.isfinite(f["size"][idx])]
        if one < 0.8 or len(ok) < 4:
            continue
        s = np.nanmedian(f["size"][ok])
        w = f["wrist"][ok]
        move = np.max(np.linalg.norm(w - np.median(w, axis=0), axis=1)) / s
        sh = f["shape"][ok]
        change = np.mean(np.linalg.norm(np.diff(sh, axis=0), axis=2))
        out[i] = move <= travel and change * (len(ok) - 1) >= shape_min
    return out


def letter_flags(t: np.ndarray, hands: list[list], st, mo) -> tuple[np.ndarray, int]:
    eng = Engine(st, mo)
    times, flags = [], np.zeros(len(t), bool)
    letters = 0
    for i in range(len(t)):
        ev = eng.on_frame(int(t[i]), hands[i])["events"]
        for kind, _ in ev:
            if kind in ("letter", "replace"):
                times.append(int(t[i]))
                letters += kind == "letter"
        while times and t[i] - times[0] > LETTER_WINDOW_MS:
            times.pop(0)
        flags[i] = len(times) >= 2
    return flags, letters


def spelling_streams(st, mo):
    clips = [c for c in data.cache("h") if c["role"] == "DEV"]
    from fingerspell.train import aligned
    al = aligned()
    for k, c in enumerate(clips):
        raw = np.load(data.WORK / "lm" / f"{c['id']}.npz")
        key, tk = ("h", "t") if "h" in raw.files else ("h30", "t30")
        idx = subsample(raw[tk], 12.0)
        t = raw[tk][idx]
        h = raw[key][idx]
        hands = [[None if not np.isfinite(h[i, s, 0, 0]) else h[i, s].reshape(42) for s in (0, 1)] for i in range(len(t))]
        span = c["ann"]
        yield "natural", c["signer"], t, hands, (span[0], span[1])
        ht, hh = held_stream(c, al.get(c["id"], []), 12.0, np.random.default_rng(100 + k))
        if ht is not None:
            hands = [[None if not np.isfinite(hh[i, s, 0, 0]) else hh[i, s].reshape(42) for s in (0, 1)] for i in range(len(ht))]
            yield "held", c["signer"], ht, hands, (float(ht[0]), float(ht[-1]))


def word_streams():
    from gates.g_stream import build_streams
    for mode in ("natural", "continuous"):
        for signer, frames, signs in build_streams(mode):
            t = np.array([f.t_ms for f in frames], np.int64)
            hands = [[None if f.hands[s] is None else np.asarray(f.hands[s], np.float32).reshape(42) for s in (0, 1)] for f in frames]
            yield mode, signer, t, hands, signs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    st = Cached(Lite(data.WORK / "export/static.tflite"))
    mo = Lite(data.WORK / "export/motion.tflite")
    grid = [(tr, sh) for tr in (0.6, 0.8, 1.0, 1.3) for sh in (0.3, 0.5, 0.8, 1.2)]

    spell = []
    for mode, signer, t, hands, span in spelling_streams(st, mo):
        f = frame_features(t, hands)
        lf, letters = letter_flags(t, hands, st, mo)
        inside = (t >= span[0]) & (t <= span[1] + 300)
        spell.append({"mode": mode, "half": half(signer), "t": t, "inside": inside, "letters": lf, "f": f,
                      "n_letters": letters, "start": span[0]})
    print(f"spelling streams: {len(spell)}", flush=True)

    words = []
    for mode, signer, t, hands, signs in word_streams():
        f = frame_features(t, hands)
        lf, letters = letter_flags(t, hands, st, mo)
        words.append({"mode": mode, "half": half(signer), "t": t, "signs": signs, "letters": lf, "f": f,
                      "n_letters": letters, "minutes": (t[-1] - t[0]) / 60000.0})
    print(f"word streams: {len(words)}", flush=True)

    def evaluate(which: str, travel: float, shape_min: float, part: str) -> dict:
        res = {}
        for mode in ("natural", "held"):
            rows = [s for s in spell if s["mode"] == mode and s["half"] == part]
            hit, delay = 0, []
            for s in rows:
                still = still_flags(s["f"], travel, shape_min) if which != "letters" else None
                flag = s["letters"] if which == "letters" else (still if which == "still" else s["letters"] & still)
                on = np.flatnonzero(flag & s["inside"])
                if len(on):
                    hit += 1
                    delay.append(float(s["t"][on[0]] - s["start"]))
            res[f"spelling_{mode}"] = {"n": len(rows), "detected": hit / max(len(rows), 1),
                                       "median_ms_to_detect": float(np.median(delay)) if delay else None}
        for mode in ("natural", "continuous"):
            rows = [w for w in words if w["mode"] == mode and w["half"] == part]
            signs = fired = 0
            minutes = sum(w["minutes"] for w in rows)
            events = 0
            letters = sum(w["n_letters"] for w in rows)
            for w in rows:
                still = still_flags(w["f"], travel, shape_min) if which != "letters" else None
                flag = w["letters"] if which == "letters" else (still if which == "still" else w["letters"] & still)
                events += int(np.sum(flag[1:] & ~flag[:-1]) + flag[0])
                for sg in w["signs"]:
                    signs += 1
                    inside = (w["t"] >= sg["start"]) & (w["t"] <= sg["end"])
                    fired += bool(np.any(flag & inside))
            res[f"words_{mode}"] = {"signs": signs, "false_per_sign": fired / max(signs, 1),
                                    "false_per_minute": events / max(minutes, 1e-9), "letters_per_minute": letters / max(minutes, 1e-9)}
        return res

    report = {"letters": {p: evaluate("letters", 0, 0, p) for p in ("fit", "report")}}
    # Fit the hand-movement thresholds on the fit half: most held spellings detected with the fewest false word detections.
    best = None
    for tr, sh in grid:
        r = evaluate("still", tr, sh, "fit")
        score = r["spelling_held"]["detected"] - 4 * r["words_continuous"]["false_per_sign"] - 4 * r["words_natural"]["false_per_sign"]
        print(f"fit still travel={tr} shape={sh}: held {r['spelling_held']['detected']:.2f} natural {r['spelling_natural']['detected']:.2f} "
              f"false/sign nat {r['words_natural']['false_per_sign']:.3f} cont {r['words_continuous']['false_per_sign']:.3f}", flush=True)
        if best is None or score > best[0]:
            best = (score, tr, sh)
    _, tr, sh = best
    report["still_thresholds_from_fit_half"] = {"travel_hand_sizes": tr, "shape_change": sh}
    report["still"] = {p: evaluate("still", tr, sh, p) for p in ("fit", "report")}
    report["both"] = {p: evaluate("both", tr, sh, p) for p in ("fit", "report")}
    Path(args.out).write_text(json.dumps(report, indent=1))
    print(json.dumps({k: v.get("report", v) for k, v in report.items()}, indent=1))


if __name__ == "__main__":
    main()

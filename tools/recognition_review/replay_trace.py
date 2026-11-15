"""Replay a phone landmark trace (DemoTraceRecorder JSONL, Live Lab) through the AppHear Live Python twin.
Prints every segment the twin cuts (lead_frame on = the installed build) with decision, top-3 and p(_none),
plus phone-vs-ASL-Citizen input stats (frame interval, hand visibility, hand size / shoulder width, body validity).
  python -I eval/replay_trace.py TRACE.jsonl [--labels HELLO,YES,...]
"""
import argparse
import json
import sys

import numpy as np

sys.path.insert(0, "I:/AppHearLive/worktrees/seg-lead-frame/ml")
sys.path.insert(1, "I:/AppHearDev/worktrees/apphear-v4")
sys.path.insert(1, "I:/AppHearLive/school_vocab/tools")
from apphear_live.engine import Frame, SegConfig, Segmenter, hand_size, judge, view  # noqa: E402
import streams as S  # noqa: E402

VOCAB = json.load(open("I:/AppHearLive/work/banks/mp_train_none.vocab.json"))
NONE = len(VOCAB) - 1


def load(path):
    frames = []
    for line in open(path, encoding="utf-8"):
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue  # last line cut off when the writer was not flushed
        if d.get("type") != "f":
            continue
        w, h = d["w"], d["h"]
        hands, score = [None, None], np.zeros(2, np.float32)
        for s in (0, 1):
            if d["ho"][s]:
                hands[s] = np.asarray([np.nan if v is None else v for v in d["hand"][s]], np.float32).reshape(21, 2)
                score[s] = d["hp"][s] if d["hp"][s] is not None else 0.0
        body = np.asarray([np.nan if v is None else v for v in d["body"]], np.float32).reshape(8, 2)
        vis = np.asarray([0.0 if v is None else v for v in d["bs"]], np.float32)
        frames.append(Frame(int(round(d["t"])), w, h, hands, score, body, vis))
    return frames


def stats(frames, label):
    t = np.asarray([f.t_ms for f in frames])
    with_hand = [f for f in frames if f.hand_count > 0]
    ratio = []
    for f in with_hand:
        if f.body_vis[0] >= 0.3 and f.body_vis[1] >= 0.3:
            sw = float(np.hypot(*(f.body_xy[0] - f.body_xy[1])))
            if sw > 0:
                ratio += [hand_size(x) / sw for x in f.hands if x is not None]
    sw_img = [float(np.hypot(*(f.body_xy[0] - f.body_xy[1]))) / f.width for f in frames if f.body_vis[0] >= .3 and f.body_vis[1] >= .3]
    print(f"[{label}] frames {len(frames)} size {frames[0].width}x{frames[0].height} interval median {np.median(np.diff(t)):.0f} ms "
          f"p90 {np.percentile(np.diff(t), 90):.0f}; frames with hand {len(with_hand) / len(frames):.2f}; "
          f"two hands {np.mean([f.hand_count == 2 for f in with_hand]):.2f}; hand/shoulder {np.median(ratio) if ratio else float('nan'):.2f}; "
          f"shoulder/image width {np.median(sw_img) if sw_img else float('nan'):.2f}; body ok {len(sw_img) / len(frames):.2f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("trace")
    ap.add_argument("--plain", action="store_true", help="lead frame off")
    a = ap.parse_args()
    frames = load(a.trace)
    stats(frames, "phone")
    word = S.load_word()
    seg = Segmenter(SegConfig(lead_frame=not a.plain))
    for f in frames:
        s = seg.on_frame(f)
        if s is None:
            continue
        p = word(view(s.frames))
        dec, reason, top = judge(s.frames, p, 0.30, NONE)
        n = len(s.frames)
        fps = (n - 1) * 1000 / max(s.frames[-1].t_ms - s.frames[0].t_ms, 1)
        print(f"t={(s.start_ms - frames[0].t_ms) / 1000:7.2f}s dur={s.end_ms - s.start_ms:5d} end={s.reason:10s} frames={n:2d} "
              f"fps={fps:4.1f} {dec:9s} {reason:13s} none={p[NONE]:.2f} top=" +
              " ".join(f"{VOCAB[i]}:{v:.2f}" for i, v in top))


if __name__ == "__main__":
    main()

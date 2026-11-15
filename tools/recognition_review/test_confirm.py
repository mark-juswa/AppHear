"""One confirmation run on the 11 ASL Citizen TEST signers (official spans, old 236 words only, app rules):
app segmenter vs the adaptive lead-pad frame chosen on DEV, at 15 fps, 8 fps, 6 fps and phone-like jitter.
  python -I eval/test_confirm.py
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, "I:/AppHear-RecognitionReview/eval")
sys.path.insert(0, "I:/AppHearLive/school_vocab/tools")
import fps_sweep as F  # noqa: E402
import seg_variants3 as V  # noqa: E402
import streams as S  # noqa: E402
from school_eval2 import clips  # noqa: E402

CONDS = ["15fps", "8fps", "6fps", "jitter_4to14"]
VARS = {"app": (0, 0), "pad1_adaptive": (-1, 0)}


def main():
    orig = S.frames_from_mediapipe
    S.frames_from_mediapipe = lambda d, w, h, **kw: orig(d, w, h, fps=30.0, t0=kw.get("t0", 0), pose_every=1)
    word = S.load_word()
    by, _ = clips("test")
    out = {}
    for mode in ("natural", "continuous"):
        base = []
        for signer, cl in sorted(by.items()):
            rng = np.random.default_rng(0)
            order = [cl[i] for i in rng.permutation(len(cl)) if cl[i].label < 236]
            base.append((signer, *S.build([S.Unit(order)], mode)))
        for cond in CONDS:
            fn, pe = F.CONDITIONS[cond]
            frs = [F.resample(fr, fn, pe, seed=i) for i, (_, fr, _) in enumerate(base)]
            for name, (pad, sm) in VARS.items():
                F.Segmenter = V.make(pad, sm)
                tot, miss = Counter(), Counter()
                per = {}
                for fr, (sig, _, signs) in zip(frs, base):
                    t, m, _ = F.run(fr, signs, word)
                    tot.update(t); miss.update(m)
                    per[sig] = (t["correct"], t["signs"])
                n = tot["signs"]
                key = f"{mode}/{cond}/{name}"
                out[key] = dict(signs=n, correct=round(tot["correct"] / n, 4), wrong=round(tot["wrong"] / n, 4),
                                missed=round(tot["missed"] / n, 4), false_words=tot["false_words"], missed_by=dict(miss),
                                per_signer=per)
                print(key, json.dumps({k: v for k, v in out[key].items() if k != "per_signer"}), flush=True)
                Path("I:/AppHear-RecognitionReview/eval/test_confirm.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

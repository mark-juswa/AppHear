"""TEST (11 unseen signers, official spans, 236 words, app rules) through the AppHear Live twin itself:
SegConfig(lead_frame=False/True) at 15 fps, 8 fps, 6 fps and 4-14 fps jitter, natural + back-to-back."""
import sys
sys.path.insert(0, "I:/AppHearLive/worktrees/seg-lead-frame/ml")
import apphear_live.engine as E  # noqa: E402
assert "worktrees" in E.__file__
sys.path.insert(1, "I:/AppHear-RecognitionReview/eval")
sys.path.insert(1, "I:/AppHearLive/school_vocab/tools")
import json  # noqa: E402
from collections import Counter  # noqa: E402
import numpy as np  # noqa: E402
import fps_sweep as F  # noqa: E402
import streams as S  # noqa: E402
from school_eval2 import clips  # noqa: E402

orig = S.frames_from_mediapipe
S.frames_from_mediapipe = lambda d, w, h, **kw: orig(d, w, h, fps=30.0, t0=kw.get("t0", 0), pose_every=1)
word = S.load_word()
by, _ = clips("test")
out = {}
for mode in ("natural", "continuous"):
    base = []
    for signer, cl in sorted(by.items()):
        rng = np.random.default_rng(0)
        base.append((signer, *S.build([S.Unit([cl[i] for i in rng.permutation(len(cl)) if cl[i].label < 236])], mode)))
    for cond in ("15fps", "8fps", "6fps", "jitter_4to14"):
        fn, pe = F.CONDITIONS[cond]
        frs = [F.resample(fr, fn, pe, seed=i) for i, (_, fr, _) in enumerate(base)]
        for lead in (False, True):
            tot = Counter()
            for fr, (_, _, signs) in zip(frs, base):
                t, _, _ = F.run(fr, signs, word, seg_cfg=E.SegConfig(lead_frame=lead))
                tot.update(t)
            key = f"{mode}/{cond}/{'lead' if lead else 'app'}"
            out[key] = {k: round(tot[k] / tot["signs"], 4) for k in ("correct", "wrong", "missed")}
            print(key, json.dumps(out[key]), flush=True)
open("I:/AppHear-RecognitionReview/eval/test_twin.json", "w").write(json.dumps(out, indent=1))

"""Gate for the twin change: the AppHear Live engine twin with SegConfig(lead_frame) must reproduce
seg_variants3 pad1_adaptive on DEV (15 fps, 6 fps, jitter 4-14, natural), and lead_frame=False the app numbers."""
import sys
sys.path.insert(0, "I:/AppHearLive/worktrees/seg-lead-frame/ml")  # twin under test, ahead of repo/ml
import apphear_live.engine as E  # noqa: E402
assert "worktrees" in E.__file__, E.__file__
sys.path.insert(1, "I:/AppHear-RecognitionReview/eval")
sys.path.insert(1, "I:/AppHearLive/school_vocab/tools")
import json  # noqa: E402
from collections import Counter  # noqa: E402
import fps_sweep as F  # noqa: E402
import streams as S  # noqa: E402
import dev_span_check as D  # noqa: E402

orig = S.frames_from_mediapipe
S.frames_from_mediapipe = lambda d, w, h, **kw: orig(d, w, h, fps=30.0, t0=kw.get("t0", 0), pose_every=1)
word = S.load_word()
base = [(sig, *S.build(units, "natural")) for sig, units in D.dev_units(True)]
for cond in ("15fps", "jitter_4to14"):
    fn, _ = F.CONDITIONS[cond]; pe = 5
    frs = [F.resample(fr, fn, pe, seed=i) for i, (_, fr, _) in enumerate(base)]
    for lead in (True,):
        tot = Counter()
        for fr, (_, _, signs) in zip(frs, base):
            t, _, _ = F.run(fr, signs, word, seg_cfg=E.SegConfig(lead_frame=lead))
            tot.update(t)
        print(cond, "pose5", "lead" if lead else "app", json.dumps({k: round(tot[k] / tot["signs"], 4) for k in ("correct", "wrong", "missed")}), flush=True)

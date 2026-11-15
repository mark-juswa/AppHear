import sys
sys.path.insert(0, "I:/AppHear-RecognitionReview/eval")
sys.path.insert(1, "I:/AppHearLive/school_vocab/tools")
import numpy as np  # noqa: E402
import dev_span_check as D  # noqa: E402
from apphear_live.engine import frames_from_mediapipe  # noqa: E402
import replay_trace as R  # noqa: E402
for sig, units in D.dev_units(True):
    fr = []
    for c in units[0].clips[:40]:
        with np.load(c.path) as d:
            d = {k: d[k] for k in d.files}
        fr += [f for f in frames_from_mediapipe(d, c.width, c.height) if c.span[0] <= f.t_ms <= c.span[1]]
    R.stats(fr, sig)

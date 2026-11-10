"""Offline replay of fingerspell commit policies over FSBoard DEV phone-view features.

Read-only on data. Same frozen TFLite model; window slicing reproduces a fresh Adapter.v1
(first-row dt and wrist motion zeroed), exactly what ContinuousFingerspell does per request.
"""
import glob, json, sys, math, itertools
import numpy as np
import tensorflow as tf

FEAT = "F:/ASL DATASET/5. Apphear3/datasets/fingerspelling/foundation_01/features"
MODEL = "I:/AppHear-Conversation-Claude/worktree/packages/fingerspelling_continuous_v2_1_01/android_assets/fingerspelling/geometry_sequence.tflite"
FIRST_ROW_ZERO = [0, 1, 180, 181, 182, 361, 362, 363]
ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

interp = tf.lite.Interpreter(model_path=MODEL, num_threads=4)
ins = interp.get_input_details()
xi = [d["index"] for d in ins if d["shape"][-1] == 405][0]
mi = [d["index"] for d in ins if d["shape"][-1] == 1][0]
oi = interp.get_output_details()[0]["index"]
cache = {}


def logits(feats):
    key = feats.tobytes()
    if key in cache:
        return cache[key]
    n = len(feats)
    interp.resize_tensor_input(xi, [1, n, 405], strict=False)
    interp.resize_tensor_input(mi, [1, n, 1], strict=False)
    interp.allocate_tensors()
    interp.set_tensor(xi, feats[None].astype(np.float32))
    interp.set_tensor(mi, np.ones((1, n, 1), np.float32))
    interp.invoke()
    out = interp.get_tensor(oi)[0].copy()
    cache[key] = out
    return out


def window_feats(f, a, b):
    w = f[a:b].copy()
    w[0, FIRST_ROW_ZERO] = 0.0
    return w


def usable(row):
    for s in range(2):
        start = 2 + s * 181
        e = start + 168
        if row[e + 2] == 1 and any(row[start + j * 8 + 4] == 1 for j in range(21)):
            return True
    return False


def logp(lg):
    x = lg.astype(np.float64).copy()
    x[:, 27] -= 0.5
    x -= x.max(1, keepdims=True)
    x -= np.log(np.exp(x).sum(1, keepdims=True))
    return x


def singleton(lg):
    lp = logp(lg)
    before = np.zeros(27); letter = np.full(27, -np.inf); after = np.full(27, -np.inf); empty = 0.0
    for row in lp:
        empty += row[27]
        nb = before + row[27]
        nl = np.logaddexp(before, letter) + row[:27]
        na = np.logaddexp(letter, after) + row[27]
        before, letter, after = nb, nl, na
    mass = np.logaddexp(letter, after)
    best = int(np.argmax(mass[:26]))
    return ALPHA[best] if mass[best] > max(empty, mass[26]) else ""


def greedy_runs(lg):
    """(label, first_frame, last_frame); label 26 = SPACE."""
    am = logp(lg).argmax(1)
    runs = []; prev = 27
    for i, c in enumerate(am):
        if c != 27 and c != prev:
            runs.append([int(c), i, i])
        elif c != 27 and c == prev:
            runs[-1][2] = i
        prev = c
    return runs


def edit(a, b):
    d = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, cb in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (ca != cb))
    return d[-1]


# ---------------- old policy: HeldLetterPolicy + asset v1 ----------------
def old_policy(f, ts, cfg=dict(window=4000, minspan=1000, minusable=4, interval=500, stable=3, stablespan=1000,
                                rearm_ms=800, rearm_n=3, maxobs=64)):
    obs = []; last_req = -1e18; miss_start = None; miss = 0; rearmed = False
    cand = ""; cstart = 0; ccount = 0; latch = ""; out = []; commits = []
    for i in range(len(ts)):
        t = ts[i]; u = usable(f[i])
        if u:
            miss_start = None; miss = 0; rearmed = False
        else:
            if miss_start is None: miss_start = t
            miss += 1
            if not rearmed and miss >= cfg["rearm_n"] and t - miss_start >= cfg["rearm_ms"]:
                obs = []; latch = ""; cand = ""; ccount = 0; rearmed = True
        if not rearmed: obs.append(i)
        while obs and (t - ts[obs[0]] > cfg["window"] or len(obs) > cfg["maxobs"]): obs.pop(0)
        if miss > 0 or len(obs) < cfg["minusable"]: continue
        if t - last_req < cfg["interval"] or t - ts[obs[0]] < cfg["minspan"] or sum(usable(f[k]) for k in obs) < cfg["minusable"]:
            continue
        last_req = t
        # obs indices are contiguous by construction
        letter = singleton(logits(window_feats(f, obs[0], obs[-1] + 1)))
        if letter == "" or letter == latch:
            cand = ""; ccount = 0; continue
        if letter != cand: cand = letter; cstart = t; ccount = 1
        else: ccount += 1
        if ccount < cfg["stable"] or t - cstart < cfg["stablespan"]: continue
        out.append(letter); commits.append(t); latch = letter; obs = []; cand = ""; ccount = 0
    return "".join(out), commits


# ---------------- new policy: streaming CTC emission tracking ----------------
def stream_policy(f, ts, window=3000, lag=170, edge=340, merge=340, interval=0, minusable=2, rearm_ms=800, rearm_n=3,
                  maxobs=64, stable=1):
    start = 0  # genuine boundary (session start or rearm)
    miss_start = None; miss = 0; rearmed = False
    committed = []  # [letter, start_ts, end_ts]
    out = []; commit_t = []; last_req = -1e18
    allow_same = False
    last_runs = []
    for i in range(len(ts)):
        t = ts[i]
        if usable(f[i]):
            miss_start = None; miss = 0; rearmed = False
        else:
            if miss_start is None: miss_start = t
            miss += 1
            if not rearmed and miss >= rearm_n and t - miss_start >= rearm_ms:
                start = i + 1; rearmed = True; allow_same = True
                continue
        if rearmed: start = i + 1; continue
        a = start
        while t - ts[a] > window or i + 1 - a > maxobs: a += 1
        trimmed = a > start
        if sum(usable(f[k]) for k in range(a, i + 1)) < minusable: continue
        if t - last_req < interval: continue
        last_req = t
        runs = greedy_runs(logits(window_feats(f, a, i + 1)))
        cur = [(ALPHA[l] if l < 26 else ' ', ts[a + s0]) for l, s0, s1 in runs]
        prev_runs, last_runs = last_runs, cur
        prev_same_present = False
        for lab, s0, s1 in runs:
            if lab == 26: continue
            letter = ALPHA[lab]; st = ts[a + s0]; en = ts[a + s1]
            if trimmed and st < ts[a] + edge: continue
            if committed:
                L, cs, ce = committed[-1]
                if st <= cs:
                    if letter == L and abs(st - cs) <= merge: prev_same_present = True
                    continue
                if letter == L and st <= ce + merge:
                    committed[-1][2] = max(ce, en); prev_same_present = True; continue
                if letter == L and not prev_same_present and not allow_same:
                    continue  # held letter re-emitted after its onset left the window
            if st > t - lag: break
            if stable > 1 and not any(pl == letter and abs(pt - st) <= merge for pl, pt in prev_runs): break
            committed.append([letter, st, en]); out.append(letter); commit_t.append(t)
            prev_same_present = True; allow_same = False
    return "".join(out), commit_t


def main():
    files = sorted(glob.glob(FEAT + "/fsboard-v13-validation-*.npz"))
    data = []
    for fp in files:
        d = np.load(fp)
        tgt = "".join(ALPHA[c] for c in d["targets"] if c < 26)
        data.append((fp, d["phone_features"].astype(np.float32), d["phone_timestamps_ms"].astype(np.float64), tgt))
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    slow = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    if slow > 1:
        out = []
        for fp, f, ts, tgt in data:
            rows = []; tt = []
            for i in range(len(ts)):
                for r in range(slow):
                    row = f[i].copy()
                    if r > 0:
                        row[0] = 1000.0 / 6.0 / 1000.0; row[180] = row[181] = 0.0; row[361] = row[362] = 0.0
                    elif i > 0:
                        row[0] = 1000.0 / 6.0 / 1000.0
                    rows.append(row); tt.append((len(tt)) * 1000.0 / 6.0)
            out.append((fp, np.array(rows, np.float32), np.array(tt), tgt))
        data = out
    sel = {"tune": data[0::2], "report": data[1::2], "all": data}[which]
    configs = json.loads(sys.argv[2]) if len(sys.argv) > 2 else None

    def score(fn):
        e = n = 0; lat = []; nouts = 0
        for fp, f, ts, tgt in sel:
            hyp, ct = fn(f, ts)
            e += edit(hyp, tgt); n += len(tgt); nouts += len(hyp)
        return e / n, nouts / max(1, n)

    def full_greedy(f, ts):
        return "".join(ALPHA[l] for l, _, _ in greedy_runs(logits(window_feats(f, 0, len(ts)))) if l < 26), []

    res = {"n": len(sel), "full_sequence_greedy_cer": score(full_greedy), "old_held_letter_cer": score(old_policy)}
    grid = configs or [dict()]
    for c in grid:
        kind = c.pop("kind", "stream")
        fn = {"stream": stream_policy, "revise": globals()["revise_policy"], "segment": globals()["segment_policy"]}[kind]
        res[kind + " " + json.dumps(c)] = score(lambda f, ts: fn(f, ts, **c))
    for k, v in res.items():
        print(k, v if isinstance(v, int) else ("CER=%.4f outlen/ref=%.3f" % v))




def revise_policy(f, ts, window=4000, freeze=1500, edge=340, merge=340, minusable=2, maxobs=64, return_trace=False):
    """Committed (frozen) prefix + revisable tail from the latest whole-window greedy decode."""
    committed = []  # [letter, st, en]
    tail = []; first_seen = {}; lat = []
    for i in range(len(ts)):
        t = ts[i]
        a = 0
        while t - ts[a] > window or i + 1 - a > maxobs: a += 1
        trimmed = a > 0
        if sum(usable(f[k]) for k in range(a, i + 1)) < minusable: continue
        runs = greedy_runs(logits(window_feats(f, a, i + 1)))
        tail = []; prev_same = False
        for lab, s0, s1 in runs:
            if lab == 26: continue
            letter = ALPHA[lab]; st = ts[a + s0]; en = ts[a + s1]
            if trimmed and st < ts[a] + edge: continue
            if committed:
                L, cs, ce = committed[-1]
                if st <= cs:
                    if letter == L and abs(st - cs) <= merge: prev_same = True
                    continue
                if letter == L and st <= ce + merge:
                    committed[-1][2] = max(ce, en); prev_same = True; continue
                if letter == L and not prev_same and not tail: continue
            if not tail and st <= t - freeze:
                committed.append([letter, st, en]); prev_same = True; continue
            tail.append(letter)
    return "".join(c[0] for c in committed) + "".join(tail), []




def segment_policy(f, ts, freeze=1500, merge=340, edge=340, minusable=2, maxobs=64, interval=0, hold_same=True):
    """Growing window from the last cut; cuts only after frozen letters; frozen prefix + revisable tail."""
    seg = 0; committed = []; cidx = []  # committed [letter, st, en], end frame index
    tail = []; last_req = -1e18
    for i in range(len(ts)):
        t = ts[i]
        if i + 1 - seg > maxobs:
            cut = cidx[-1] + 1 if cidx and cidx[-1] + 1 > seg else seg
            seg = cut if i + 1 - cut <= maxobs else i + 1 - maxobs
        if sum(usable(f[k]) for k in range(seg, i + 1)) < minusable: continue
        if t - last_req < interval and i != len(ts) - 1: continue
        last_req = t
        runs = greedy_runs(logits(window_feats(f, seg, i + 1)))
        tail = []; prev_same = False; pl = None; plast = -1
        for lab, s0, s1 in runs:
            if lab == 26: pl = None; continue
            letter = ALPHA[lab]; st = ts[seg + s0]; en = ts[seg + s1]
            cont = pl == letter and not any(usable(f[seg + k]) for k in range(plast + 1, s0))
            pl = letter; plast = s1
            if cont: continue
            if committed:
                L, cs, ce = committed[-1]
                if st <= cs:
                    if letter == L and abs(st - cs) <= merge: prev_same = True
                    continue
                if letter == L and not prev_same and st <= ce + merge:
                    if not tail:
                        committed[-1][2] = max(ce, en); cidx[-1] = max(cidx[-1], seg + s1)
                    prev_same = True; continue
                if hold_same and letter == L and not prev_same and not tail and st < ts[seg] + edge: continue
            if not tail and st <= t - freeze:
                committed.append([letter, st, en]); cidx.append(seg + s1); prev_same = True; continue
            tail.append(letter)
    return "".join(c[0] for c in committed) + "".join(tail), []


if __name__ == "__main__":
    main()

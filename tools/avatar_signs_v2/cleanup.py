"""Cleans the captured word clips of the resident avatar (shared fix for the audit findings of 2026-11-27).

Root causes found in the source clips (30 fps per-frame captures retargeted onto the rig, no cleanup):
- wrist position jitter of 10-20 mm per frame and one-frame orientation spikes -> "shaky", "goes crazy";
- finger PIP/DIP joints rotating about every axis (up to 180 deg off their hinge) -> "spaghetti", "broken fingers";
- hand bent / twisted far past the forearm (100+ deg) -> "wrist looks fractured";
- a 1-3 s capture idle pose (elbows out) before and after the sign -> "goes wide", "takes 2 s before signing".

The fix keeps the captured sign (its path, timing and handshapes) and changes only what is physically wrong:
1. resample at 30 fps; remove one/two-frame spikes (median) and capture noise (zero-phase low-pass);
2. hand orientation smoothed in world space, then bent within anatomical wrist limits, its twist carried by the
   forearm (pronation/supination) instead of the wrist skin;
3. fingers as hinges: PIP/DIP flex only, MCP flex + spread (no roll), all within joint limits;
4. thumb joints without roll about their own bone, bend limited;
5. hands pushed out of the torso / head and apart when they pass through each other (arm IK, smooth offsets);
6. the capture idle is cut: the clip starts in the app's rest pose, blends into the sign as it begins and back to
   rest as it ends;
7. (v4 review, 2026-11-28) elbows and forearms kept clear of the torso: the elbow choice scores the clearance against
   the avatar's own torso outline, and clear_arms swings an elbow still in the body (hands unchanged).
"""
import numpy as np
from scipy.signal import butter, filtfilt, medfilt
from scipy.spatial.transform import Rotation as R

from rig import read_accessor, qmul, qinv, qnorm, qrot

FPS = 30.0
FINGERS = ('Index', 'Middle', 'Ring', 'Pinky')
PARALLEL = {'Index': -7.0, 'Middle': 0.5, 'Ring': 8.5, 'Pinky': 14.5}
SPREAD = {'Index': (-10, 16), 'Middle': (-10, 10), 'Ring': (-12, 10), 'Pinky': (-14, 22)}  # vs parallel, + thumbward
LIMITS = {'mcp': (-12, 95), 'pip': (-4, 110), 'dip': (-6, 80)}
WRIST = {'flex': 70.0, 'ext': 55.0, 'dev': 28.0, 'twist': 35.0}  # degrees from the bind pose (v3 first build)
# v3 review: wrists at 40-70 deg flexion or ~28 deg sideways read as "fractured" on this mesh. Real wrists deviate
# ~15 deg toward the thumb and ~30 toward the little finger; comfortable signing stays well inside the range.
WRIST_V3B = {'flex': 38.0, 'ext': 40.0, 'radial': 12.0, 'ulnar': 22.0, 'twist': 30.0}
_W = {'limits': WRIST_V3B}  # use_wrist(None) = the first-build limits


def use_wrist(limits):
    """Select the wrist limits for the following clips (WRIST_V3B for the clips rebuilt after the v3 review)."""
    _W['limits'] = limits


def _wl():
    w = _W['limits']
    if w is None:
        return {'flex': WRIST['flex'], 'ext': WRIST['ext'], 'radial': WRIST['dev'], 'ulnar': WRIST['dev'],
                'twist': WRIST['twist']}
    return w


# ---------------------------------------------------------------- sampling
def clip_channels(gltf, binary, rig, name):
    anim = next(a for a in gltf['animations'] if a['name'] == name)
    rot, weights = {}, None
    for ch in anim['channels']:
        s = anim['samplers'][ch['sampler']]
        t = read_accessor(gltf, binary, s['input'])[:, 0].astype(float)
        v = read_accessor(gltf, binary, s['output']).astype(float)
        path = ch['target']['path']
        if path == 'rotation':
            rot[rig.names[ch['target']['node']]] = (t, v)
        elif path == 'weights':
            weights = (t, v.reshape(len(t), -1))
    return rot, weights


def _qalign(q):
    q = np.array(q, float)
    for k in range(1, len(q)):
        if np.dot(q[k], q[k - 1]) < 0:
            q[k] = -q[k]
    return q


def sample(gltf, binary, rig, name, fps=FPS):
    """{bone: (N, 4)} sampled like three.js (slerp between keys), morph weights (N, k) or None, times."""
    rot, weights = clip_channels(gltf, binary, rig, name)
    dur = max(float(t[-1]) for t, _ in rot.values())
    n = int(round(dur * fps)) + 1
    times = np.linspace(0, dur, n)
    out = {}
    for bone, (t, v) in rot.items():
        v = _qalign(v)
        k = np.clip(np.searchsorted(t, times, 'right') - 1, 0, len(t) - 1)
        k2 = np.minimum(k + 1, len(t) - 1)
        span = np.maximum(t[k2] - t[k], 1e-9)
        f = np.clip((times - t[k]) / span, 0, 1)
        a, b = v[k], v[k2]
        d = np.sum(a * b, 1)
        b = np.where(d[:, None] < 0, -b, b)
        d = np.abs(d)
        th = np.arccos(np.clip(d, -1, 1))
        s = np.sin(th)
        small = s < 1e-6
        wa = np.where(small, 1 - f, np.sin((1 - f) * th) / np.where(small, 1, s))
        wb = np.where(small, f, np.sin(f * th) / np.where(small, 1, s))
        q = wa[:, None] * a + wb[:, None] * b
        out[bone] = _qalign(q / np.linalg.norm(q, axis=1, keepdims=True))
    w = None
    if weights is not None:
        t, v = weights
        w = np.stack([np.interp(times, t, v[:, j]) for j in range(v.shape[1])], 1)
    return times, out, w


# ---------------------------------------------------------------- filters
def lowpass(x, fc, fps=FPS, order=2):
    """Zero-phase Butterworth low-pass along axis 0 (edges padded by reflection)."""
    if len(x) < 10:
        return x
    b, a = butter(order, fc / (fps / 2))
    return filtfilt(b, a, x, axis=0, padtype='even', padlen=min(len(x) - 1, 3 * max(len(a), len(b))))


def despike(x, k=5):
    if len(x) < k:
        return x
    return np.stack([medfilt(x[:, j], k) for j in range(x.shape[1])], 1)


def qfilter(q, fc, spikes=True):
    q = _qalign(q)
    if spikes:
        q = despike(q, 5)
    q = lowpass(q, fc)
    return q / np.linalg.norm(q, axis=1, keepdims=True)


# ---------------------------------------------------------------- joints
def speed_limit(q, cap_deg=20.0):
    """Cap how far a rotation track turns between frames (forward and backward pass, averaged): a captured hand
    that flips 150+ deg in one or two frames turns over several frames instead."""
    rot = R.from_quat(q)
    n = len(q)

    def run(order):
        out = [rot[order[0]]]
        for k in order[1:]:
            d = out[-1].inv() * rot[k]
            ang = d.magnitude()
            if ang > np.radians(cap_deg):
                d = R.from_rotvec(d.as_rotvec() * (np.radians(cap_deg) / ang))
            out.append(out[-1] * d)
        return out
    fwd = run(list(range(n)))
    bwd = run(list(range(n - 1, -1, -1)))[::-1]
    res = []
    for a, b in zip(fwd, bwd):
        h = (a.inv() * b).as_rotvec() * 0.5
        res.append((a * R.from_rotvec(h)).as_quat())
    return _qalign(np.array(res))


def _twist(q, axis):
    """Swing-twist split of q (x, y, z, w) about a local axis (0 = X, 1 = Y): returns (twist deg, swing quat)."""
    t = np.zeros_like(q)
    t[:, axis] = q[:, axis]
    t[:, 3] = q[:, 3]
    n = np.linalg.norm(t, axis=1, keepdims=True)
    t = np.where(n > 1e-9, t / np.maximum(n, 1e-9), np.array([0, 0, 0, 1.0]))
    ang = np.degrees(2 * np.arctan2(t[:, axis], t[:, 3]))
    ang = (ang + 180) % 360 - 180
    swing = (R.from_quat(q) * R.from_quat(t).inv()).as_quat()
    return ang, swing


def _axis_q(axis, deg):
    v = np.zeros((len(deg), 3))
    v[:, axis] = np.radians(deg)
    return R.from_rotvec(v)


def fingers(Q, rig, side, fc=5.0):
    """Hinge fingers within limits; returns the changed {bone: (N, 4)}."""
    s = 1 if side == 'Right' else -1
    out = {}
    for f in FINGERS:
        for j in (1, 2, 3):
            n = f'{side}Hand{f}{j}'
            if n not in Q:
                continue
            rest = rig.rest_r[rig.index[n]]
            z0 = qnorm(qmul(rest, qinv(qnorm([rest[0], 0, 0, rest[3]]))))  # rest without its flex
            rel = R.from_quat(np.tile(z0, (len(Q[n]), 1))).inv() * R.from_quat(Q[n])
            if j == 1:
                e = np.unwrap(rel.as_euler('YZX'), axis=0)  # radians: roll, spread (Z), flex (X)
                e = np.degrees(e)
                e[:, 0] = 0.0
                spread = -e[:, 1] * s - PARALLEL[f]
                spread = np.clip(despike(spread[:, None])[:, 0], *SPREAD[f])
                flex = np.clip(despike(e[:, 2][:, None])[:, 0], *LIMITS['mcp'])
                spread, flex = lowpass(spread, fc), lowpass(flex, fc)
                q = (R.from_quat(np.tile(z0, (len(flex), 1))) * _axis_q(2, -(spread + PARALLEL[f]) * s)
                     * _axis_q(0, flex)).as_quat()
            else:
                ang, _ = _twist(rel.as_quat(), 0)
                ang = np.degrees(np.unwrap(np.radians(ang)))
                lim = LIMITS['pip' if j == 2 else 'dip']
                flex = lowpass(np.clip(despike(ang[:, None])[:, 0], *lim), fc)
                q = (R.from_quat(np.tile(z0, (len(flex), 1))) * _axis_q(0, flex)).as_quat()
            out[n] = speed_limit(_qalign(q), 18.0)  # no finger joint turns > 18 deg in one frame (540 deg/s)
    # thumb: no roll about the bone itself, limited bend, smoothed
    for j, lim in ((1, 75.0), (2, 70.0), (3, 80.0)):
        n = f'{side}HandThumb{j}'
        if n not in Q:
            continue
        rest = rig.rest_r[rig.index[n]]
        rel = R.from_quat(np.tile(rest, (len(Q[n]), 1))).inv() * R.from_quat(Q[n])
        rv = rel.as_rotvec()
        if j > 1:
            _, sw = _twist(rel.as_quat(), 1)
            rv = R.from_quat(sw).as_rotvec()
        ang = np.linalg.norm(rv, axis=1, keepdims=True)
        rv = rv * np.minimum(1, np.radians(lim) / np.maximum(ang, 1e-9))
        rv = lowpass(despike(rv), fc)
        out[n] = _qalign((R.from_quat(np.tile(rest, (len(rv), 1))) * R.from_rotvec(rv)).as_quat())
    return out


def wrist_limits(hand_l, fore_l, rig, side, share=0.75):
    """Bend the hand within wrist limits (from the bind pose) and move its twist into the forearm.

    hand_l / fore_l: (N, 4) local rotations. Moving twist keeps the hand's world orientation exactly (the forearm
    turns about its own axis, the hand counter-turns); only the bend limits change where the hand points."""
    n = len(hand_l)
    WL = _wl()
    rest = R.from_quat(np.tile(rig.rest_r[rig.index[f'{side}Hand']], (n, 1)))
    H, F = R.from_quat(hand_l), R.from_quat(fore_l)
    for _ in range(2):
        tw, _ = _twist((rest.inv() * H).as_quat(), 1)
        tw = np.degrees(np.unwrap(np.radians(tw)))
        keep = np.clip(tw * (1 - share), -WL['twist'], WL['twist'])
        move = tw - keep
        F = F * _axis_q(1, move)
        H = _axis_q(1, -move) * H
    # bend limits on the swing part (twist is already small): rotation vector x = flex(+)/extension(-), z = deviation
    # (+z turns the fingers toward local -X: the little-finger side of the right hand, the thumb side of the left)
    tw, sw = _twist((rest.inv() * H).as_quat(), 1)
    rv = R.from_quat(sw).as_rotvec()
    x, z = np.degrees(rv[:, 0]), np.degrees(rv[:, 2])
    lim_x = np.where(x >= 0, WL['flex'], WL['ext'])
    radial = -z * (1 if side == 'Right' else -1) > 0
    lim_z = np.where(radial, WL['radial'], WL['ulnar'])
    k = np.sqrt((x / lim_x) ** 2 + (z / lim_z) ** 2)  # elliptic limit
    scale = np.where(k > 1, 1 / np.maximum(k, 1e-9), 1.0)
    rv2 = np.radians(np.c_[x * scale, np.zeros(n), z * scale])
    H = rest * R.from_rotvec(rv2) * _axis_q(1, tw)
    return _qalign(H.as_quat()), _qalign(F.as_quat())


# ---------------------------------------------------------------- forward kinematics (vectorised over frames)
def fk(rig, Q, n, names=None):
    """World rotations (Rotation, N) and positions (N, 3) of every node (or of `names` and their ancestors)."""
    wr, wp = {}, {}
    need = None
    if names:
        need = set()
        for nm in names:
            i = rig.index[nm]
            while i is not None:
                need.add(i)
                i = rig.parent.get(i)
    ws = {}
    for i in rig.order:
        if need is not None and i not in need:
            continue
        nm = rig.names[i]
        r = R.from_quat(Q[nm]) if nm in Q else R.from_quat(np.tile(rig.base_r[i], (n, 1)))
        t, s = rig.base_t[i], rig.base_s[i]
        if i in rig.parent:
            p = rig.parent[i]
            wp[i] = wp[p] + wr[p].apply(ws[p] * t)
            wr[i] = wr[p] * r
            ws[i] = ws[p] * s
        else:
            wp[i], wr[i], ws[i] = np.tile(t, (n, 1)), r, s
    return {rig.names[i]: v for i, v in wr.items()}, {rig.names[i]: v for i, v in wp.items()}


ARM_BONES = ('Shoulder', 'Arm', 'ForeArm')
BODY_BONES = ('Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head')


def natural_elbow(rig, Q, side, wrist, hand_w, elbow_orig, fc=2.5):
    """Elbow positions (N, 3) that let the wrist stay close to straight for the given wrist positions and hand
    orientations: the captured elbow is kept where the wrist is fine and swivelled where the capture left the hand
    bent 90+ degrees off the forearm (retargeting error). Smoothed in time."""
    n = len(wrist)
    a, f, h = f'{side}Arm', f'{side}ForeArm', f'{side}Hand'
    _, wp = fk(rig, Q, n, [a])
    S = wp[a]
    l1 = np.linalg.norm(rig.base_t[rig.index[f]])
    l2 = np.linalg.norm(rig.base_t[rig.index[h]])
    d = wrist - S
    L = np.minimum(np.linalg.norm(d, axis=1), (l1 + l2) * 0.999)
    u = d / np.linalg.norm(d, axis=1, keepdims=True)
    ca = (l1 ** 2 - l2 ** 2 + L ** 2) / (2 * L)
    hh = np.sqrt(np.maximum(l1 ** 2 - ca ** 2, 0))
    C0 = S + u * ca[:, None]
    # circle basis: u1 = toward the captured elbow
    e0 = elbow_orig - C0
    e0 -= np.sum(e0 * u, 1, keepdims=True) * u
    down = np.array([0, -1.0, 0]) - np.sum(np.array([0, -1.0, 0]) * u, 1, keepdims=True) * u
    weak = np.linalg.norm(e0, axis=1) < 1e-4
    e0[weak] = down[weak]
    u1 = e0 / np.linalg.norm(e0, axis=1, keepdims=True)
    u2 = np.cross(u, u1)
    rest = rig.rest_r[rig.index[h]]
    ideal = (hand_w * R.from_quat(np.tile(rest, (n, 1))).inv()).apply([0, 1, 0])  # forearm axis for a straight wrist
    phis = np.radians(np.arange(-180, 180, 5.0))
    mirror = 1 if side == 'Right' else -1
    best = np.zeros(n)
    WL = _W['limits']
    a0 = R.from_quat(rest).inv().apply([0, 1, 0])  # forearm axis in the hand frame at a straight wrist
    for k in range(n):
        E = C0[k] + hh[k] * (np.cos(phis)[:, None] * u1[k] + np.sin(phis)[:, None] * u2[k])
        fd = wrist[k] - E
        fd /= np.linalg.norm(fd, axis=1, keepdims=True)
        if WL is None:
            bend = np.degrees(np.arccos(np.clip(fd @ ideal[k], -1, 1)))
            cost = np.maximum(bend - 30, 0) * 1.0 + np.maximum(bend - 65, 0) * 4.0
        else:
            # wrist angles this forearm leaves (hand frame): flexion when the forearm leans to the back of the hand
            ah = hand_w[k].inv().apply(fd)
            flex = -np.degrees(np.arctan2(ah[:, 2], ah[:, 1]) - np.arctan2(a0[2], a0[1]))
            dev = np.degrees(np.arctan2(ah[:, 0], ah[:, 1]) - np.arctan2(a0[0], a0[1]))
            radial = -dev * mirror  # > 0: toward the thumb
            ex = np.where(flex >= 0, flex / WL['flex'], -flex / WL['ext'])
            ez = np.where(radial >= 0, radial / WL['radial'], -radial / WL['ulnar'])
            kk = np.sqrt(ex ** 2 + ez ** 2)
            cost = np.maximum(kk - 0.35, 0) * 40 + np.maximum(kk - 1, 0) * 200
        cost += np.maximum(E[:, 1] - (S[k, 1] - 0.14), 0) * 900        # elbow raised toward shoulder height
        if WL is not None:  # v3 review: elbows lifted to shoulder height read as strained ("arm raised")
            cost += np.maximum(E[:, 1] - (S[k, 1] - 0.14), 0) * 5000
        cost += np.maximum(mirror * (E[:, 0]) + 0.10, 0) * 300            # elbow across the body midline
        cost += np.maximum(S[k, 2] - 0.12 - E[:, 2], 0) * 300              # elbow far behind the back
        cost += np.degrees(np.abs(np.angle(np.exp(1j * phis)))) * 0.25     # stay near the captured elbow
        if TORSO.get('slices'):  # v4 review: elbow / forearm kept clear of the torso (no tucked or buried elbows)
            de = torso_distance(E)
            df = np.min([torso_distance(E + (wrist[k] - E) * s) for s in (0.25, 0.5, 0.75)], 0)
            cost += np.maximum(ELBOW_CLEAR - de, 0) * ARM_W + np.maximum(FOREARM_CLEAR - df, 0) * ARM_W
        best[k] = phis[int(np.argmin(cost))]
    best = lowpass(np.unwrap(best), fc)
    return C0 + hh[:, None] * (np.cos(best)[:, None] * u1 + np.sin(best)[:, None] * u2)


def smooth_pose(rig, Q, fc_body=3.0, fc_arm=4.0, fc_hand=4.0, fc_fingers=5.0, share=0.75):
    """All the per-frame fixes (1-4 in the module doc). Q: {bone: (N, 4)} -> new dict."""
    n = len(next(iter(Q.values())))
    out = dict(Q)
    for b in BODY_BONES:
        if b in Q:
            out[b] = qfilter(Q[b], fc_body)
    for side in ('Right', 'Left'):
        hand = f'{side}Hand'
        wr_raw, _ = fk(rig, Q, n, [hand])
        hand_w = R.from_quat(qfilter(speed_limit(wr_raw[hand].as_quat()), fc_hand))
        for b in ARM_BONES:
            nm = side + b
            if nm in Q:
                out[nm] = qfilter(Q[nm], fc_arm)
        # wrist position from the smoothed arm; elbow re-chosen so the wrist can stay natural
        _, wp_new = fk(rig, out, n, [hand])
        wrist = wp_new[hand]
        elbow = natural_elbow(rig, out, side, wrist, hand_w, wp_new[f'{side}ForeArm'])
        out.update(arm_ik(rig, out, side, wrist, hand_w, elbow))
        out[hand], out[f'{side}ForeArm'] = wrist_limits(out[hand], out[f'{side}ForeArm'], rig, side, share)
        out.update(fingers(Q, rig, side, fc_fingers))
    for b in Q:  # legs, eyes, ends: just de-noise
        if b not in out or out[b] is Q[b]:
            out[b] = qfilter(Q[b], fc_body)
    return out


# ---------------------------------------------------------------- start / end
def _smoothstep(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def _hermite(rest, target, vel, T, n):
    """Per-bone rotation path from `rest` (zero velocity) to `target` arriving with angular velocity `vel`
    (rotvec / s, in the target's local frame) over T seconds, n frames (the last one is `target`)."""
    u = np.linspace(0, 1, n)
    h00, h10, h01, h11 = 2*u**3 - 3*u**2 + 1, u**3 - 2*u**2 + u, -2*u**3 + 3*u**2, u**3 - u**2
    tgt = R.from_quat(target)
    r0 = (tgt.inv() * R.from_quat(rest)).as_rotvec()
    rel = h00[:, None] * r0 + h11[:, None] * vel * T  # h01 * 0 (target) + h10 * 0 (rest has no velocity)
    return (tgt * R.from_rotvec(rel)).as_quat()


def retime(rig, times, Q, W=None, near_m=0.12, fps=FPS, bounds=None):
    """Cut the capture idle before / after the sign: the clip starts in the rest pose (base =
    SIGN_RELAXED_NEUTRAL), moves straight to where the sign begins (ease-in, joining the sign at its own speed),
    and returns to rest the same way once the sign is done. Returns (times, Q, W, info)."""
    n = len(times)
    _, wp = fk(rig, Q, n, ['RightHand', 'LeftHand'])
    rest = {b: np.tile(rig.base_r[rig.index[b]], (1, 1)) for b in Q}
    _, rp = fk(rig, rest, 1, ['RightHand', 'LeftHand'])
    hands = ('RightHand', 'LeftHand')
    d = np.max([np.linalg.norm(wp[h] - rp[h][0], axis=1) for h in hands], 0)
    speed = np.max([np.linalg.norm(np.gradient(wp[h], axis=0), axis=1) * fps for h in hands], 0)
    peak = d.max()
    if peak < near_m:
        return times, Q, W, {'trimmedStartS': 0.0, 'trimmedEndS': 0.0}
    ok = (d >= 0.6 * peak) & ((speed < 0.35) | (d >= 0.9 * peak))
    k_in = int(np.argmax(ok))
    k_out = int(n - 1 - np.argmax(ok[::-1]))
    if k_out <= k_in:
        k_in, k_out = int(np.argmax(d)), int(np.argmax(d))
    if bounds is not None:
        k_in, k_out = bounds[0], n - 1 - bounds[1]
    # transition times from the distance to cover (about 1 m/s on average, eased)
    t_in = float(np.clip(d[k_in] / 1.15, 0.28, 0.45))
    t_out = float(np.clip(d[k_out] / 1.05, 0.3, 0.5))
    n_in, n_out = int(round(t_in * fps)) + 1, int(round(t_out * fps)) + 1
    mid = np.arange(k_in, k_out + 1)
    out = {}
    for b, q in Q.items():
        r0 = np.tile(rig.base_r[rig.index[b]], (1, 1))
        qa, qb = q[k_in], q[min(k_in + 1, n - 1)]
        v_in = (R.from_quat(qa).inv() * R.from_quat(qb)).as_rotvec() * fps * (1 if k_in + 1 < n else 0)
        qc, qd = q[k_out], q[max(k_out - 1, 0)]
        v_out = (R.from_quat(qc).inv() * R.from_quat(qd)).as_rotvec() * fps * (1 if k_out > 0 else 0)
        a = _hermite(np.tile(r0, (n_in, 1)), np.tile(qa, (n_in, 1)), v_in, t_in, n_in)[:-1]
        c = _hermite(np.tile(r0, (n_out, 1)), np.tile(qc, (n_out, 1)), v_out, t_out, n_out)[::-1][1:]
        out[b] = _qalign(np.concatenate([a, q[mid], c]))
    out = cartesian_transitions(rig, out, n_in, n_out, t_in, t_out, fps)
    m = len(next(iter(out.values())))
    t = np.arange(m) / fps
    Wn = None
    if W is not None:
        ramp_in, ramp_out = np.linspace(0, 1, n_in)[:-1, None], np.linspace(1, 0, n_out)[1:, None]
        Wn = np.concatenate([W[k_in] * ramp_in, W[mid], W[k_out] * ramp_out])
    return t, out, Wn, {'trimmedStartS': round(k_in / fps, 3), 'trimmedEndS': round((n - 1 - k_out) / fps, 3),
                        'blendInS': round(t_in, 3), 'blendOutS': round(t_out, 3)}


def final_smooth(Q, fc=6.0):
    """Last light pass on the arm chain (after IK pushes, anchors and joins): removes the small high-frequency
    steps those corrections leave; signing motion (< 5 Hz) passes."""
    Q = dict(Q)
    for side in ('Right', 'Left'):
        for b in ('Shoulder', 'Arm', 'ForeArm', 'Hand'):
            if side + b in Q:
                Q[side + b] = qfilter(Q[side + b], fc, spikes=False)
    return Q


def clean_clip(gltf, binary, rig, name, mesh, **kw):
    times, Q, W = sample(gltf, binary, rig, name)
    if ARM_CLEARANCE:
        use_torso(rig, mesh)
    Q2 = smooth_pose(rig, Q, **kw)
    t, Q3, W3, info = retime(rig, times, Q2, W)
    Q3, info['pushedOutMm'] = resolve_body(rig, Q3, mesh)
    Q3, info['handsApartMm'] = resolve_hands(rig, Q3)
    Q3, again = resolve_body(rig, Q3, mesh)  # the hands' push may have moved a hand into the body
    info['pushedOutMm'] = {s: max(info['pushedOutMm'][s], again[s]) for s in again}
    for side in ('Right', 'Left'):  # IK may have bent the wrist again
        Q3[f'{side}Hand'], Q3[f'{side}ForeArm'] = wrist_limits(Q3[f'{side}Hand'], Q3[f'{side}ForeArm'], rig, side)
    Q3 = final_smooth(Q3)
    info['sourceS'] = round(float(times[-1]), 3)
    info['durationS'] = round(float(t[-1]), 3)
    return t, Q3, W3, info


def to_frames(t, Q):
    return [(float(t[k]), {b: q[k] for b, q in Q.items()}) for k in range(len(t))]


# ---------------------------------------------------------------- arm IK (per frame)
def _between(u, v):
    """Rotation taking direction u onto v (rows)."""
    u = u / np.linalg.norm(u, axis=1, keepdims=True)
    v = v / np.linalg.norm(v, axis=1, keepdims=True)
    c = np.cross(u, v)
    d = np.sum(u * v, 1)
    q = np.c_[c, 1 + d]
    bad = q[:, 3] < 1e-8
    if bad.any():  # opposite: any perpendicular axis
        perp = np.cross(u[bad], [1, 0, 0])
        perp[np.linalg.norm(perp, axis=1) < 1e-6] = np.cross(u[bad][np.linalg.norm(perp, axis=1) < 1e-6], [0, 1, 0])
        q[bad] = np.c_[perp, np.zeros(bad.sum())]
    return R.from_quat(q / np.linalg.norm(q, axis=1, keepdims=True))


def arm_ik(rig, Q, side, wrist, hand_w, elbow_hint):
    """Arm / ForeArm / Hand local rotations (N, 4) so the wrist is at `wrist` (N, 3, world), the hand has world
    orientation `hand_w` (Rotation, N) and the elbow lies toward `elbow_hint` (N, 3, world)."""
    n = len(wrist)
    a, f, h = f'{side}Arm', f'{side}ForeArm', f'{side}Hand'
    wr, wp = fk(rig, Q, n, [a])
    S = wp[a]
    l1 = np.linalg.norm(rig.base_t[rig.index[f]])
    l2 = np.linalg.norm(rig.base_t[rig.index[h]])
    d = wrist - S
    L = np.minimum(np.linalg.norm(d, axis=1), (l1 + l2) * 0.999)
    u = d / np.linalg.norm(d, axis=1, keepdims=True)
    ca = (l1 ** 2 - l2 ** 2 + L ** 2) / (2 * L)
    hh = np.sqrt(np.maximum(l1 ** 2 - ca ** 2, 0))
    pv = elbow_hint - S
    pv = pv - np.sum(pv * u, 1, keepdims=True) * u
    pv /= np.linalg.norm(pv, axis=1, keepdims=True) + 1e-9
    E = S + u * ca[:, None] + pv * hh[:, None]
    W = S + u * L[:, None]
    parent = wr[rig.names[rig.parent[rig.index[a]]]]
    arm_w = wr[a]
    arm_w2 = _between(arm_w.apply([0, 1, 0]), E - S) * arm_w
    fore_w = arm_w2 * R.from_quat(Q[f])
    fore_w2 = _between(fore_w.apply([0, 1, 0]), W - E) * fore_w
    return {a: _qalign((parent.inv() * arm_w2).as_quat()),
            f: _qalign((arm_w2.inv() * fore_w2).as_quat()),
            h: _qalign((fore_w2.inv() * hand_w).as_quat())}


def hand_points(rig, Q, n, side):
    names = [f'{side}Hand', f'{side}HandMiddle1'] + [f'{side}Hand{f}4' for f in FINGERS] + [f'{side}HandThumb4']
    wr, wp = fk(rig, Q, n, names)
    return wr, wp, names


BODY_SKIN = ('Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head')
_BODY = {}


def body_model(rig, mesh):
    """Torso / neck / head surface points from the avatar mesh (bind pose), each attached to its main bone."""
    if id(rig) in _BODY:
        return _BODY[id(rig)]
    verts = mesh.skin(rig, {})
    main = mesh.joints[np.arange(len(verts)), np.argmax(mesh.weights, 1)]
    names = [rig.names[mesh.joint_nodes[k]] for k in main]
    wr, wp = rig.world({})
    model = []
    for b in BODY_SKIN:
        sel = np.array([nm == b for nm in names])
        if b == 'Hips':  # only the belly part, not the legs
            sel &= verts[:, 1] > wp[rig.index['Hips']][1] - 0.02
        if not sel.any():
            continue
        i = rig.index[b]
        local = np.array([qrot(qinv(wr[i]), v - wp[i]) for v in verts[sel]])
        model.append((b, local))
    _BODY[id(rig)] = model
    return model


# ---------------------------------------------------------------- arms vs torso (v4 review: "elbows go through the body",
# "elbows too tucked in"): the elbow choice only looked at the wrist, and the body check only at the hands, so with the
# hands near the midline the hanging elbow sat inside the waist and the forearm came out of the torso.
ARM_CLEARANCE = True  # v4 review fix; False reproduces the round-2 finishing exactly
TORSO = {}          # 'slices': {y index: (ConvexHull equations in x, z)}, set by use_torso()
TORSO_STEP = 0.01   # m between horizontal slices
TORSO_BINS = 72     # outline resolution (5 deg)
ELBOW_CLEAR = 0.07    # wanted elbow-joint distance to the torso surface (rest pose, arms hanging free: 0.089)
FOREARM_CLEAR = 0.045  # wanted forearm-axis distance to the torso surface (forearm radius ~0.03 + a gap)
ARM_W = 4000.0          # elbow cost per metre short of the wanted clearance (wrist cost: 40 per wrist-limit unit)


def use_torso(rig, mesh):
    """Torso / neck / head cross-sections of the avatar mesh (bind pose) for arm clearance; cached per rig."""
    key = id(rig)
    if TORSO.get('key') == key:
        return TORSO['slices']
    model = body_model(rig, mesh)
    wr, wp = rig.world({})
    cloud = np.concatenate([np.array([qrot(wr[rig.index[b]], v) for v in loc]) + wp[rig.index[b]] for b, loc in model])
    # radial outline per slice (not a convex hull: the hollow between the chest and the side, where an arm rests,
    # must count as outside)
    slices = {}
    for k in range(int(0.9 / TORSO_STEP), int(1.75 / TORSO_STEP)):
        y = k * TORSO_STEP
        sl = cloud[np.abs(cloud[:, 1] - y) < TORSO_STEP][:, [0, 2]]
        if len(sl) < 12:
            continue
        c = np.array([0.0, sl[:, 1].mean()])  # the body is symmetric about x = 0
        ang = np.arctan2(sl[:, 1] - c[1], sl[:, 0] - c[0])
        rad = np.linalg.norm(sl - c, axis=1)
        bins = ((ang + np.pi) / (2 * np.pi) * TORSO_BINS).astype(int) % TORSO_BINS
        r = np.full(TORSO_BINS, np.nan)
        for i in range(TORSO_BINS):
            if (bins == i).any():
                r[i] = rad[bins == i].max()
        good = ~np.isnan(r)
        if good.sum() < TORSO_BINS // 2:
            continue
        idx = np.arange(TORSO_BINS)
        r = np.interp(idx, idx[good], r[good], period=TORSO_BINS)
        slices[k] = (c, r)
    ks = sorted(slices)
    for k in range(ks[0], ks[-1] + 1):  # a thin slice with too few points takes its neighbour's outline
        if k not in slices:
            slices[k] = slices[min(ks, key=lambda j: abs(j - k))]
    TORSO.update(key=key, slices=slices)
    return slices


def torso_distance(P):
    """Signed horizontal distance (m) of points (M, 3) from the torso surface at their height: < 0 inside, large
    outside (no slice there). Needs use_torso() first; without it every point counts as far outside."""
    P = np.atleast_2d(P)
    out = np.full(len(P), 1.0)
    slices = TORSO.get('slices')
    if not slices:
        return out
    ks = np.round(P[:, 1] / TORSO_STEP).astype(int)
    for k in np.unique(ks):
        sl = slices.get(int(k))
        if sl is None:
            continue
        c, r = sl
        sel = ks == k
        v = P[sel][:, [0, 2]] - c
        ang = np.arctan2(v[:, 1], v[:, 0])
        f = (ang + np.pi) / (2 * np.pi) * TORSO_BINS - 0.5
        i0 = np.floor(f).astype(int) % TORSO_BINS
        w = f - np.floor(f)
        rr = r[i0] * (1 - w) + r[(i0 + 1) % TORSO_BINS] * w
        out[sel] = np.linalg.norm(v, axis=1) - rr   # radial distance to the outline (< 0 inside)
    return out


def arm_clearance(rig, Q, n, side):
    """Per frame: (elbow distance to the torso, smallest forearm-axis distance), metres."""
    _, wp = fk(rig, Q, n, [f'{side}ForeArm', f'{side}Hand'])
    E, W = wp[f'{side}ForeArm'], wp[f'{side}Hand']
    de = torso_distance(E)
    df = np.min([torso_distance(E + (W - E) * s) for s in (0.25, 0.5, 0.75)], 0)
    return de, df


def _hand_on_body(rig, Q, n, side, near=0.03):
    """Per frame: a hand point within `near` of the torso / head surface (an intended body contact)."""
    names = [f'{side}{p}' for p in ('Hand', 'HandMiddle1', 'HandIndex4', 'HandMiddle4', 'HandThumb4', 'HandPinky4')]
    _, wp = fk(rig, Q, n, names)
    return np.min([torso_distance(wp[nm]) for nm in names], 0) < near


def clear_arms(rig, Q, fc=2.0, stay=0.5):
    """Elbow-only repair (v4 review): see _swing_elbows. The hands never move, so contacts and handshapes stay exact.
    A forearm that still touches the body afterwards means the hands themselves are too close: that is an authoring
    fix, caught by the arm-clearance gate (vocab_v4.py verify / audit), not something to push here."""
    return _swing_elbows(rig, Q, fc, stay)


def _swing_elbows(rig, Q, fc=2.0, stay=0.5):
    """Swing each elbow (about the shoulder-wrist line) until elbow and forearm clear the torso; the hand's world
    position and orientation are kept exactly, so contacts, handshapes and the wrist path do not change. Frames
    already clear keep their elbow. The swing is low-passed in time. Returns (Q, report: worst deficit mm before /
    after, per side)."""
    n = len(next(iter(Q.values())))
    out = dict(Q)
    report = {}
    if not TORSO.get('slices'):
        return out, report
    WL = _W['limits'] or {'flex': WRIST['flex'], 'ext': WRIST['ext'], 'radial': 12.0, 'ulnar': 22.0}
    for side in ('Right', 'Left'):
        a, f, h = f'{side}Arm', f'{side}ForeArm', f'{side}Hand'
        de, df = arm_clearance(rig, out, n, side)
        deficit = np.maximum(ELBOW_CLEAR - de, FOREARM_CLEAR - df)
        before = float(max(deficit.max(), 0))
        if before < 0.004:
            report[side] = (round(before * 1000), round(before * 1000))
            continue
        wr, wp = fk(rig, out, n, [h])
        wrist, hand_w, E0, S = wp[h], wr[h], wp[f], wp[a]
        l1 = np.linalg.norm(rig.base_t[rig.index[f]])
        l2 = np.linalg.norm(rig.base_t[rig.index[h]])
        d = wrist - S
        L = np.minimum(np.linalg.norm(d, axis=1), (l1 + l2) * 0.999)
        u = d / np.linalg.norm(d, axis=1, keepdims=True)
        ca = (l1 ** 2 - l2 ** 2 + L ** 2) / (2 * L)
        hh = np.sqrt(np.maximum(l1 ** 2 - ca ** 2, 0))
        C0 = S + u * ca[:, None]
        e0 = E0 - C0
        e0 -= np.sum(e0 * u, 1, keepdims=True) * u
        u1 = e0 / np.maximum(np.linalg.norm(e0, axis=1, keepdims=True), 1e-9)
        u2 = np.cross(u, u1)
        rest = rig.rest_r[rig.index[h]]
        a0 = R.from_quat(rest).inv().apply([0, 1, 0])
        mirror = 1 if side == 'Right' else -1
        phis = np.radians(np.arange(-90, 91, 3.0))
        best = np.zeros(n)
        for k in range(n):
            if deficit[k] <= 0:
                continue
            E = C0[k] + hh[k] * (np.cos(phis)[:, None] * u1[k] + np.sin(phis)[:, None] * u2[k])
            fd = wrist[k] - E
            fd /= np.linalg.norm(fd, axis=1, keepdims=True)
            ah = hand_w[k].inv().apply(fd)
            flex = -np.degrees(np.arctan2(ah[:, 2], ah[:, 1]) - np.arctan2(a0[2], a0[1]))
            dev = np.degrees(np.arctan2(ah[:, 0], ah[:, 1]) - np.arctan2(a0[0], a0[1]))
            radial = -dev * mirror
            kk = np.sqrt(np.where(flex >= 0, flex / WL['flex'], -flex / WL['ext']) ** 2 +
                         np.where(radial >= 0, radial / WL['radial'], -radial / WL['ulnar']) ** 2)
            cde = torso_distance(E)
            cdf = np.min([torso_distance(E + (wrist[k] - E) * s) for s in (0.25, 0.5, 0.75)], 0)
            cost = (np.maximum(ELBOW_CLEAR - cde, 0) + np.maximum(FOREARM_CLEAR - cdf, 0)) * ARM_W
            cost += np.maximum(kk - 1.0, 0) * 400 + np.maximum(kk - 0.6, 0) * 30   # stay inside the wrist limits
            cost += np.maximum(E[:, 1] - (S[k, 1] - 0.14), 0) * 5900               # no raised elbow
            cost += np.maximum(mirror * E[:, 0] + 0.10, 0) * 300                    # not across the midline
            cost += np.degrees(np.abs(phis)) * stay                                 # move as little as needed
            best[k] = phis[int(np.argmin(cost))]
        best = lowpass(best, fc) if n >= 10 else best
        elbow = C0 + hh[:, None] * (np.cos(best)[:, None] * u1 + np.sin(best)[:, None] * u2)
        out.update(arm_ik(rig, out, side, wrist, hand_w, elbow))
        de2, df2 = arm_clearance(rig, out, n, side)
        after = float(max(np.maximum(ELBOW_CLEAR - de2, FOREARM_CLEAR - df2).max(), 0))
        report[side] = (round(before * 1000), round(after * 1000))
    return out, report


def _hull_push(pts2, p2, margin):
    """2-D: if p2 is inside the convex hull of pts2 (+margin), the shortest move that puts it outside."""
    from scipy.spatial import ConvexHull
    if len(pts2) < 4:
        return None
    try:
        hull = ConvexHull(pts2)
    except Exception:
        return None
    eq = hull.equations  # n . x + c <= 0 inside
    dist = eq[:, :2] @ p2 + eq[:, 2] - margin
    if (dist < 0).all():
        k = int(np.argmax(dist))  # closest face
        return -dist[k] * eq[k, :2]
    return None


HAND_PTS = ('Hand', 'HandMiddle1', 'HandIndex1', 'HandPinky1', 'HandIndex4', 'HandMiddle4', 'HandRing4',
            'HandPinky4', 'HandThumb4', 'HandIndex2', 'HandMiddle2')
MARGIN = {'Hand': 0.022, 'HandMiddle1': 0.016, 'HandIndex1': 0.012, 'HandPinky1': 0.012}


def body_penetration(rig, Q, n, side, mesh, band=0.015):
    """Per frame: the push (N, 3) that takes the deepest hand point out of the torso / neck / head mesh
    (horizontal slices of the actual surface)."""
    names = [side + p for p in HAND_PTS]
    model = body_model(rig, mesh)
    _, wp = fk(rig, Q, n, names)
    wrb, wpb = fk(rig, Q, n, [b for b, _ in model])
    push = np.zeros((n, 3))
    for k in range(n):
        cloud = np.concatenate([wrb[b][k].apply(loc) + wpb[b][k] for b, loc in model])
        for nm, short in zip(names, HAND_PTS):
            P = wp[nm][k]
            sl = cloud[np.abs(cloud[:, 1] - P[1]) < band]
            mv = _hull_push(sl[:, [0, 2]], P[[0, 2]], MARGIN.get(short, 0.006))
            if mv is not None and np.linalg.norm(mv) > np.linalg.norm(push[k]):
                push[k] = [mv[0], 0, mv[1]]
    return push


def _envelope(x, fps=FPS, lead=0.12):
    """Spread a per-frame push in time so the hand moves out of the way smoothly before and after contact."""
    k = int(lead * fps)
    pad = np.pad(x, ((k, k), (0, 0)), mode='edge')
    mx = np.stack([pad[i:i + len(x)] for i in range(2 * k + 1)])
    idx = np.argmax(np.linalg.norm(mx, axis=2), axis=0)
    env = mx[idx, np.arange(len(x))]
    return lowpass(env, 3.0) if len(x) >= 10 else env


def resolve_body(rig, Q, mesh, rounds=3):
    """Push both hands out of the torso / head with the arm IK (hand orientation kept)."""
    n = len(next(iter(Q.values())))
    Q = dict(Q)
    report = {}
    for side in ('Right', 'Left'):
        worst = 0.0
        for _ in range(rounds):
            push = body_penetration(rig, Q, n, side, mesh)
            depth = np.linalg.norm(push, axis=1).max()
            worst = max(worst, depth)
            if depth < 0.002:
                break
            env = _envelope(push)
            env *= 1.0 + 0.15  # small overshoot so one round is usually enough
            wr, wp = fk(rig, Q, n, [f'{side}Hand', f'{side}ForeArm'])
            Q.update(arm_ik(rig, Q, side, wp[f'{side}Hand'] + env, wr[f'{side}Hand'], wp[f'{side}ForeArm']))
        report[side] = round(worst * 1000, 1)
    return Q, report


# ---------------------------------------------------------------- hand vs hand (v3 review: "hand goes through the other hand")
HAND_R = {'palm': 0.013, 'finger': 0.0085, 'thumb': 0.0095}


def hand_capsules(rig, Q, n, side):
    """Capsules (A (N, 3), B (N, 3), radius) approximating one hand: four palm rays + every finger / thumb bone."""
    pre = f'{side}Hand'
    names = [pre] + [f'{pre}{f}{j}' for f in FINGERS + ('Thumb',) for j in (1, 2, 3, 4)]
    names = [x for x in names if x in rig.index]
    _, wp = fk(rig, Q, n, names)
    caps = []
    for f in FINGERS:
        caps.append((wp[pre], wp[f'{pre}{f}1'], HAND_R['palm']))
        for j in (1, 2, 3):
            caps.append((wp[f'{pre}{f}{j}'], wp[f'{pre}{f}{j + 1}'], HAND_R['finger']))
    for j in (1, 2, 3):
        caps.append((wp[f'{pre}Thumb{j}'], wp[f'{pre}Thumb{j + 1}'], HAND_R['thumb']))
    return caps


def _seg_closest(p1, q1, p2, q2):
    """Closest points between segments p1-q1 and p2-q2 (rows). Returns (c1, c2)."""
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a = np.sum(d1 * d1, 1); e = np.sum(d2 * d2, 1); f = np.sum(d2 * r, 1)
    c = np.sum(d1 * r, 1); b = np.sum(d1 * d2, 1)
    den = np.maximum(a * e - b * b, 1e-12)
    sN = np.clip((b * f - c * e) / den, 0, 1)
    t = (b * sN + f) / np.maximum(e, 1e-12)
    t2 = np.clip(t, 0, 1)
    sN = np.where(t != t2, np.clip((b * t2 - c) / np.maximum(a, 1e-12), 0, 1), sN)
    return p1 + d1 * sN[:, None], p2 + d2 * t2[:, None]


def hands_overlap(rig, Q, n):
    """Per frame: (depth m, unit push for the right hand (N, 3)) of the deepest right/left capsule overlap."""
    cr, cl = hand_capsules(rig, Q, n, 'Right'), hand_capsules(rig, Q, n, 'Left')
    depth = np.zeros(n)
    push = np.zeros((n, 3))
    wr, wp = fk(rig, Q, n, ['RightHand', 'LeftHand'])
    for a1, b1, r1 in cr:
        for a2, b2, r2 in cl:
            c1, c2 = _seg_closest(a1, b1, a2, b2)
            d = c1 - c2
            dist = np.linalg.norm(d, axis=1)
            pen = r1 + r2 - dist
            hit = pen > depth
            if not hit.any():
                continue
            # direction: from the left contact to the right one; when the axes cross (dist ~0) use the side of the
            # left palm the right wrist is on
            nl = wr['LeftHand'].apply([0, 0, 1])
            side = np.sign(np.sum((wp['RightHand'] - wp['LeftHand']) * nl, 1, keepdims=True)) + 1e-9
            u = np.where(dist[:, None] > 2e-3, d / np.maximum(dist[:, None], 1e-9), nl * side)
            depth = np.where(hit, pen, depth)
            push = np.where(hit[:, None], u, push)
    return depth, push


def resolve_hands(rig, Q, rounds=10, share_right=0.7):
    """Move the hands apart (arm IK, hand orientations kept) wherever their surfaces overlap; the right (moving,
    dominant) hand takes most of the move so a base hand stays put. Contacts end touching, not inside."""
    n = len(next(iter(Q.values())))
    Q = dict(Q)
    worst = 0.0
    for _ in range(rounds):
        depth, u = hands_overlap(rig, Q, n)
        worst = max(worst, float(depth.max()))
        if depth.max() < 0.0015:
            break
        mv = u * (depth * 1.5 + 0.0015)[:, None] * (depth > 0)[:, None]
        env = _envelope(mv)
        for side, sgn, w in (('Right', 1.0, share_right), ('Left', -1.0, 1 - share_right)):
            wr, wp = fk(rig, Q, n, [f'{side}Hand', f'{side}ForeArm'])
            Q.update(arm_ik(rig, Q, side, wp[f'{side}Hand'] + sgn * w * env, wr[f'{side}Hand'], wp[f'{side}ForeArm']))
    depth, _ = hands_overlap(rig, Q, n)
    return Q, {'worstMm': round(worst * 1000, 1), 'leftMm': round(float(depth.max()) * 1000, 1)}


def _hermite_pos(p0, p1, v1, T, n):
    u = np.linspace(0, 1, n)[:, None]
    return (2*u**3 - 3*u**2 + 1) * p0 + (-2*u**3 + 3*u**2) * p1 + (u**3 - u**2) * v1 * T


def cartesian_transitions(rig, Q, n_in, n_out, t_in, t_out, fps=FPS, bow=0.07):
    """Re-solve the arms on the rest -> sign and sign -> rest transitions so the hand travels a short forward
    path (no sideways swing that joint-space blending produces), joining the sign at its own speed."""
    m = len(next(iter(Q.values())))
    Q = dict(Q)
    rest = {b: np.tile(rig.base_r[rig.index[b]], (1, 1)) for b in Q}
    for side in ('Right', 'Left'):
        h, f = f'{side}Hand', f'{side}ForeArm'
        rr, rp = fk(rig, rest, 1, [h, f])
        wr, wp = fk(rig, Q, m, [h, f])
        for seg in ('in', 'out'):
            if seg == 'in':
                k, k2, cnt, T = n_in - 1, min(n_in, m - 1), n_in, t_in
            else:
                k, k2, cnt, T = m - n_out, max(m - n_out - 1, 0), n_out, t_out
            if cnt < 3 or np.linalg.norm(wp[h][k] - rp[h][0]) < 0.05:
                continue
            v = (wp[h][k] - wp[h][k2]) * fps * (1 if seg == 'in' else -1)
            ve = (wp[f][k] - wp[f][k2]) * fps * (1 if seg == 'in' else -1)
            # 'in' runs rest -> sign; 'out' is built the same way (rest -> sign with the reversed velocity) then flipped
            P = _hermite_pos(rp[h][0], wp[h][k], v if seg == 'in' else -v, T, cnt)
            E = _hermite_pos(rp[f][0], wp[f][k], ve if seg == 'in' else -ve, T, cnt)
            u = np.linspace(0, 1, cnt)
            P[:, 2] += bow * np.sin(np.pi * u) * np.clip(np.linalg.norm(wp[h][k] - rp[h][0]) / 0.4, 0, 1)
            wv = (wr[h][k].inv() * wr[h][k2]).as_rotvec() * fps * (1 if seg == 'in' else -1)
            Hq = _hermite(np.tile(rr[h][0].as_quat(), (cnt, 1)), np.tile(wr[h][k].as_quat(), (cnt, 1)),
                          wv if seg == 'in' else -wv, T, cnt)
            if seg == 'out':
                P, E, Hq = P[::-1], E[::-1], Hq[::-1]
                idx = np.arange(m - cnt, m)
            else:
                idx = np.arange(0, cnt)
            # elbows travel down and out while the hand rises / lowers: bias the guide so it never lines up with the
            # shoulder-wrist line (that made the elbow solution flip on the way down from the face)
            out_dir = np.array([-1.0 if side == 'Right' else 1.0, 0, 0])
            bump = np.sin(np.pi * u)[:, None]
            E = E + bump * (np.array([0, -0.12, -0.04]) + out_dir * 0.08)
            sub = {b: q[idx] for b, q in Q.items()}
            res = arm_ik(rig, sub, side, P, R.from_quat(Hq), E)
            # the hand itself turns relative to the forearm (sign wrist -> rest wrist), never through a world-space
            # path that bends the wrist past its limits on the way
            hl_k, hl_k2 = Q[h][k], Q[h][k2]
            lv = (R.from_quat(hl_k).inv() * R.from_quat(hl_k2)).as_rotvec() * fps * (1 if seg == 'in' else -1)
            Hl = _hermite(np.tile(rig.base_r[rig.index[h]], (cnt, 1)), np.tile(hl_k, (cnt, 1)),
                          lv if seg == 'in' else -lv, T, cnt)
            res[h] = _qalign(Hl[::-1] if seg == 'out' else Hl)
            for b, q in res.items():
                Q[b] = Q[b].copy()
                Q[b][idx] = q
    return {b: _qalign(q) for b, q in Q.items()}


def anchor_fix(rig, Q, anchors, rounds=3):
    """Move each wrist (arm IK, hand orientation kept) so the authored contact point (fingertip / palm / wrist)
    is where the sign puts it, after the wrist limits may have turned the hand. anchors: {side: [(frame, bone,
    target)]}."""
    n = len(next(iter(Q.values())))
    Q = dict(Q)
    worst = {}
    for side, rows in anchors.items():
        if not rows:
            continue
        for _ in range(rounds):
            names = sorted({b for _, b, _ in rows} | {f'{side}Hand', f'{side}ForeArm'})
            wr, wp = fk(rig, Q, n, names)
            err = np.zeros((n, 3))
            for k, b, tgt in rows:
                err[k] = tgt - wp[b][k]
            worst[side] = round(float(np.linalg.norm(err, axis=1).max()) * 1000, 1)
            if worst[side] < 2:
                break
            err = lowpass(err, 6.0) if n >= 10 else err
            Q.update(arm_ik(rig, Q, side, wp[f'{side}Hand'] + err, wr[f'{side}Hand'], wp[f'{side}ForeArm']))
            Q[f'{side}Hand'], Q[f'{side}ForeArm'] = wrist_limits(Q[f'{side}Hand'], Q[f'{side}ForeArm'], rig, side)
    return Q, worst


def finish_authored(rig, mesh, frames, fc=6.0, anchors=None):
    """Authored keyframes -> the same finishing as the captured clips (natural elbow, wrist limits, hinge fingers,
    body collision) plus the rest transitions. frames: [(t, pose)] at FPS."""
    names = sorted({b for _, p in frames for b in p if b not in ('Armature', 'Wolf3D_Avatar')})
    Q = {b: _qalign(np.array([qnorm(p.get(b, rig.base_r[rig.index[b]])) for _, p in frames])) for b in names}
    if ARM_CLEARANCE:
        use_torso(rig, mesh)
    Q = smooth_pose(rig, Q, fc_body=fc, fc_arm=fc, fc_hand=fc, fc_fingers=fc + 2)
    miss = {}
    if anchors:
        Q, miss = anchor_fix(rig, Q, anchors)
    times = np.array([t for t, _ in frames])
    t, Q, _, info = retime(rig, times, Q, None, bounds=(0, 0))
    info['anchorMissMm'] = miss
    Q, info['pushedOutMm'] = resolve_body(rig, Q, mesh)
    Q, info['handsApartMm'] = resolve_hands(rig, Q)
    Q, again = resolve_body(rig, Q, mesh)  # the hands' push may have moved a hand into the body
    info['pushedOutMm'] = {s: max(info['pushedOutMm'][s], again[s]) for s in again}
    if ARM_CLEARANCE:  # the hand passes may have pulled an elbow back in
        Q, info['armClearMm'] = clear_arms(rig, Q)
    for side in ('Right', 'Left'):
        Q[f'{side}Hand'], Q[f'{side}ForeArm'] = wrist_limits(Q[f'{side}Hand'], Q[f'{side}ForeArm'], rig, side)
    Q = final_smooth(Q)
    info['durationS'] = round(float(t[-1]), 3)
    return t, Q, info

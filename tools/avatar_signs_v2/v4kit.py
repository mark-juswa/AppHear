"""Authoring helpers for vocabulary v4.

feasible(h): a right-hand contact key (tip on the body) keeps its contact point but turns to the nearest orientation
the forearm can follow -- the same elbow circle, wrist limits and elbow costs as cleanup.natural_elbow. Without it a
key like FINE (thumb on the chest, palm left) asks for a 30+ deg radial bend from every elbow; the finishing pass then
flattens the hand and swings the elbow out (round-2 lesson: author keys the forearm can follow).
"""
import numpy as np
from scipy.spatial.transform import Rotation as R

import letters as LT
import signkit as K
from rig import frame_q
from signkit import H

FIST = LT.FIST
# extra handshapes for v4: 10 = fist with the thumb straight up (A with the thumb extended); 4 = B with the fingers
# spread and the thumb across the palm
K._SH['10'] = ({'Index': FIST, 'Middle': FIST, 'Ring': FIST, 'Pinky': FIST}, (0.085, 0.075, 0.010))
K._SH['4'] = ({'Index': (2, 3, 2, 12), 'Middle': (2, 3, 2, 0), 'Ring': (2, 3, 2, -10), 'Pinky': (3, 4, 2, -20)},
              (-0.006, 0.080, 0.032))

_KIT = None


def kit():
    global _KIT
    if _KIT is None:
        import words as WV
        w = WV.Words()
        _KIT = w.kit
        _KIT._mesh = w.mesh
    return _KIT


def _grid(max_deg=60, step=10):
    a = np.radians(np.arange(-max_deg, max_deg + 1, step))
    g = np.stack(np.meshgrid(a, a, a, indexing='ij'), -1).reshape(-1, 3)
    return g[np.linalg.norm(g, axis=1) <= np.radians(max_deg) + 1e-9]


GRID = _grid()


def elbow_cost(k, side, wrist, hand_w):
    """(elbow penalty, wrist ellipse ratio, elbow) of the elbow natural_elbow would pick (plus a wing term); the best elbow on the reachable circle (cleanup.natural_elbow terms +
    a penalty for an elbow winged out to the side)."""
    import cleanup as C
    rig = k.rig
    S = k.shoulder[side]
    l1, l2 = k.l1[side], k.l2[side]
    d = wrist - S
    L = min(np.linalg.norm(d), (l1 + l2) * 0.999)
    u = d / np.linalg.norm(d)
    ca = (l1 ** 2 - l2 ** 2 + L ** 2) / (2 * L)
    hh = np.sqrt(max(l1 ** 2 - ca ** 2, 0))
    C0 = S + u * ca
    down = np.array([0, -1.0, 0]) - np.dot([0, -1.0, 0], u) * u
    u1 = down / np.linalg.norm(down)
    u2 = np.cross(u, u1)
    phis = np.radians(np.arange(-180, 180, 5.0))
    E = C0 + hh * (np.cos(phis)[:, None] * u1 + np.sin(phis)[:, None] * u2)
    fd = wrist - E
    fd /= np.linalg.norm(fd, axis=1, keepdims=True)
    rest = rig.rest_r[rig.index[f'{side}Hand']]
    a0 = R.from_quat(rest).inv().apply([0, 1, 0])
    ah = hand_w.inv().apply(fd)
    WL = C._wl()
    mirror = 1 if side == 'Right' else -1
    flex = -np.degrees(np.arctan2(ah[:, 2], ah[:, 1]) - np.arctan2(a0[2], a0[1]))
    dev = np.degrees(np.arctan2(ah[:, 0], ah[:, 1]) - np.arctan2(a0[0], a0[1]))
    radial = -dev * mirror
    ex = np.where(flex >= 0, flex / WL['flex'], -flex / WL['ext'])
    ez = np.where(radial >= 0, radial / WL['radial'], -radial / WL['ulnar'])
    kk = np.sqrt(ex ** 2 + ez ** 2)
    cost = np.maximum(kk - 0.35, 0) * 40 + np.maximum(kk - 1, 0) * 200
    cost += np.maximum(E[:, 1] - (S[1] - 0.14), 0) * 5900
    cost += np.maximum(mirror * E[:, 0] + 0.10, 0) * 300
    cost += np.maximum(S[2] - 0.12 - E[:, 2], 0) * 300
    pen = np.maximum(E[:, 1] - (S[1] - 0.14), 0) * 5900
    pen += np.maximum(mirror * E[:, 0] + 0.10, 0) * 300
    pen += np.maximum(S[2] - 0.12 - E[:, 2], 0) * 300
    pen += np.maximum(-mirror * (E[:, 0] - S[0]) - 0.10, 0) * 400   # elbow winged out past the shoulder
    i = int(np.argmin(cost + np.maximum(-mirror * (E[:, 0] - S[0]) - 0.10, 0) * 400))
    return float(pen[i]), float(kk[i]), E[i]


_CLOUD = {}


def body_cloud(k):
    """Torso / neck / head surface points (world, the kit's neutral pose), as cleanup.body_model."""
    if 'pts' not in _CLOUD:
        import cleanup as C
        from rig import qrot
        model = C.body_model(k.rig, k._mesh)
        wr, wp = k.rig.world(k.author.neutral)
        _CLOUD['pts'] = np.concatenate([np.array([qrot(wr[k.rig.index[b]], v) for v in loc]) + wp[k.rig.index[b]]
                                        for b, loc in model])
    return _CLOUD['pts']


def penetration(k, h, side, wrist, q):
    """Deepest hand point (m) inside the body surface for this key (hand points from the key's handshape)."""
    import cleanup as C
    cloud = body_cloud(k)
    pts, _ = k.author.hand[side].local_points(k.shape(h.shape, side))
    worst = 0.0
    for short in C.HAND_PTS:
        nm = f'{side}{short}'
        if nm not in pts:
            continue
        P = wrist + q.apply(pts[nm])
        sl = cloud[np.abs(cloud[:, 1] - P[1]) < 0.015]
        mv = C._hull_push(sl[:, [0, 2]], P[[0, 2]], C.MARGIN.get(short, 0.006))
        if mv is not None:
            worst = max(worst, float(np.linalg.norm(mv)))
    return worst


def feasible(h, side='Right', max_deg=60, weight=1.0, report=False):
    """Copy of contact key h (with a tip) turned to the nearest orientation (<= max_deg) whose wrist stays inside
    ~0.8 of the wrist limits from a natural elbow. The tip stays exactly where h puts it."""
    k = kit()
    q0 = R.from_quat(frame_q(np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), h.f, h.p))
    cands = []
    for rv in GRID if max_deg >= 60 else GRID[np.linalg.norm(GRID, axis=1) <= np.radians(max_deg) + 1e-9]:
        q = R.from_rotvec(rv) * q0
        f, p = q.apply([0, 1.0, 0]), q.apply([0, 0, 1.0])
        cand = H(h.shape, h.at, f, p, h.tip)
        wrist = np.asarray(h.at) - k.tip_offset(cand, side)
        pen, kk, E = elbow_cost(k, side, wrist, q)
        score = pen + np.degrees(np.linalg.norm(rv)) * weight + max(kk - 0.85, 0) * 400
        cands.append((score, f, p, kk, np.degrees(np.linalg.norm(rv)), E, wrist, q))
    # the best few by wrist / elbow, then the body: a hand pushed out of the face moves its contact
    cands.sort(key=lambda c: c[0])
    best = min(cands[:25], key=lambda c: c[0] + penetration(k, h, side, c[6], c[7]) * 1000 * 4)
    depth = penetration(k, h, side, best[6], best[7])
    _, f, p, kk, turn, E = best[:6]
    o = H(h.shape, h.at, f, p, h.tip)
    o.fixed = getattr(h, 'fixed', False)
    if report:
        print(f'feasible: turned {turn:.0f} deg, wrist ratio {kk:.2f}, elbow {np.round(E, 2)}, into body {depth * 1000:.0f} mm')
    return o


def feasible_left(h, **kw):
    """feasible() for a left-hand key: mirrored to the right hand, solved, mirrored back."""
    m = np.array([-1.0, 1, 1])
    r = feasible(H(h.shape, np.asarray(h.at) * m, np.asarray(h.f) * m, np.asarray(h.p) * m, h.tip), **kw)
    o = H(h.shape, h.at, np.asarray(r.f) * m, np.asarray(r.p) * m, h.tip)
    o.fixed = getattr(h, 'fixed', False)
    return o

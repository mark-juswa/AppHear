"""Small sign-authoring kit for word signs on the resident avatar (v3, 2026-11-27).

A sign is a list of keys. Each key gives, per hand, a handshape, where the wrist (or a fingertip) is, where the
fingers point and where the palm faces -- all in WORLD coordinates (the avatar faces +Z, its right side is -X;
metres). Between keys the hands ease (smoothstep) in position, slerp in orientation and blend handshape. Frames
are then run through the same clean-up as the captured clips (cleanup.smooth_pose: natural elbow, wrist limits,
hinge fingers, smoothing; body collision) and get the rest -> sign -> rest transitions.

    S = Sign('table')
    S.key(0.00, R=H('B', at=(-0.02, 1.20, 0.27), f=LEFT, p=DOWN), L=H('B', at=(0.17, 1.17, 0.27), f=RIGHT, p=DOWN))
    S.key(0.25, ...)  # ...
"""
import numpy as np

from rig import frame_q, qrot, qslerp, qmul, qaxis, qinv
from clips import Author, blend, hand_joints
import letters as LT

# ---------------------------------------------------------------- directions (world)
UP, DOWN = (0, 1, 0), (0, -1, 0)
FWD, BACK = (0, 0, 1), (0, 0, -1)
LEFT, RIGHT = (1, 0, 0), (-1, 0, 0)   # the signer's left / right
IN = BACK                              # palm toward the signer


def v(*a):
    a = np.asarray(a, float)
    return a / np.linalg.norm(a)


def mix(*pairs):
    """mix((UP, 1), (FWD, 0.3)) -> normalised weighted sum."""
    return v(*np.sum([np.asarray(d, float) * w for d, w in pairs], axis=0))


# ---------------------------------------------------------------- body landmarks (rest pose, world)
LOC = {
    'forehead': (0.0, 1.675, 0.135), 'eyes': (0.0, 1.612, 0.15), 'nose': (0.0, 1.582, 0.172),
    'mouth': (0.0, 1.535, 0.160), 'chin': (0.0, 1.492, 0.138), 'cheek': (-0.058, 1.565, 0.122),
    'cheekL': (0.058, 1.565, 0.122), 'temple': (-0.072, 1.645, 0.080), 'ear': (-0.082, 1.600, 0.020),
    'neck': (0.0, 1.455, 0.075), 'chest': (0.0, 1.365, 0.150), 'chestR': (-0.085, 1.375, 0.140),
    'chestL': (0.085, 1.375, 0.140), 'stomach': (0.0, 1.175, 0.130), 'shoulderR': (-0.150, 1.425, 0.040),
    'shoulderL': (0.150, 1.425, 0.040),
    'space': (-0.10, 1.25, 0.33),      # neutral space in front of the right side of the chest
    'spaceL': (0.10, 1.25, 0.33),
    'spell': tuple(LT.WRIST),
}


def P(name, dx=0.0, dy=0.0, dz=0.0):
    return tuple(np.add(LOC[name], (dx, dy, dz)))


# ---------------------------------------------------------------- handshapes
FIST = LT.FIST
STRAIGHT = (2, 3, 2)
_SH = {
    '5': ({'Index': (2, 3, 2, 12), 'Middle': (2, 3, 2, 0), 'Ring': (2, 3, 2, -10), 'Pinky': (3, 4, 2, -20)},
          (0.095, 0.070, 0.030)),
    'flat': ({'Index': (2, 3, 2, 0), 'Middle': (2, 3, 2, 0), 'Ring': (2, 3, 2, 0), 'Pinky': (3, 4, 2, 0)},
             (0.040, 0.118, 0.012)),     # B with the thumb straight alongside the index (v3 review: 0.085 folded it)
    'bentB': ({'Index': (72, 6, 4, 0), 'Middle': (72, 6, 4, 0), 'Ring': (72, 6, 4, 0), 'Pinky': (72, 6, 4, 0)},
              (0.047, 0.112, 0.018)),   # thumb alongside, softly bent (v3 review: was folded back)
    # flat O: fingers bent mostly at the knuckles, thumb pad on the finger pads (v3 review: the first build's fingers
    # curled 92 deg and the thumb missed them by 36 mm, so it read as a dangling claw). Fingertips point ~along the
    # palm normal: aim the PALM where the fingertips should go.
    'flatO': ({'Index': (75, 35, 21, 4), 'Middle': (75, 35, 21, 0), 'Ring': (77, 35, 21, -4), 'Pinky': (79, 35, 21, -8)},
              lambda p: (p[LT.R + 'Index4'] + p[LT.R + 'Middle4']) / 2 + np.array([0.004, -0.004, 0.010])),
    'claw': ({'Index': (18, 70, 48, 12), 'Middle': (18, 70, 48, 0), 'Ring': (18, 70, 48, -10),
              'Pinky': (18, 70, 48, -18)}, (0.085, 0.080, 0.050)),
    '1': ({'Index': (0, 2, 1), 'Middle': FIST, 'Ring': FIST, 'Pinky': FIST}, LT.at(LT.R + 'Middle3', (0.010, 0.012, 0.022))),
    'bent1': ({'Index': (55, 10, 6), 'Middle': FIST, 'Ring': FIST, 'Pinky': FIST}, LT.at(LT.R + 'Middle3', (0.010, 0.012, 0.022))),
    '3': ({'Index': (0, 2, 1, 10), 'Middle': (0, 2, 1, -9), 'Ring': FIST, 'Pinky': FIST}, (0.090, 0.070, 0.025)),
    'open8': ({'Index': (2, 3, 2, 12), 'Middle': (38, 10, 6, 0), 'Ring': (2, 3, 2, -10), 'Pinky': (3, 4, 2, -20)},
              (0.095, 0.070, 0.030)),
    '8': ({'Index': (2, 3, 2, 12), 'Middle': (48, 62, 36, 0), 'Ring': (2, 3, 2, -10), 'Pinky': (3, 4, 2, -20)},
          LT.at(LT.R + 'Middle4', (0.004, -0.002, 0.008))),
    'babyO': ({'Index': (44, 62, 34), 'Middle': FIST, 'Ring': FIST, 'Pinky': FIST},
              LT.at(LT.R + 'Index4', (0.004, -0.002, 0.008))),
    'ILY': ({'Index': (0, 2, 1, 6), 'Middle': FIST, 'Ring': FIST, 'Pinky': (0, 2, 1, -14)}, (0.100, 0.066, 0.024)),
    'bentL': ({'Index': (35, 75, 45, 2), 'Middle': FIST, 'Ring': FIST, 'Pinky': FIST}, (0.104, 0.062, 0.022)),
    'bentV': ({'Index': (30, 85, 55, 10), 'Middle': (30, 85, 55, -9), 'Ring': FIST, 'Pinky': FIST},
              LT.at(LT.R + 'Ring3', (0.006, 0.006, 0.020))),
    'curved': ({'Index': (22, 30, 18, 6), 'Middle': (22, 30, 18, 0), 'Ring': (24, 30, 18, -6), 'Pinky': (26, 30, 18, -10)},
               (0.075, 0.075, 0.035)),                                  # relaxed open hand, fingers softly bent
    'relaxed': ({'Index': (14, 18, 10, 4), 'Middle': (16, 20, 12, 0), 'Ring': (18, 22, 12, -4), 'Pinky': (20, 24, 14, -8)},
                (0.060, 0.070, 0.040)),
}


class H:
    """One hand at one key. `at` = wrist position, or the position of `tip` (e.g. 'Index4', 'Middle4',
    'Thumb4', 'Middle1' = palm) when given. f = finger direction, p = palm direction (world)."""

    def __init__(self, shape, at, f, p, tip=None):
        self.shape, self.at, self.f, self.p, self.tip = shape, np.asarray(at, float), v(*f), v(*p), tip
        # make p orthogonal to f
        q = self.p - np.dot(self.p, self.f) * self.f
        assert np.linalg.norm(q) > 0.2, f'palm direction ~parallel to the fingers ({shape} at {at})'
        self.p = v(*q)


def fixed(h):
    """Mark a key as placed on purpose: no comfort shift."""
    h.fixed = True
    return h


class Sign:
    def __init__(self, name, brows=None):
        self.name, self.keys, self.brows = name, [], brows

    def key(self, t, R=None, L=None, ease=True, head=(0, 0, 0)):
        """head = (nod +down, turn +to the signer's left, tilt +to the signer's right) degrees."""
        self.keys.append((float(t), R, L, ease, tuple(head)))
        return self

    @property
    def duration(self):
        return self.keys[-1][0]


class Kit:
    MAX_COMFORT_M = 0.10
    COMFORT_SHARE = 0.55

    def __init__(self, rig, comfort=True):
        self.rig = rig
        self.author = Author(rig)
        self.cache = {}
        self.comfort = comfort
        wr, wp = rig.world(self.author.neutral)
        i = rig.index
        self.shoulder = {s: np.asarray(wp[i[f'{s}Arm']]) for s in ('Right', 'Left')}
        self.l1 = {s: float(np.linalg.norm(rig.base_t[i[f'{s}ForeArm']])) for s in ('Right', 'Left')}
        self.l2 = {s: float(np.linalg.norm(rig.base_t[i[f'{s}Hand']])) for s in ('Right', 'Left')}
        self.rest_y = {s: qrot(qinv(rig.rest_r[i[f'{s}Hand']]), [0, 1.0, 0]) for s in ('Right', 'Left')}

    def comfort_shift(self, side, w, q):
        """v3 review ("wrist looks fractured"): many keys put the wrist where no elbow lets the forearm follow the
        hand, so the wrist had to bend 50-90 deg. The world move (<= MAX_COMFORT_M) that puts the wrist where the
        forearm can point along the hand (straight wrist) with the upper arm still reaching the elbow."""
        d = np.asarray(qrot(q, self.rest_y[side]))  # forearm direction for a straight wrist
        S, l1, l2 = self.shoulder[side], self.l1[side], self.l2[side]
        v = w - l2 * d - S                           # where the elbow would have to be, from the shoulder
        e = v / max(np.linalg.norm(v), 1e-9)
        e[1] = min(e[1], -0.6)                       # upper arm hangs >= ~37 deg below horizontal (no raised wing)
        e = e / np.linalg.norm(e)
        shift = (S + l1 * e + l2 * d - w) * self.COMFORT_SHARE  # half-way: a softly bent wrist is natural
        shift[1] = max(shift[1], -0.03)  # never drop the hands toward the hips (fingers-down signs)
        n = np.linalg.norm(shift)
        return shift * min(1.0, self.MAX_COMFORT_M / max(n, 1e-9))

    def shape(self, name, side):
        if (name, side) not in self.cache:
            if name in _SH:
                spec, thumb = _SH[name]
            else:
                l = LT.LETTERS[name]
                spec, thumb = l['f'], l['thumb']
            self.cache[(name, side)] = self.author.handshape(spec, thumb, side=side, key=f'{name}')
        return self.cache[(name, side)]

    def tip_offset(self, h, side):
        """World offset wrist -> named point of the hand for this key's shape and orientation."""
        if not h.tip:
            return np.zeros(3)
        hand = self.author.hand[side]
        pts, _ = hand.local_points(self.shape(h.shape, side))
        q = frame_q(np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), h.f, h.p)
        return qrot(q, pts[f'{side}Hand{h.tip}'])

    def frames(self, sign, fps=30):
        """[(t, pose)] at fps for the sign's keys (no rest transitions). self.anchors is set to
        {side: (bone, (N, 3) world target)}: the point each hand must reach (its tip, else the wrist)."""
        rig, A = self.rig, self.author
        neutral = A.neutral
        out = []
        anchors = {'Right': [], 'Left': []}
        keys = sign.keys
        n = int(round(sign.duration * fps)) + 1
        # per-key comfort shift (contact keys: none; hands working together: one shared move)
        kshift = []
        for kk in keys:
            sh = {}
            for si, side in ((1, 'Right'), (2, 'Left')):
                h = kk[si]
                if h is None:
                    continue
                qk = frame_q(np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), h.f, h.p)
                fixed = bool(h.tip) or getattr(h, 'fixed', False) or not self.comfort
                move = np.zeros(3) if not self.comfort else self.comfort_shift(side, h.at - self.tip_offset(h, side), qk)
                sh[side] = (move, fixed)
            if len(sh) == 2 and np.linalg.norm(kk[1].at - kk[2].at) < 0.25 and self.comfort:
                # hands working together move as one (keeps their relation). A tip touching the OTHER hand is a
                # hand-hand contact: still free to move together; a tip on the body pins both.
                def on_body(si):
                    h, o = kk[si], kk[3 - si]
                    return bool(h.tip) and np.linalg.norm(h.at - o.at) > 0.10 and getattr(h, 'fixed', True)
                pinned = on_body(1) or on_body(2) or getattr(kk[1], 'fixed', False) or getattr(kk[2], 'fixed', False)
                together = np.zeros(3) if pinned else (sh['Right'][0] + sh['Left'][0]) / 2
                sh = {sd: (together, False) for sd in sh}
            else:
                sh = {sd: (np.zeros(3) if fx else mv, fx) for sd, (mv, fx) in sh.items()}
            kshift.append({sd: v for sd, (v, _) in sh.items()})

        def last_key(j, si):
            return next((i for i in range(j, -1, -1) if keys[i][si] is not None), None)

        m = np.array([-1.0, 1, 1])
        for k in range(n):
            t = k / fps
            j = max(i for i, kk in enumerate(keys) if kk[0] <= t + 1e-9)
            j2 = min(j + 1, len(keys) - 1)
            t0, t1 = keys[j][0], keys[j2][0]
            u = 0.0 if j2 == j else (t - t0) / (t1 - t0)
            if keys[j2][3]:
                u = u * u * (3 - 2 * u)
            pose = dict(neutral)
            hd = np.add(np.multiply(keys[j][4], 1 - u), np.multiply(keys[j2][4], u))
            if np.any(np.abs(hd) > 0.01):
                hq = qmul(qmul(qaxis([0, 1, 0], hd[1]), qaxis([1, 0, 0], hd[0])), qaxis([0, 0, 1], -hd[2]))
                half = qslerp(np.array([0, 0, 0, 1.0]), hq, 0.4)
                pose['Neck'] = qmul(neutral['Neck'], half)
                pose['Head'] = qmul(neutral['Head'], qslerp(np.array([0, 0, 0, 1.0]), hq, 0.6))
            hands = {}
            for si, side in ((1, 'Right'), (2, 'Left')):
                a, b = keys[j][si], keys[j2][si]
                ja, jb = j, j2
                if a is None and b is None:
                    # a hand that stops being used holds its last place (the clip's end returns it to rest)
                    ja = jb = last_key(j, si)
                    a = b = keys[ja][si] if ja is not None else None
                if a is None and b is None:
                    continue
                if a is None:
                    a, ja = b, jb
                if b is None:
                    b, jb = a, ja
                sa, sb = self.shape(a.shape, side), self.shape(b.shape, side)
                pose.update(blend(sa, sb, u) if a.shape != b.shape else sa)
                wa = a.at - self.tip_offset(a, side)
                wb = b.at - self.tip_offset(b, side)
                w = wa + (wb - wa) * u
                qa = frame_q(np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), a.f, a.p)
                qb = frame_q(np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), b.f, b.p)
                q = qslerp(qa, qb, u)
                tip = (a.tip if u < 0.5 else b.tip) or ''
                target = a.at + (b.at - a.at) * u
                sa_, sb_ = kshift[ja].get(side, np.zeros(3)), kshift[jb].get(side, np.zeros(3))
                shift = sa_ + (sb_ - sa_) * u
                hands[side] = (w, q, tip, target, shift)
            for side, (w, q, tip, target, shift) in hands.items():
                w = w + shift
                f, p = qrot(q, [0, 1.0, 0]), qrot(q, [0, 0, 1.0])
                mm = m if side == 'Left' else np.ones(3)
                pose = A.arm[side].solve(pose, w * mm, f * mm, p * mm)
                anchors[side].append((k, f'{side}Hand{tip}', target + shift))
            out.append((t, pose))
        self.anchors = anchors
        return out

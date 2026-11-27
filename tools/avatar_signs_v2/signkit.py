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

from rig import frame_q, qrot, qslerp, qmul, qaxis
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
             (0.040, 0.085, 0.012)),                                    # B with the thumb alongside
    'bentB': ({'Index': (72, 6, 4, 0), 'Middle': (72, 6, 4, 0), 'Ring': (72, 6, 4, 0), 'Pinky': (72, 6, 4, 0)},
              (0.040, 0.075, 0.020)),
    'flatO': ({'Index': (50, 26, 16), 'Middle': (50, 26, 16), 'Ring': (52, 26, 16), 'Pinky': (54, 26, 16)},
              LT.mid(LT.R + 'Index4', LT.R + 'Middle4')),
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
    def __init__(self, rig):
        self.rig = rig
        self.author = Author(rig)
        self.cache = {}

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
            for si, side in ((1, 'Right'), (2, 'Left')):
                a, b = keys[j][si], keys[j2][si]
                if a is None and b is None:
                    # a hand that stops being used holds its last place (the clip's end returns it to rest)
                    a = next((kk[si] for kk in reversed(keys[:j + 1]) if kk[si] is not None), None)
                    b = a
                if a is None and b is None:
                    continue
                a = a or b
                b = b or a
                sa, sb = self.shape(a.shape, side), self.shape(b.shape, side)
                pose.update(blend(sa, sb, u) if a.shape != b.shape else sa)
                wa = a.at - self.tip_offset(a, side)
                wb = b.at - self.tip_offset(b, side)
                w = wa + (wb - wa) * u
                qa = frame_q(np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), a.f, a.p)
                qb = frame_q(np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), b.f, b.p)
                q = qslerp(qa, qb, u)
                f, p = qrot(q, [0, 1.0, 0]), qrot(q, [0, 0, 1.0])
                mm = m if side == 'Left' else np.ones(3)
                pose = A.arm[side].solve(pose, w * mm, f * mm, p * mm)
                tip = (a.tip if u < 0.5 else b.tip) or ''
                anchors[side].append((k, f'{side}Hand{tip}', a.at + (b.at - a.at) * u))
            out.append((t, pose))
        self.anchors = anchors
        return out

"""Re-authored batch 5 (v3 review, 2026-11-27): captured clips the v3 review still rejected -- the clean-up kept the
captured sign, but the capture itself was not the sign or could not be made natural. Lifeprint descriptions,
right-handed signer (see wordsigns.py for conventions)."""
import numpy as np

import letters as LT
import signkit as K
from signkit import Sign, H, P, mix, fixed, UP, DOWN, FWD, BACK, LEFT, RIGHT
from wordsigns import sign
from signs_b2 import at, palm, LWALL

FIST = LT.FIST
# FEW: the fingers unroll one by one from a palm-up A (thumb sliding across them)
K._SH['few1'] = ({'Index': (8, 10, 6, 6), 'Middle': FIST, 'Ring': FIST, 'Pinky': FIST},
                 LT.at(LT.R + 'Middle3', (0.010, 0.012, 0.022)))
K._SH['few2'] = ({'Index': (6, 8, 5, 8), 'Middle': (8, 10, 6, 0), 'Ring': FIST, 'Pinky': FIST},
                 LT.at(LT.R + 'Ring3', (0.006, 0.006, 0.020)))
K._SH['few3'] = ({'Index': (6, 8, 5, 10), 'Middle': (6, 8, 5, 0), 'Ring': (8, 10, 6, -8), 'Pinky': (60, 80, 50)},
                 LT.at(LT.R + 'Pinky3', (0.006, 0.006, 0.020)))


def mirror(h):
    m = np.array([-1.0, 1, 1])
    o = H(h.shape, np.asarray(h.at) * m, np.asarray(h.f) * m, np.asarray(h.p) * m, h.tip)
    o.fixed = getattr(h, 'fixed', False)
    return o


@sign('baby')
def baby():
    """Arms cradled in front of the waist, right forearm resting on the left, palms up; rock side to side twice.
    v3 review: "needs a remake, arms twisted" (the capture's arms crossed through each other)."""
    S = Sign('baby')
    L = H('flat', (-0.04, 1.14, 0.24), mix((RIGHT, 1), (FWD, 0.25)), UP)
    R = H('flat', (0.07, 1.235, 0.235), mix((LEFT, 1), (FWD, 0.25)), UP)
    t = 0.0
    for k, dx in enumerate((0.0, 0.045, -0.045, 0.045, 0.0)):
        lift = 0.012 * np.sign(dx)
        S.key(t, at(R, x=dx, y=lift), at(L, x=dx, y=-lift))
        t += 0.3 if k else 0.25
    S.key(t, R, L)
    return S


@sign('become')
def become():
    """Flat hands palm to palm, right on top; they turn around each other and swap places (Lifeprint BECOME).
    v3 review: arm twist, poor fingers, hands through each other -- remake."""
    S = Sign('become')
    fR, fL = mix((FWD, 1), (LEFT, 0.3)), mix((FWD, 1), (RIGHT, 0.3))
    y = 1.33
    R0, L0 = H('flat', (-0.035, y + 0.03, 0.27), fR, DOWN), H('flat', (0.035, y - 0.03, 0.27), fL, UP)
    R1, L1 = H('flat', (-0.08, y, 0.28), fR, LEFT), H('flat', (0.08, y, 0.28), fL, RIGHT)
    R2, L2 = H('flat', (-0.035, y - 0.03, 0.27), fR, UP), H('flat', (0.035, y + 0.03, 0.27), fL, DOWN)
    S.key(0, R0, L0).key(0.2, R0, L0).key(0.45, R1, L1).key(0.7, R2, L2).key(1.0, R2, L2)
    return S


@sign('evening')
def evening():
    """Left forearm across the body (palm down) is the horizon; the right bent hand rests its wrist on the left wrist
    and bends down over it twice (the sun going down; like NIGHT). v3 review: "needs both hands"."""
    S = Sign('evening')
    L = H('flat', (-0.01, 1.20, 0.30), mix((RIGHT, 1), (FWD, 0.35)), DOWN)
    up = H('flat', (-0.02, 1.255, 0.29), mix((FWD, 1), (UP, 0.15), (LEFT, 0.2)), mix((DOWN, 1), (BACK, 0.15)))
    dn = H('bentB', (-0.02, 1.245, 0.29), mix((FWD, 1), (DOWN, 0.45), (LEFT, 0.2)), mix((DOWN, 1), (BACK, 0.45)))
    S.key(0, up, L).key(0.2, up, L).key(0.4, dn, L).key(0.58, up, L).key(0.78, dn, L).key(1.1, dn, L)
    return S


# HOSPITAL placement: fingertips on the front of the left shoulder / upper arm. The hanging arm sits beside the chest,
# so the hand reaches across the upper chest with the fingers pointing left (pointing them back at the shoulder needs
# a 115 deg wrist bend). Chosen by a scan of placements against the finished clip (contact error, body push).
HOSP = {'f': mix((LEFT, 1), (BACK, 0.42)), 'p': mix((DOWN, 1), (BACK, 0.2)), 'c': (0.15, 1.40, 0.11)}  # scan: 33 mm mean


@sign('hospital')
def hospital():
    """H (U) fingers draw a cross on the upper left arm: down, then across (Lifeprint HOSPITAL).
    v3 review: "looks like a different sign"."""
    S = Sign('hospital')
    f, p, c = HOSP['f'], HOSP['p'], np.asarray(HOSP['c'])
    top, bot = c + (0, 0.033, 0), c + (0.004, -0.033, 0)
    lft, rgt = c + (-0.022, 0, 0.004), c + (0.022, 0, -0.004)
    k = lambda pos: H('U', pos, f, p, tip='Middle4')
    off = lambda pos: H('U', np.add(pos, (-0.01, 0.0, 0.035)), f, p, tip='Middle4')
    S.key(0, off(top)).key(0.2, k(top)).key(0.5, k(bot)).key(0.65, off(bot)).key(0.8, off(lft)).key(0.92, k(lft))
    S.key(1.2, k(rgt)).key(1.35, off(rgt)).key(1.5, off(rgt))
    return S


@sign('few')
def few():
    """Palm-up A; the thumb slides across as the index, middle and ring fingers unroll one by one (Lifeprint FEW).
    v3 review: hand through the body, poor finger movement."""
    S = Sign('few')
    f, p = mix((FWD, 1), (LEFT, 0.35)), mix((UP, 1), (LEFT, 0.25))
    pos = np.array([-0.12, 1.26, 0.32])
    for t, shape, dz in ((0, 'A', 0), (0.2, 'A', 0), (0.42, 'few1', 0.01), (0.62, 'few2', 0.02), (0.82, 'few3', 0.03),
                         (1.15, 'few3', 0.03)):
        S.key(t, H(shape, pos + (0, 0, dz), f, p))
    return S


@sign('let')
def let_():
    """Flat hands, palms facing each other, fingers down-forward; both swing up to point forward (Lifeprint
    LET / ALLOW). v3 review: finger movement."""
    S = Sign('let')
    lo = H('flat', (-0.10, 1.23, 0.28), mix((DOWN, 1), (FWD, 1.3)), mix((LEFT, 1), (FWD, 0.1)))
    hi = H('flat', (-0.10, 1.25, 0.31), mix((FWD, 1), (UP, 0.45)), LEFT)
    S.key(0, lo, mirror(lo)).key(0.18, lo, mirror(lo)).key(0.55, hi, mirror(hi)).key(0.9, hi, mirror(hi))
    return S


@sign('road')
def road():
    """Flat hands parallel, palms facing each other, move forward together (Lifeprint ROAD / STREET).
    v3 review: handshape / fingers, hand through the body."""
    S = Sign('road')
    a = fixed(H('flat', (-0.10, 1.27, 0.22), FWD, LEFT))
    b = fixed(H('flat', (-0.10, 1.265, 0.38), mix((FWD, 1), (DOWN, 0.05)), LEFT))
    S.key(0, a, mirror(a)).key(0.2, a, mirror(a)).key(0.75, b, mirror(b)).key(1.05, b, mirror(b))
    return S


@sign('store_save', 'SIGN_STORE__TO_SAVE')
def store_save():
    """SAVE / STORE: right V fingertips tap the back of the left S hand twice (Lifeprint SAVE).
    v3 review: movement and handshape."""
    S = Sign('store (save)')
    L = H('S', (0.03, 1.21, 0.29), mix((FWD, 1), (RIGHT, 0.45)), DOWN)
    back = np.asarray(L.at) + np.asarray(L.f) * 0.055 + np.array([0, 0.034, 0])
    f, p = mix((LEFT, 1), (FWD, 0.6), (DOWN, 0.55)), mix((DOWN, 1), (BACK, 0.3))
    on = H('V', back, f, p, tip='Middle4')
    off = H('V', back + (0, 0.045, -0.01), f, p, tip='Middle4')
    S.key(0, off, L).key(0.2, on, L).key(0.38, off, L).key(0.56, on, L).key(0.9, on, L)
    return S


@sign('cold')
def cold():
    """S hands close to the chest, elbows in, trembling quickly side to side (Lifeprint COLD).
    v3 review: "looks like it's going to fight" (fists held out in front)."""
    S = Sign('cold')
    R = fixed(H('S', (-0.11, 1.29, 0.22), mix((UP, 1), (FWD, 0.45), (LEFT, 0.2)), mix((BACK, 0.6), (LEFT, 1))))
    t = 0.0
    S.key(t, R, mirror(R), head=(6, 0, 0))
    t = 0.25
    for k in range(7):
        dx = 0.012 * (1 if k % 2 else -1)
        S.key(t, at(R, x=dx), at(mirror(R), x=dx), head=(6, 0, 0))
        t += 0.09
    S.key(t, R, mirror(R), head=(6, 0, 0)).key(t + 0.25, R, mirror(R), head=(6, 0, 0))
    return S


@sign('house')
def house():
    """Fingertips touch as a roof, the hands slide apart down the roof, then straight down as the walls
    (Lifeprint HOUSE). v3 review: "fix the movement"."""
    S = Sign('house')
    apex = np.array([-0.0, 1.38, 0.27])
    R0 = H('flat', apex, mix((UP, 1), (LEFT, 1.05), (FWD, 0.15)), mix((LEFT, 1), (DOWN, 0.9)), tip='Middle4')
    R1 = fixed(H('flat', (-0.15, 1.25, 0.28), mix((UP, 1), (LEFT, 0.9), (FWD, 0.15)), mix((LEFT, 1), (DOWN, 0.8))))
    R2 = fixed(H('flat', (-0.14, 1.22, 0.29), mix((UP, 1), (FWD, 0.5)), LEFT))
    R3 = fixed(H('flat', (-0.14, 1.12, 0.29), mix((UP, 1), (FWD, 0.6)), LEFT))
    S.key(0, R0, mirror(R0)).key(0.2, R0, mirror(R0)).key(0.45, R1, mirror(R1)).key(0.6, R2, mirror(R2))
    S.key(0.85, R3, mirror(R3)).key(1.15, R3, mirror(R3))
    return S


@sign('family')
def family():
    """F hands, palms forward, thumb-index circles touching; they circle outward and forward until the little-finger
    sides meet, palms toward the signer (Lifeprint FAMILY). v3 review: hand through the body."""
    S = Sign('family')
    R0 = H('F', (-0.035, 1.25, 0.30), mix((UP, 1), (FWD, 0.15)), mix((FWD, 1), (LEFT, 0.15)), tip='Index2')
    R0 = fixed(R0)
    R1 = fixed(H('F', (-0.16, 1.26, 0.36), mix((UP, 1), (FWD, 0.3)), mix((LEFT, 1), (FWD, 0.2))))
    R2 = fixed(H('F', (-0.04, 1.26, 0.42), mix((UP, 1), (FWD, 0.2)), mix((BACK, 1), (LEFT, 0.15))))
    S.key(0, R0, mirror(R0)).key(0.2, R0, mirror(R0)).key(0.55, R1, mirror(R1)).key(0.9, R2, mirror(R2))
    S.key(1.2, R2, mirror(R2))
    return S


@sign('meaning', 'SIGN_MEAN__MEANING_OR_DEFINITION_OF_SOMETHING')
def meaning():
    """MEANING: right V fingertips touch the left palm, twist, touch again (Lifeprint MEAN).
    v3 review: hand through the other hand, handshape, wrist."""
    S = Sign('meaning')
    L = fixed(H('flat', (0.05, 1.20, 0.29), mix((UP, 0.35), (FWD, 1), (RIGHT, 0.3)), RIGHT))
    spot = palm(L, 0.08)
    fa = mix((LEFT, 1), (DOWN, 0.3), (FWD, 0.2))
    a = fixed(H('V', spot, fa, mix((DOWN, 1), (BACK, 0.4)), tip='Middle4'))
    b = fixed(H('V', spot + (0, -0.015, 0.0), fa, mix((BACK, 1), (UP, 0.5)), tip='Middle4'))
    S.key(0, at(a, x=-0.05), L).key(0.22, a, L).key(0.4, at(a, x=-0.04), L).key(0.6, at(b, x=-0.04), L)
    S.key(0.78, b, L).key(1.1, b, L)
    return S

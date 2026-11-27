"""Re-authored batch 3: the v2 question signs the audit flagged (WHAT, WHEN, WHO, WHY, HOW) with WH-question
brows, and the v2 letters G, H, K (wrist bent too far / unclear). Lifeprint descriptions."""
import numpy as np

from signkit import Sign, H, P, mix, UP, DOWN, FWD, BACK, LEFT, RIGHT
from wordsigns import sign
from signs_b2 import at


def q(name):
    return Sign(name, brows='down')


@sign('what', 'SIGN_WHAT_V2')
def what():
    # both open hands, palms up, in front of the body; small side-to-side shake; brows down
    S = q('what')
    R = H('5', (-0.14, 1.20, 0.30), mix((FWD, 1), (LEFT, 0.35), (UP, 0.15)), mix((UP, 1), (LEFT, 0.2)))
    L = H('5', (0.14, 1.20, 0.30), mix((FWD, 1), (RIGHT, 0.35), (UP, 0.15)), mix((UP, 1), (RIGHT, 0.2)))
    t = 0.0
    for k in range(5):
        dx = 0.022 * (1 if k % 2 else -1) if 0 < k < 4 else 0.0
        S.key(t, at(R, x=dx), at(L, x=dx))
        t += 0.17
    S.key(t + 0.25, R, L)
    return S


@sign('when', 'SIGN_WHEN_V2')
def when():
    # left index up (palm right); right index circles once around it and lands on its tip
    S = q('when')
    L = H('1', (0.06, 1.28, 0.29), mix((UP, 1), (FWD, 0.45)), mix((RIGHT, 1), (BACK, 0.3)))
    tipL = np.asarray(L.at) + np.asarray(L.f) * 0.17
    f = mix((FWD, 1), (LEFT, 0.25), (UP, 0.15))
    p = mix((DOWN, 1), (LEFT, 0.4))
    t = 0.0
    for k in range(7):
        a = np.pi * 0.5 + k / 6 * 2 * np.pi
        c = tipL + np.array([-0.055 * np.cos(a), 0.035 + 0.03 * np.sin(a), 0.01])
        S.key(t, H('1', c, f, p, tip='Index4'), L)
        t += 0.13
    S.key(t + 0.05, H('1', tipL + np.array([0, 0.012, 0]), f, p, tip='Index4'), L)
    S.key(t + 0.45, H('1', tipL + np.array([0, 0.012, 0]), f, p, tip='Index4'), L)
    return S


@sign('who', 'SIGN_WHO_V2')
def who():
    # L hand, thumb on the chin, index bends twice; brows down
    S = q('who')
    f, p = mix((UP, 1), (FWD, 0.5), (LEFT, 0.1)), mix((LEFT, 1), (BACK, 0.5))
    up = H('L', P('chin', -0.005, -0.012, 0.012), f, p, tip='Thumb4')
    bent = H('bentL', up.at, f, p, tip='Thumb4')
    seq = [up, bent, up, bent, up, up]
    t = 0.0
    for k in seq:
        S.key(t, k)
        t += 0.18
    return S


@sign('why', 'SIGN_WHY_V2')
def why():
    # fingertips touch the forehead, then the hand pulls forward-down into a Y; brows down
    S = q('why')
    on = H('bentB', P('forehead', -0.03, -0.01, 0.018), mix((UP, 1), (LEFT, 0.5), (FWD, 0.2)),
           mix((BACK, 1), (LEFT, 0.8)), tip='Middle4')
    y = H('Y', P('forehead', -0.06, -0.10, 0.16), mix((UP, 1), (FWD, 0.5)), mix((BACK, 1), (LEFT, 0.6)))
    S.key(0, at(on, z=0.03)).key(0.2, on).key(0.4, on).key(0.8, y).key(1.15, y)
    return S


@sign('how', 'SIGN_HOW_V2')
def how():
    # bent hands back to back (knuckles touching, fingers down), roll forward/up to palms up; brows down
    S = q('how')
    R0 = H('bentB', (-0.035, 1.25, 0.27), mix((DOWN, 0.3), (FWD, 1), (LEFT, 0.2)), mix((BACK, 1), (DOWN, 0.6)))
    L0 = H('bentB', (0.035, 1.25, 0.27), mix((DOWN, 0.3), (FWD, 1), (RIGHT, 0.2)), mix((BACK, 1), (DOWN, 0.6)))
    R1 = H('bentB', (-0.04, 1.27, 0.31), mix((UP, 0.5), (FWD, 1), (LEFT, 0.1)), mix((UP, 1), (BACK, 0.4)))
    L1 = H('bentB', (0.04, 1.27, 0.31), mix((UP, 0.5), (FWD, 1), (RIGHT, 0.1)), mix((UP, 1), (BACK, 0.4)))
    S.key(0, R0, L0).key(0.25, R0, L0).key(0.75, R1, L1).key(1.15, R1, L1)
    return S

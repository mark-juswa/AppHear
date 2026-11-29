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
    # v3 review (wrist "fractured", hand ended above the face): the Y lands in front of the chin
    y = H('Y', P('chin', -0.05, -0.09, 0.16), mix((UP, 1), (FWD, 0.55), (LEFT, 0.2)), mix((BACK, 1), (LEFT, 0.5)))
    y.fixed = True
    S.key(0, at(on, z=0.03)).key(0.2, on).key(0.4, on).key(0.8, y).key(1.15, y)
    return S


@sign('how', 'SIGN_HOW_V2')
def how():
    # bent hands, palms down, the knuckles (backs of the bent fingers) together; roll forward until the palms face up;
    # brows down. v3 review: wrists / hands / fingers wrong -- the hands now pivot about the touching knuckles.
    # 2026-11-29 review ("the arm rotates"): the middle key turned the palms FORWARD, i.e. the roll ran backward and
    # the long way round (~225 deg of pronation; the forearm spun a full 360 deg by the end of the clip). Rolling the
    # arch forward (Lifeprint HOW) turns each palm down -> toward the signer -> up: ~135 deg, the supination way.
    S = q('how')
    f = mix((LEFT, 1), (FWD, 0.55))
    c = np.array([0.0, 1.28, 0.30])
    keys = ((mix((DOWN, 1), (BACK, 0.45)), 0.0), (BACK, 0.01), (mix((UP, 1), (BACK, 0.35)), 0.02))
    RL = []
    for p, dy in keys:
        R = H('bentB', c + (-0.012, dy, 0), f, p, tip='Middle1')
        L = H('bentB', c + (0.012, dy, 0), np.asarray(f) * (-1, 1, 1), np.asarray(p) * (-1, 1, 1), tip='Middle1')
        RL.append((R, L))
    S.key(0, *RL[0]).key(0.25, *RL[0]).key(0.5, *RL[1]).key(0.78, *RL[2]).key(1.15, *RL[2])
    return S

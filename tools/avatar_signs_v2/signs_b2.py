"""Re-authored word signs, batch 2: pronouns, face signs, neutral-space and two-hand signs (see wordsigns.py)."""
import numpy as np

from signkit import Sign, H, P, mix, UP, DOWN, FWD, BACK, LEFT, RIGHT
from wordsigns import sign


def at(h, f=0.0, p=0.0, x=0.0, y=0.0, z=0.0, **kw):
    """Copy of hand key h moved by f along its fingers, p along its palm normal and (x, y, z) in world."""
    pos = np.asarray(h.at) + np.asarray(h.f) * f + np.asarray(h.p) * p + np.array([x, y, z])
    return H(kw.get('shape', h.shape), pos, kw.get('fd', h.f), kw.get('pd', h.p), kw.get('tip', h.tip))


def palm(h, d=0.075):
    """Point on the palm surface of key h (wrist-based key)."""
    return np.asarray(h.at) + np.asarray(h.f) * d + np.asarray(h.p) * 0.014


def seq(S, t0, step, keys, L=None, head=(0, 0, 0)):
    t = t0
    for k in keys:
        S.key(t, k, L, head=head)
        t += step
    return t


def circle(S, t0, n, period, make, turns=1.5, L=None):
    t = t0
    for k in range(n + 1):
        a = k / n * 2 * np.pi * turns
        S.key(t, make(np.cos(a), np.sin(a)), L if not callable(L) else L(np.cos(a), np.sin(a)))
        t += period / n * turns
    return t


LBASE = H('flat', (0.07, 1.19, 0.27), mix((FWD, 1), (RIGHT, 0.55)), UP)                 # left palm up
LWALL = H('flat', (0.06, 1.22, 0.29), mix((UP, 0.35), (FWD, 1), (RIGHT, 0.3)), RIGHT)    # left palm facing right


# ---------------------------------------------------------------- pronouns
@sign('my')
def my():
    S = Sign('my')
    on = H('flat', P('chest', -0.015, -0.04, 0.02), mix((LEFT, 1), (UP, 0.6)), BACK, tip='Middle1')
    seq(S, 0, 0.2, [at(on, p=-0.06), on, at(on, p=-0.035), on, on])
    return S


@sign('our')
def our():
    S = Sign('our')
    a = H('curved', P('chestR', -0.01, -0.02, 0.025), mix((UP, 1), (FWD, 0.5), (LEFT, 0.3)), mix((LEFT, 1), (BACK, 0.4)), tip='Index1')
    b = H('curved', P('chestL', 0.0, -0.02, 0.03), mix((UP, 1), (LEFT, 0.2)), mix((BACK, 1), (RIGHT, 0.5)), tip='Pinky1')
    mid = H('curved', P('chest', 0, 0.0, 0.10), UP, mix((LEFT, 0.3), (BACK, 1)), tip='Middle1')
    S.key(0, at(a, p=0.02)).key(0.2, a).key(0.5, mid).key(0.8, b).key(1.1, b)
    return S


@sign('us')
def us():
    S = Sign('us')
    a = H('U', P('chestR', -0.01, 0.0, 0.025), mix((UP, 1), (FWD, 0.5), (LEFT, 0.3)), mix((LEFT, 1), (BACK, 0.4)), tip='Index2')
    b = H('U', P('chestL', 0.0, 0.0, 0.03), mix((UP, 1), (LEFT, 0.2)), mix((BACK, 1), (RIGHT, 0.5)), tip='Pinky1')
    mid = H('U', P('chest', 0, 0.02, 0.10), UP, BACK, tip='Middle2')
    S.key(0, at(a, p=0.02)).key(0.2, a).key(0.5, mid).key(0.8, b).key(1.1, b)
    return S


@sign('your')
def your():
    S = Sign('your')
    h = H('flat', P('space', 0.02, 0.03, -0.04), mix((UP, 1), (FWD, 0.35)), FWD)
    h2 = at(h, z=0.07)
    h.fixed = h2.fixed = True  # v3 review: the hand rose to the face; palm toward the addressee at chest height
    S.key(0, h).key(0.3, h2).key(0.75, h2)
    return S


@sign('you', 'SIGN_YOU_HUMAN_RETARGETED_PREVIEW')
def you():
    S = Sign('you')
    h = H('1', P('space', 0.03, 0.10, -0.06), mix((FWD, 1), (UP, 0.1)), mix((DOWN, 0.6), (LEFT, 1)))
    S.key(0, h).key(0.3, at(h, z=0.08)).key(0.75, at(h, z=0.08))
    return S


@sign('you_all', 'SIGN_YOU_ALL_HUMAN_RETARGETED_PREVIEW')
def you_all():
    S = Sign('you all')
    a = H('1', P('space', 0.10, 0.08, -0.02), mix((FWD, 1), (LEFT, 0.5)), mix((DOWN, 1), (LEFT, 0.3)))
    b = H('1', P('space', -0.10, 0.08, -0.02), mix((FWD, 1), (RIGHT, 0.6)), mix((DOWN, 1), (LEFT, 0.3)))
    S.key(0, a).key(0.25, a).key(0.85, b).key(1.15, b)
    return S


@sign('them')
def them():
    S = Sign('them')
    a = H('1', P('space', 0.02, 0.06, 0.0), mix((FWD, 1), (RIGHT, 0.1)), mix((DOWN, 1), (LEFT, 0.4)))
    b = H('1', P('space', -0.14, 0.06, -0.03), mix((FWD, 1), (RIGHT, 0.7)), mix((DOWN, 1), (LEFT, 0.4)))
    S.key(0, a).key(0.2, a).key(0.75, b).key(1.05, b)
    return S


@sign('he')
def he():
    S = Sign('he')
    h = H('1', P('space', -0.08, 0.08, -0.03), mix((FWD, 1), (RIGHT, 0.6)), mix((DOWN, 1), (LEFT, 0.3)))
    S.key(0, h).key(0.3, at(h, x=-0.035, z=0.04)).key(0.8, at(h, x=-0.035, z=0.04))
    return S


# ---------------------------------------------------------------- face / head
def _taps(S, on, away, n=2, step=0.19):
    keys = [away]
    for _ in range(n):
        keys += [on, away]
    keys[-1] = on
    keys.append(on)
    seq(S, 0, step, keys)
    return S


@sign('eat')
def eat():
    # fingertips to the lips: palm (= fingertip side of the flat O) toward the mouth, hand rising from the forearm
    on = H('flatO', P('mouth', -0.005, -0.008, 0.018), mix((UP, 1), (LEFT, 0.6), (FWD, 0.2)), mix((BACK, 1), (DOWN, 0.3), (LEFT, 0.2)),
           tip='Middle4')
    return _taps(Sign('eat'), on, at(on, z=0.05))


@sign('water')
def water():
    on = H('W', P('chin', -0.01, 0.01, 0.02), mix((UP, 1), (LEFT, 0.25)), mix((LEFT, 1), (BACK, 0.8)), tip='Index2')
    return _taps(Sign('water'), on, at(on, z=0.04), step=0.18)


@sign('father')
def father():
    on = H('5', P('forehead', -0.005, -0.005, 0.012), mix((UP, 1), (FWD, 0.15)), mix((LEFT, 1), (BACK, 0.15)),
           tip='Thumb4')
    return _taps(Sign('father'), on, at(on, z=0.045))


def _grand(name, place):
    S = Sign(name)
    on = H('5', P(place, -0.005, -0.005, 0.012), mix((UP, 1), (FWD, 0.15)), mix((LEFT, 1), (BACK, 0.15)),
           tip='Thumb4')
    S.key(0, at(on, z=0.04)).key(0.2, on).key(0.45, at(on, z=0.06, y=0.02)).key(0.55, at(on, z=0.06, y=-0.01))
    end = H('5', on.at + np.array([0, -0.02, 0.17]), mix((UP, 1), (FWD, 0.6)), mix((LEFT, 1), (BACK, 0.1)), tip='Thumb4')
    mid = H('5', on.at + np.array([0, 0.01, 0.10]), mix((UP, 1), (FWD, 0.35)), mix((LEFT, 1), (BACK, 0.1)), tip='Thumb4')
    S.key(0.8, mid).key(0.9, at(mid, y=-0.03)).key(1.1, end).key(1.35, end)
    return S


@sign('grandma', 'SIGN_GRANDMA_HUMAN_RETARGETED_PREVIEW')
def grandma():
    return _grand('grandma', 'chin')


@sign('grandpa', 'SIGN_GRANDPA_HUMAN_RETARGETED_PREVIEW')
def grandpa():
    return _grand('grandpa', 'forehead')


@sign('know')
def know():
    on = H('bentB', P('temple', 0.005, 0.01, 0.025), mix((UP, 0.6), (LEFT, 0.4), (FWD, 0.3)),
           mix((BACK, 1), (LEFT, 0.6)), tip='Middle4')
    return _taps(Sign('know'), on, at(on, x=-0.035, z=0.025))


@sign('understand', 'SIGN_UNDERSTAND_HUMAN_AUTHORED_PREVIEW')
def understand():
    S = Sign('understand')
    s = H('S', P('temple', -0.03, -0.02, 0.07), mix((UP, 1), (LEFT, 0.2)), mix((BACK, 1), (LEFT, 0.5)))
    one = H('1', s.at, s.f, s.p)
    S.key(0, s).key(0.35, s).key(0.5, one).key(0.95, one)
    return S


@sign('phone')
def phone():
    S = Sign('phone')
    on = H('Y', P('cheek', -0.035, -0.01, 0.0), mix((UP, 1), (BACK, 0.45)), mix((LEFT, 1), (BACK, 0.25)), tip='Middle1')
    S.key(0, at(on, x=-0.04)).key(0.25, on).key(0.4, at(on, x=-0.02)).key(0.55, on).key(0.95, on)
    return S


@sign('prefer', 'SIGN_PREFER_HUMAN_RETARGETED_PREVIEW')
def prefer():
    S = Sign('prefer')
    on = H('flat', P('chin', -0.005, -0.01, 0.015), mix((UP, 1), (LEFT, 0.2)), BACK, tip='Index4')
    a = H('A', P('chin', -0.03, -0.06, 0.14), mix((UP, 0.6), (FWD, 1)), LEFT)
    S.key(0, at(on, z=0.03)).key(0.25, on).key(0.45, on).key(0.8, a).key(1.15, a)
    return S


@sign('hungry', 'SIGN_HUNGRY_HUMAN_AUTHORED_PREVIEW')
def hungry():
    S = Sign('hungry')
    top = H('C', P('chest', -0.01, 0.07, 0.095), LEFT, BACK, tip='Middle1')
    low = H('C', P('stomach', -0.01, 0.06, 0.095), LEFT, BACK, tip='Middle1')
    S.key(0, top).key(0.2, top).key(0.75, low).key(1.0, low)
    return S


# ---------------------------------------------------------------- neutral space, one hand
@sign('need')
def need():
    """X hand, palm down, bends down twice (Lifeprint NEED). v3 review: wrist bent ~90 deg at the belly -- now at the
    chest, a 35 deg nod carried by wrist and forearm together."""
    S = Sign('need')
    h = H('X', (-0.10, 1.31, 0.32), mix((FWD, 1), (LEFT, 0.25)), DOWN)
    dn = H('X', (-0.10, 1.27, 0.33), mix((FWD, 1), (DOWN, 0.7), (LEFT, 0.25)), mix((DOWN, 1), (BACK, 0.7)))
    S.key(0, h).key(0.2, dn).key(0.38, h).key(0.56, dn).key(0.9, dn)
    return S


@sign('must', 'SIGN_MUST_HUMAN_RETARGETED_PREVIEW')
def must():
    """MUST: the NEED movement, once and firmer (v3 review: wrist bent up)."""
    S = Sign('must')
    h = H('X', (-0.10, 1.32, 0.32), mix((FWD, 1), (LEFT, 0.25)), DOWN)
    dn = H('X', (-0.10, 1.26, 0.33), mix((FWD, 1), (DOWN, 0.8), (LEFT, 0.25)), mix((DOWN, 1), (BACK, 0.8)))
    S.key(0, h).key(0.25, dn).key(0.75, dn)
    return S


@sign('single', 'SIGN_SINGLE_HUMAN_RETARGETED_PREVIEW')
def single():
    S = Sign('single')
    c = np.array(P('space', 0.03, 0.12, -0.04))
    t = circle(S, 0, 8, 0.65, lambda cx, sz: H('1', c + [0.025 * cx, 0, 0.025 * sz], UP, mix((BACK, 1), (LEFT, 0.3))))
    S.key(t + 0.2, H('1', c + [-0.025, 0, 0], UP, mix((BACK, 1), (LEFT, 0.3))))
    return S


@sign('thing')
def thing():
    S = Sign('thing')
    h = H('flat', P('space', 0.04, -0.04, -0.04), mix((FWD, 1), (LEFT, 0.3)), UP)
    seq(S, 0, 0.18, [h, at(h, y=-0.03), at(h, x=-0.07), at(h, x=-0.07, y=-0.03), at(h, x=-0.14), at(h, x=-0.14)])
    return S


@sign('so_so', 'SIGN_SO_SO_HUMAN_RETARGETED_PREVIEW')
def so_so():
    S = Sign('so so')
    a = H('5', P('space', 0.03, -0.02, -0.02), mix((FWD, 1), (LEFT, 0.4)), mix((DOWN, 1), (LEFT, 0.45)))
    b = H('5', a.at, a.f, mix((DOWN, 1), (RIGHT, 0.45)))
    seq(S, 0, 0.22, [a, b, a, b, b])
    return S


@sign('here', 'SIGN_HERE_HUMAN_RETARGETED_PREVIEW')
def here():
    S = Sign('here')
    mk = lambda cx, sz: H('flat', (-0.13 + 0.03 * cx, 1.16, 0.30 + 0.03 * sz), mix((FWD, 1), (LEFT, 0.3)), UP)
    ml = lambda cx, sz: H('flat', (0.13 - 0.03 * cx, 1.16, 0.30 + 0.03 * sz), mix((FWD, 1), (RIGHT, 0.3)), UP)
    t = circle(S, 0, 8, 0.75, mk, L=ml)
    S.key(t + 0.15, mk(np.cos(3 * np.pi), 0), ml(np.cos(3 * np.pi), 0))
    return S


# ---------------------------------------------------------------- two hands
@sign('want')
def want():
    S = Sign('want')
    R0 = H('5', (-0.13, 1.17, 0.36), mix((FWD, 1), (UP, 0.2)), UP)
    L0 = H('5', (0.13, 1.17, 0.36), mix((FWD, 1), (UP, 0.2)), UP)
    R1 = H('claw', (-0.12, 1.19, 0.25), mix((FWD, 1), (UP, 0.4)), mix((UP, 1), (BACK, 0.3)))
    L1 = H('claw', (0.12, 1.19, 0.25), mix((FWD, 1), (UP, 0.4)), mix((UP, 1), (BACK, 0.3)))
    S.key(0, R0, L0).key(0.2, R0, L0).key(0.6, R1, L1).key(0.95, R1, L1)
    return S


@sign('work')
def work():
    S = Sign('work')
    L = H('S', (0.06, 1.17, 0.27), mix((FWD, 1), (RIGHT, 0.6)), DOWN)
    up = H('S', (-0.03, 1.25, 0.25), mix((FWD, 1), (LEFT, 0.6)), DOWN)
    on = H('S', (-0.02, 1.205, 0.26), mix((FWD, 1), (LEFT, 0.6)), DOWN)
    seq(S, 0, 0.2, [up, on, up, on, on], L)
    return S


@sign('world')
def world():
    S = Sign('world')
    L = H('W', (0.06, 1.28, 0.28), mix((UP, 1), (FWD, 0.5)), RIGHT)
    pts = [(-0.06, 0.0, 0.0), (-0.03, 0.07, 0.05), (0.02, 0.06, 0.10), (0.06, -0.01, 0.06),
           (0.02, -0.05, 0.0), (-0.035, 0.0, -0.01)]
    t = 0.0
    for dx, dy, dz in pts:
        pos = np.array((-0.06 + dx * 0.9, 1.25 + dy, 0.29 + dz))
        face = mix((LEFT, 1), (BACK, max(0.0, (pos[2] - 0.30) * 8)), (FWD, max(0.0, (0.30 - pos[2]) * 8)))
        S.key(t, H('W', pos, mix((UP, 1), (FWD, 0.5)), face), L)
        t += 0.17
    end = H('W', (-0.035, 1.30, 0.28), UP, mix((LEFT, 1), (DOWN, 0.3)))
    S.key(t, end, L).key(t + 0.3, end, L)
    return S


@sign('wash')
def wash():
    S = Sign('wash')
    L = H('A', (0.05, 1.18, 0.28), mix((FWD, 1), (RIGHT, 0.5)), UP)
    mk = lambda cx, sz: H('A', (0.0 + 0.025 * cx, 1.225, 0.27 + 0.025 * sz), mix((FWD, 1), (LEFT, 0.5)), DOWN)
    t = circle(S, 0, 10, 0.5, mk, turns=2, L=L)
    S.key(t + 0.2, mk(1, 0), L)
    return S


@sign('wait')
def wait():
    S = Sign('wait')
    L = H('5', (0.05, 1.25, 0.33), mix((FWD, 1), (LEFT, 0.4), (UP, 0.3)), mix((UP, 1), (RIGHT, 0.6)))
    R = H('5', (-0.12, 1.20, 0.25), mix((FWD, 1), (LEFT, 0.4), (UP, 0.3)), mix((UP, 1), (RIGHT, 0.6)))
    Lw, Rw = H('curved', L.at, L.f, L.p), H('curved', R.at, R.f, R.p)
    t = 0.0
    for k in range(7):
        S.key(t, Rw if k % 2 else R, Lw if k % 2 else L)
        t += 0.15
    S.key(t + 0.15, R, L)
    return S


@sign('key')
def key():
    S = Sign('key')
    L = LWALL
    a = H('X', palm(L) + np.array([-0.05, 0.0, 0.0]), LEFT, mix((DOWN, 1), (BACK, 0.2)))
    b = H('X', a.at, LEFT, mix((BACK, 1), (DOWN, 0.2)))
    S.key(0, at(a, x=-0.05), L).key(0.25, a, L).key(0.45, b, L).key(0.65, a, L).key(0.85, b, L).key(1.15, b, L)
    return S


@sign('moment')
def moment():
    S = Sign('moment')
    L = LWALL
    a = H('1', palm(L) + np.array([-0.035, -0.03, -0.03]), mix((UP, 1), (FWD, 0.6)), LEFT)
    b = H('1', a.at + np.array([0, -0.01, 0.02]), mix((UP, 0.6), (FWD, 1)), mix((LEFT, 1), (FWD, 0.2)))
    S.key(0, at(a, x=-0.04), L).key(0.25, a, L).key(0.6, b, L).key(0.95, b, L)
    return S


@sign('in')
def in_():
    S = Sign('in')
    L = H('C', (0.06, 1.17, 0.28), mix((FWD, 1), (RIGHT, 0.4)), mix((RIGHT, 1), (UP, 0.6)))
    above = H('flatO', (-0.03, 1.36, 0.25), mix((DOWN, 1), (LEFT, 0.8), (FWD, 0.5)), mix((LEFT, 1), (BACK, 0.2)))
    inside = H('flatO', (-0.03, 1.30, 0.25), mix((DOWN, 1), (LEFT, 0.8), (FWD, 0.5)), mix((LEFT, 1), (BACK, 0.2)))
    S.key(0, above, L).key(0.25, above, L).key(0.6, inside, L).key(0.95, inside, L)
    return S


@sign('sell')
def sell():
    """Flat-O hands, fingertips down, swing forward from the wrists twice (Lifeprint SELL). v3 review: the hands hung
    straight down at the hips ("fractured") -- now at the waist-chest, fingertips down-forward, a short swing."""
    S = Sign('sell')
    R0, L0 = _sell_pair(0)
    R1, L1 = _sell_pair(1)
    S.key(0, R0, L0).key(0.22, R1, L1).key(0.42, R0, L0).key(0.64, R1, L1).key(0.95, R1, L1)
    return S


def _sell_pair(k):
    m = np.array([-1.0, 1, 1])
    if k == 0:
        # fingertips (~ the palm normal of a flat O) down: hand level, palm down-back
        f, p, pos = mix((FWD, 1), (DOWN, 0.2), (LEFT, 0.15)), mix((DOWN, 1), (BACK, 0.35)), (-0.13, 1.30, 0.31)
    else:
        # wrists swing the fingertips forward / out
        f, p, pos = mix((FWD, 1), (UP, 0.75), (LEFT, 0.1)), mix((FWD, 1), (DOWN, 0.9)), (-0.13, 1.30, 0.33)
    return H('flatO', pos, f, p), H('flatO', np.array(pos) * m, f * m, p * m)


@sign('big')
def big():
    S = Sign('big')
    R0 = H('L', (-0.06, 1.25, 0.32), mix((FWD, 1), (UP, 0.3)), LEFT)
    L0 = H('L', (0.06, 1.25, 0.32), mix((FWD, 1), (UP, 0.3)), RIGHT)
    R1 = H('L', (-0.24, 1.25, 0.28), mix((FWD, 1), (UP, 0.3)), LEFT)
    L1 = H('L', (0.24, 1.25, 0.28), mix((FWD, 1), (UP, 0.3)), RIGHT)
    S.key(0, R0, L0).key(0.2, R0, L0).key(0.7, R1, L1).key(1.0, R1, L1)
    return S


@sign('city')
def city():
    """Two flat hands form a roof, fingertips touching; tap twice while moving to the side (Lifeprint CITY).
    v3 review: the hands crossed / overlapped -- now tips meet at the apex, wrists apart (a triangle)."""
    S = Sign('city')
    t = 0.0
    for k, dx in enumerate((0.0, -0.07, -0.14)):
        apex = np.array([-0.02 + dx, 1.45, 0.25])
        R = H('flat', apex, mix((UP, 1), (LEFT, 1.05), (FWD, 0.15)), mix((LEFT, 1), (DOWN, 0.9)), tip='Middle4')
        L = H('flat', apex, mix((UP, 1), (RIGHT, 1.05), (FWD, 0.15)), mix((RIGHT, 1), (DOWN, 0.9)), tip='Middle4')
        Ro, Lo = at(R, x=-0.025, y=-0.015), at(L, x=0.025, y=-0.015)  # tips part a little between taps
        if k:
            S.key(t - 0.14, Ro, Lo)
        S.key(t, R, L).key(t + 0.12, R, L)
        t += 0.34
    S.key(t - 0.1, R, L)
    return S


@sign('stop', 'SIGN_STOP_HUMAN_AUTHORED_PREVIEW')
def stop():
    S = Sign('stop')
    L = LBASE
    up = H('flat', palm(L) + np.array([-0.0, 0.16, -0.02]), mix((FWD, 1), (LEFT, 0.3)), LEFT)
    on = H('flat', palm(L) + np.array([-0.0, 0.035, -0.02]), mix((FWD, 1), (LEFT, 0.3)), LEFT)
    S.key(0, up, L).key(0.2, up, L).key(0.38, on, L).key(0.8, on, L)
    return S


@sign('finish', 'SIGN_FINISH_HUMAN_AUTHORED_PREVIEW')
def finish():
    S = Sign('finish')
    R0 = H('5', (-0.12, 1.31, 0.27), mix((UP, 1), (FWD, 0.5)), mix((BACK, 1), (UP, 0.3)))
    L0 = H('5', (0.12, 1.31, 0.27), mix((UP, 1), (FWD, 0.5)), mix((BACK, 1), (UP, 0.3)))
    R1 = H('5', (-0.17, 1.29, 0.31), mix((UP, 1), (FWD, 0.5), (RIGHT, 0.3)), mix((FWD, 0.5), (RIGHT, 1), (DOWN, 0.3)))
    L1 = H('5', (0.17, 1.29, 0.31), mix((UP, 1), (FWD, 0.5), (LEFT, 0.3)), mix((FWD, 0.5), (LEFT, 1), (DOWN, 0.3)))
    S.key(0, R0, L0).key(0.25, R0, L0).key(0.55, R1, L1).key(0.95, R1, L1)
    return S


@sign('learn', 'SIGN_LEARN_HUMAN_AUTHORED_PREVIEW')
def learn():
    S = Sign('learn')
    L = LBASE
    grab = H('5', palm(L) + np.array([-0.03, 0.03, -0.05]), mix((DOWN, 1), (FWD, 0.5)), mix((DOWN, 1), (BACK, 0.6)),
             tip='Middle4')
    pick = H('flatO', grab.at, grab.f, grab.p, tip='Middle4')
    # v3 review (arm twisted / raised): hand sideways, palm (= the flat O's fingertips) to the forehead
    head = H('flatO', P('forehead', -0.01, -0.005, 0.02), mix((LEFT, 1), (UP, 0.55), (FWD, 0.1)), mix((BACK, 1), (LEFT, 0.15)),
             tip='Middle4')
    S.key(0, grab, L).key(0.25, grab, L).key(0.45, pick, L).key(0.95, head, None).key(1.3, head, None)
    return S


@sign('tired', 'SIGN_TIRED_HUMAN_AUTHORED_PREVIEW')
def tired():
    S = Sign('tired')
    R0 = H('bentB', P('chestR', -0.01, 0.0, 0.03), mix((UP, 1), (LEFT, 0.3)), mix((BACK, 1), (LEFT, 0.3)), tip='Middle4')
    L0 = H('bentB', P('chestL', 0.01, 0.0, 0.03), mix((UP, 1), (RIGHT, 0.3)), mix((BACK, 1), (RIGHT, 0.3)), tip='Middle4')
    # v3 review (movement wrong, wrists fractured, elbows rose): the hands droop -- fingertips stay on the chest,
    # the wrists drop forward / down so the palms turn down
    R1 = H('bentB', P('chestR', -0.01, -0.035, 0.03), mix((UP, 0.55), (BACK, 1), (LEFT, 0.3)), mix((DOWN, 1), (BACK, 0.25)),
           tip='Middle4')
    L1 = H('bentB', P('chestL', 0.01, -0.035, 0.03), mix((UP, 0.55), (BACK, 1), (RIGHT, 0.3)), mix((DOWN, 1), (BACK, 0.25)),
           tip='Middle4')
    S.key(0, R0, L0).key(0.25, R0, L0).key(0.7, R1, L1, head=(8, 0, 0)).key(1.1, R1, L1, head=(8, 0, 0))
    return S


@sign('again', 'SIGN_AGAIN_HUMAN_RETARGETED_PREVIEW')
def again():
    S = Sign('again')
    L = LBASE
    start = H('bentB', palm(L) + np.array([-0.10, 0.04, 0.0]), mix((FWD, 1), (UP, 0.6)), mix((UP, 1), (LEFT, 0.5), (BACK, 0.2)))
    top = H('bentB', palm(L) + np.array([-0.05, 0.12, -0.02]), mix((UP, 0.3), (LEFT, 1)), mix((DOWN, 0.3), (LEFT, 1)))
    land = H('bentB', palm(L) + np.array([0.0, 0.01, -0.01]), mix((LEFT, 1), (FWD, 0.3), (UP, 0.2)), mix((DOWN, 1), (BACK, 0.3)),
             tip='Middle4')
    S.key(0, start, L).key(0.2, start, L).key(0.42, top, L).key(0.62, land, L).key(0.95, land, L)
    return S


@sign('class', 'SIGN_CLASS_HUMAN_RETARGETED_PREVIEW')
def class_():
    S = Sign('class')
    R0 = H('C', (-0.06, 1.31, 0.30), mix((UP, 1), (FWD, 0.5)), mix((FWD, 0.6), (LEFT, 1)))
    L0 = H('C', (0.06, 1.31, 0.30), mix((UP, 1), (FWD, 0.5)), mix((FWD, 0.6), (RIGHT, 1)))
    Rm = H('C', (-0.19, 1.30, 0.30), mix((UP, 1), (FWD, 0.5)), mix((LEFT, 1), (FWD, 0.2)))
    Lm = H('C', (0.19, 1.30, 0.30), mix((UP, 1), (FWD, 0.5)), mix((RIGHT, 1), (FWD, 0.2)))
    R1 = H('C', (-0.12, 1.30, 0.22), mix((UP, 1), (FWD, 0.5)), mix((BACK, 1), (LEFT, 0.6)))
    L1 = H('C', (0.12, 1.30, 0.22), mix((UP, 1), (FWD, 0.5)), mix((BACK, 1), (RIGHT, 0.6)))
    S.key(0, R0, L0).key(0.2, R0, L0).key(0.5, Rm, Lm).key(0.8, R1, L1).key(1.1, R1, L1)
    return S


@sign('from', 'SIGN_FROM_HUMAN_RETARGETED_PREVIEW')
def from_():
    S = Sign('from')
    L = H('1', (0.05, 1.27, 0.28), mix((UP, 1), (FWD, 0.45)), mix((BACK, 1), (RIGHT, 0.6)))
    on = H('X', (-0.02, 1.27, 0.30), mix((LEFT, 1), (UP, 0.3), (FWD, 0.3)), mix((DOWN, 0.3), (BACK, 1)))
    off = H('X', (-0.05, 1.27, 0.21), mix((LEFT, 1), (UP, 0.3), (FWD, 0.3)), mix((DOWN, 0.3), (BACK, 1)))
    S.key(0, on, L).key(0.25, on, L).key(0.6, off, L).key(0.95, off, L)
    return S


@sign('afternoon')
def afternoon():
    S = Sign('afternoon')
    L = H('flat', (0.08, 1.15, 0.24), mix((RIGHT, 1), (FWD, 0.25)), DOWN)
    R = H('flat', (-0.08, 1.28, 0.33), mix((FWD, 1), (UP, 0.6), (LEFT, 0.2)), mix((DOWN, 1), (FWD, 0.2)))
    seq(S, 0, 0.2, [R, at(R, y=-0.025), R, at(R, y=-0.025), at(R, y=-0.025)], L)
    return S

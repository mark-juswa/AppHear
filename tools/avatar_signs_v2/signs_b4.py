"""Re-authored batch 4: captured clips the audit called a major fix / redo (Lifeprint descriptions)."""
import numpy as np

from signkit import Sign, H, P, mix, UP, DOWN, FWD, BACK, LEFT, RIGHT
from wordsigns import sign
from signs_b2 import at, palm, seq, circle, LBASE

LONE = H('1', (0.06, 1.20, 0.29), mix((FWD, 1), (RIGHT, 0.35)), mix((DOWN, 1), (RIGHT, 0.3)))   # left index forward
LL = H('L', (0.06, 1.20, 0.29), mix((FWD, 1), (RIGHT, 0.35)), mix((DOWN, 0.3), (RIGHT, 1)))     # left L, index fwd
LS = H('S', (0.06, 1.18, 0.28), mix((FWD, 1), (RIGHT, 0.5)), DOWN)                               # left fist, palm down
LBACK = H('flat', (0.07, 1.19, 0.27), mix((FWD, 1), (RIGHT, 0.55)), DOWN)                        # left palm down


def pair(shape, x, y, z, f, p, **kw):
    """Mirrored right / left keys: f, p given for the right hand."""
    fx, px = np.array(f, float), np.array(p, float)
    m = np.array([-1.0, 1, 1])
    return H(shape, (-x, y, z), fx, px, **kw), H(shape, (x, y, z), fx * m, px * m, **kw)


# ---------------------------------------------------------------- family / people
def _family(name, place, shape_up, base, land_shape, end_f, end_p):
    S = Sign(name)
    on = H(shape_up, P(place, -0.025, -0.01, 0.02), mix((UP, 1), (FWD, 0.5)), mix((LEFT, 1), (BACK, 0.3)), tip='Thumb4')
    land = H(land_shape, palm(base, 0.05) + np.array([-0.02, 0.05, 0.0]), end_f, end_p)
    S.key(0, at(on, z=0.04), base).key(0.2, on, base).key(0.4, on, base).key(0.85, land, base).key(1.2, land, base)
    return S


@sign('brother')
def brother():
    return _family('brother', 'forehead', 'L', LL, 'L', mix((FWD, 1), (LEFT, 0.3)), mix((DOWN, 0.3), (LEFT, 1)))


@sign('sister')
def sister():
    return _family('sister', 'cheek', 'L', LL, 'L', mix((FWD, 1), (LEFT, 0.3)), mix((DOWN, 0.3), (LEFT, 1)))


@sign('husband')
def husband():
    return _family('husband', 'forehead', 'C', LBASE, 'curved', mix((FWD, 1), (LEFT, 0.4)), DOWN)


@sign('wife')
def wife():
    return _family('wife', 'cheek', 'C', LBASE, 'curved', mix((FWD, 1), (LEFT, 0.4)), DOWN)


@sign('people')
def people():
    S = Sign('people')
    t = 0.0
    for k in range(9):
        a = k / 8 * 2 * np.pi * 2
        R = H('P', (-0.13 + 0.03 * np.sin(a), 1.24 + 0.03 * np.cos(a), 0.30), mix((FWD, 1), (DOWN, 0.6)), mix((DOWN, 0.5), (LEFT, 1)))
        L = H('P', (0.13 - 0.03 * np.sin(a + np.pi), 1.24 + 0.03 * np.cos(a + np.pi), 0.30), mix((FWD, 1), (DOWN, 0.6)),
              mix((DOWN, 0.5), (RIGHT, 1)))
        S.key(t, R, L)
        t += 0.12
    S.key(t + 0.15, R, L)
    return S


@sign('person')
def person():
    S = Sign('person')
    R0, L0 = pair('flat', 0.10, 1.32, 0.29, mix((FWD, 1), (UP, 0.6)), LEFT)
    R1, L1 = pair('flat', 0.10, 1.14, 0.30, mix((FWD, 1), (UP, 0.6)), LEFT)
    S.key(0, R0, L0).key(0.2, R0, L0).key(0.7, R1, L1).key(0.95, R1, L1)
    return S


@sign('friend')
def friend():
    S = Sign('friend')
    L1 = H('X', (0.03, 1.25, 0.30), mix((LEFT, 0.3), (RIGHT, 1)), UP)
    R1 = H('X', (-0.03, 1.27, 0.30), mix((LEFT, 1), (FWD, 0.2)), DOWN)
    L2 = H('X', (0.03, 1.27, 0.30), mix((RIGHT, 1), (FWD, 0.2)), DOWN)
    R2 = H('X', (-0.03, 1.25, 0.30), mix((LEFT, 1), (FWD, 0.2)), UP)
    S.key(0, R1, L1).key(0.3, R1, L1).key(0.7, R2, L2).key(1.0, R2, L2)
    return S


@sign('neighbor')
def neighbor():
    S = Sign('neighbor')
    L = H('bentB', (0.04, 1.22, 0.28), mix((UP, 1), (FWD, 0.6)), mix((BACK, 1), (RIGHT, 0.2)))
    near = H('bentB', (-0.01, 1.22, 0.22), mix((UP, 1), (FWD, 0.6)), mix((BACK, 1), (LEFT, 0.2)))
    far = at(near, z=-0.05)
    R0, L0 = pair('flat', 0.10, 1.30, 0.29, mix((FWD, 1), (UP, 0.6)), LEFT)
    R1, L1 = pair('flat', 0.10, 1.15, 0.30, mix((FWD, 1), (UP, 0.6)), LEFT)
    S.key(0, far, L).key(0.2, near, L).key(0.4, far, L).key(0.6, near, L).key(0.9, R0, L0).key(1.3, R1, L1).key(1.5, R1, L1)
    return S


# ---------------------------------------------------------------- feelings / descriptions
@sign('good')
def good():
    S = Sign('good')
    on = H('flat', P('chin', -0.005, -0.005, 0.015), mix((UP, 1), (LEFT, 0.3)), BACK, tip='Middle4')
    land = H('flat', palm(LBASE, 0.06) + np.array([-0.02, 0.025, -0.01]), mix((FWD, 1), (LEFT, 0.2), (UP, 0.3)), UP)
    S.key(0, at(on, z=0.03), LBASE).key(0.2, on, LBASE).key(0.4, on, LBASE).key(0.85, land, LBASE).key(1.15, land, LBASE)
    return S


@sign('like')
def like():
    S = Sign('like')
    on = H('open8', P('chest', -0.01, -0.01, 0.10), mix((UP, 1), (LEFT, 0.4)), BACK)
    off = H('8', P('chest', -0.03, -0.03, 0.22), mix((UP, 1), (LEFT, 0.3), (FWD, 0.3)), mix((BACK, 1), (DOWN, 0.3)))
    S.key(0, on).key(0.25, on).key(0.65, off).key(1.0, off)
    return S


@sign('love')
def love():
    S = Sign('love')
    R = H('S', P('chestL', 0.0, -0.01, 0.06), mix((UP, 1), (LEFT, 0.8)), BACK)
    L = H('S', P('chestR', 0.0, -0.03, 0.03), mix((UP, 1), (RIGHT, 0.8)), BACK)
    R0, L0 = pair('S', 0.08, 1.28, 0.27, UP, BACK)
    S.key(0, R0, L0).key(0.35, R, L).key(1.05, R, L)
    return S


@sign('happy')
def happy():
    S = Sign('happy')
    lo = H('flat', P('chest', -0.01, -0.06, 0.03), mix((LEFT, 1), (UP, 0.5)), BACK, tip='Middle1')
    hi = at(lo, y=0.08, z=0.03)
    seq(S, 0, 0.2, [lo, hi, lo, hi, hi])
    return S


@sign('sorry')
def sorry():
    S = Sign('sorry')
    c = np.array(P('chest', -0.01, -0.02, 0.05))
    mk = lambda cx, sy: H('A', c + [0.03 * cx, 0.03 * sy, 0], mix((UP, 1), (LEFT, 0.4)), BACK, tip='Middle1')
    t = circle(S, 0, 10, 0.6, mk, turns=2)
    S.key(t + 0.2, mk(1, 0))
    return S


@sign('important')
def important():
    S = Sign('important')
    R0, L0 = pair('F', 0.14, 1.20, 0.30, mix((FWD, 1), (UP, 0.3)), mix((LEFT, 1), (UP, 0.3)))
    Rm, Lm = pair('F', 0.16, 1.30, 0.29, mix((FWD, 1), (UP, 0.6)), LEFT)
    R1, L1 = pair('F', 0.035, 1.36, 0.30, mix((UP, 1), (FWD, 0.5)), LEFT)
    S.key(0, R0, L0).key(0.2, R0, L0).key(0.45, Rm, Lm).key(0.75, R1, L1).key(1.05, R1, L1)
    return S


@sign('little')
def little():
    S = Sign('little')
    R0, L0 = pair('flat', 0.12, 1.22, 0.30, mix((FWD, 1), (UP, 0.3)), LEFT)
    R1, L1 = pair('flat', 0.06, 1.22, 0.30, mix((FWD, 1), (UP, 0.3)), LEFT)
    S.key(0, R0, L0).key(0.2, R1, L1).key(0.38, R0, L0).key(0.56, R1, L1).key(0.9, R1, L1)
    return S


@sign('strong')
def strong():
    S = Sign('strong')
    R0, L0 = pair('S', 0.17, 1.38, 0.15, mix((UP, 1), (FWD, 0.4)), BACK)
    R1, L1 = pair('S', 0.17, 1.28, 0.28, mix((UP, 1), (FWD, 0.6)), mix((BACK, 1), (DOWN, 0.3)))
    S.key(0, R0, L0).key(0.25, R0, L0).key(0.55, R1, L1).key(0.9, R1, L1)
    return S


@sign('slow')
def slow():
    S = Sign('slow')
    tipL = palm(LBACK, 0.16)
    R0 = H('flat', tipL + np.array([0, 0.02, 0]), mix((FWD, 1), (LEFT, 0.6)), DOWN, tip='Middle1')
    R1 = H('flat', palm(LBACK, 0.0) + np.array([0, 0.02, 0]), mix((FWD, 1), (LEFT, 0.6)), DOWN, tip='Middle1')
    S.key(0, R0, LBACK).key(0.2, R0, LBACK).key(1.1, R1, LBACK).key(1.35, R1, LBACK)
    return S


@sign('sick')
def sick():
    S = Sign('sick')
    R = H('open8', P('forehead', -0.03, 0.0, 0.01), mix((UP, 1), (LEFT, 0.4)), mix((BACK, 1), (DOWN, 0.4)), tip='Middle4')
    L = H('open8', P('stomach', 0.02, 0.0, 0.01), mix((UP, 0.4), (RIGHT, 1)), mix((BACK, 1), (DOWN, 0.3)), tip='Middle4')
    S.key(0, at(R, z=0.04), at(L, z=0.04)).key(0.3, R, L, head=(4, 0, -6)).key(1.05, R, L, head=(4, 0, -6))
    return S


@sign('hot')
def hot():
    S = Sign('hot')
    on = H('claw', P('mouth', -0.01, 0.0, 0.05), mix((UP, 1), (LEFT, 0.3)), BACK)
    off = H('claw', P('mouth', -0.08, -0.10, 0.14), mix((UP, 0.4), (RIGHT, 1)), mix((FWD, 1), (DOWN, 0.4)))
    S.key(0, on).key(0.25, on).key(0.6, off).key(0.9, off)
    return S


# ---------------------------------------------------------------- base-hand signs
@sign('pay')
def pay():
    S = Sign('pay')
    on = H('1', palm(LBASE, 0.04) + np.array([-0.01, 0.02, -0.01]), mix((FWD, 1), (LEFT, 0.3)), mix((DOWN, 1), (LEFT, 0.5)))
    off = H('1', on.at + np.array([-0.02, 0.06, 0.12]), mix((FWD, 1), (UP, 0.3)), mix((DOWN, 1), (LEFT, 0.5)))
    S.key(0, on, LBASE).key(0.25, on, LBASE).key(0.55, off, LBASE).key(0.9, off, LBASE)
    return S


@sign('pay_someone', 'SIGN_PAY__TO_PAY_SOMEONE')
def pay2():
    return pay()


@sign('money')
def money():
    S = Sign('money')
    # the BACK of the flat O taps the left palm (Lifeprint MONEY); v3 review: wrist bent (it hung fingertips-down)
    on = H('flatO', palm(LBASE, 0.03) + np.array([0.0, 0.035, 0.0]), mix((FWD, 1), (LEFT, 0.45)), mix((UP, 1), (BACK, 0.25)))
    seq(S, 0, 0.2, [at(on, y=0.05), on, at(on, y=0.05), on, on], LBASE)
    return S


@sign('cook')
def cook():
    S = Sign('cook')
    down = H('flat', palm(LBASE, 0.04) + np.array([-0.01, 0.03, 0.0]), mix((FWD, 1), (LEFT, 0.3)), DOWN)
    up = H('flat', down.at + np.array([0, 0.01, 0]), mix((FWD, 1), (LEFT, 0.3)), UP)
    seq(S, 0, 0.25, [down, up, down, up, up], LBASE)
    return S


@sign('clean')
def clean():
    S = Sign('clean')
    a = H('flat', palm(LBASE, 0.0) + np.array([-0.01, 0.025, -0.02]), mix((FWD, 1), (LEFT, 0.4)), DOWN)
    b = at(a, z=0.10)
    seq(S, 0, 0.25, [a, b, at(a, y=0.02), b, b], LBASE)
    return S


@sign('excuse_me', 'SIGN_EXCUSE_ME')
def excuse_me():
    S = Sign('excuse me')
    a = H('bentB', palm(LBASE, 0.02) + np.array([-0.02, 0.03, -0.02]), mix((FWD, 1), (LEFT, 0.5)), mix((DOWN, 1), (BACK, 0.4)))
    b = at(a, z=0.08)
    seq(S, 0, 0.2, [a, b, at(a, y=0.015), b, b], LBASE)
    return S


@sign('help')
def help_():
    S = Sign('help')
    a = H('A', palm(LBASE, 0.06) + np.array([-0.01, 0.04, 0.0]), mix((FWD, 1), (UP, 0.3)), LEFT)
    up = at(a, y=0.10)
    S.key(0, a, LBASE).key(0.25, a, LBASE).key(0.65, up, at(LBASE, y=0.10)).key(0.95, up, at(LBASE, y=0.10))
    return S


@sign('buy')
def buy():
    S = Sign('buy')
    on = H('flatO', palm(LBASE, 0.05) + np.array([0, 0.03, 0]), mix((FWD, 1), (LEFT, 0.3)), mix((UP, 1), (LEFT, 0.3)))
    # v3 review (movement path): a short arc forward-up, the arm not thrown out straight
    off = H('flatO', on.at + np.array([-0.02, 0.07, 0.09]), mix((FWD, 1), (UP, 0.1)), mix((UP, 1), (FWD, 0.5), (LEFT, 0.2)))
    S.key(0, on, LBASE).key(0.25, on, LBASE).key(0.6, off, LBASE).key(0.95, off, LBASE)
    return S


@sign('new')
def new():
    S = Sign('new')
    a = H('curved', palm(LBASE, 0.12) + np.array([0, 0.03, 0.02]), mix((FWD, 1), (LEFT, 0.6)), mix((UP, 1), (BACK, 0.3)))
    b = H('curved', palm(LBASE, 0.0) + np.array([0.02, 0.04, -0.03]), mix((FWD, 1), (LEFT, 0.6)), mix((UP, 1), (BACK, 0.3)))
    S.key(0, a, LBASE).key(0.2, a, LBASE).key(0.6, b, LBASE).key(0.95, b, LBASE)
    return S


@sign('show', 'SIGN_SHOW__TO_SHOW_SOMEONE')
def show():
    S = Sign('show')
    L = H('flat', (0.06, 1.26, 0.28), mix((UP, 1), (FWD, 0.4)), mix((RIGHT, 1), (FWD, 0.2)))
    R = H('1', palm(L, 0.07) + np.array([-0.005, 0.0, 0.0]), mix((LEFT, 1), (FWD, 0.3)), DOWN, tip='Index4')
    S.key(0, R, L).key(0.25, R, L).key(0.7, at(R, z=0.10), at(L, z=0.10)).key(1.0, at(R, z=0.10), at(L, z=0.10))
    return S


@sign('week')
def week():
    S = Sign('week')
    a = H('1', palm(LBASE, 0.0) + np.array([-0.01, 0.02, -0.02]), mix((FWD, 1), (LEFT, 0.6)), DOWN)
    b = at(a, z=0.11)
    S.key(0, a, LBASE).key(0.2, a, LBASE).key(0.6, b, LBASE).key(0.9, b, LBASE)
    return S


@sign('month')
def month():
    S = Sign('month')
    L = H('1', (0.06, 1.27, 0.29), mix((UP, 1), (FWD, 0.45)), mix((BACK, 1), (RIGHT, 0.4)))
    top = H('1', np.asarray(L.at) + np.asarray(L.f) * 0.17 + np.array([-0.015, 0.0, -0.025]), mix((LEFT, 1), (FWD, 0.2)),
            mix((DOWN, 0.3), (FWD, 1)), tip='Index4')
    low = H('1', np.asarray(L.at) + np.asarray(L.f) * 0.08 + np.array([-0.015, 0.0, -0.025]), mix((LEFT, 1), (FWD, 0.2)),
            mix((DOWN, 0.3), (FWD, 1)), tip='Index4')
    seq(S, 0, 0.25, [top, low, top, low, low], L)
    return S


@sign('time')
def time_():
    S = Sign('time')
    wrist = np.asarray(LS.at) + np.array([0, 0.035, 0.0])
    on = H('X', wrist, mix((FWD, 1), (DOWN, 0.6), (LEFT, 0.3)), mix((DOWN, 1), (LEFT, 0.3)), tip='Index3')
    seq(S, 0, 0.2, [at(on, y=0.04), on, at(on, y=0.04), on, on], LS)
    return S


@sign('year')
def year():
    S = Sign('year')
    c = np.asarray(LS.at) + np.array([0.0, 0.0, 0.0])
    t = 0.0
    for k in range(7):
        a = k / 6 * 2 * np.pi
        S.key(t, H('S', c + np.array([-0.06 * np.cos(a), 0.06 * np.sin(a) + 0.04, 0.04 * np.sin(a)]),
                   mix((FWD, 1), (LEFT, 0.5)), DOWN), LS)
        t += 0.14
    S.key(t, H('S', c + np.array([-0.005, 0.045, 0.0]), mix((FWD, 1), (LEFT, 0.5)), DOWN), LS)
    S.key(t + 0.3, H('S', c + np.array([-0.005, 0.045, 0.0]), mix((FWD, 1), (LEFT, 0.5)), DOWN), LS)
    return S


@sign('day')
def day():
    S = Sign('day')
    L = H('flat', (0.10, 1.17, 0.26), mix((LEFT, 0.1), (RIGHT, 1), (FWD, 0.3)), DOWN)
    a = H('1', (-0.08, 1.24, 0.30), mix((UP, 1), (FWD, 0.4)), mix((LEFT, 1), (FWD, 0.2)))
    b = H('1', (0.04, 1.22, 0.30), mix((UP, 0.3), (LEFT, 1), (FWD, 0.3)), mix((DOWN, 0.4), (FWD, 1)))
    S.key(0, a, L).key(0.2, a, L).key(0.8, b, L).key(1.1, b, L)
    return S


@sign('right')
def right_():
    S = Sign('right')
    up = H('1', (-0.01, 1.30, 0.29), mix((FWD, 1), (LEFT, 0.3)), mix((DOWN, 1), (LEFT, 0.4)))
    on = H('1', (-0.01, 1.24, 0.29), mix((FWD, 1), (LEFT, 0.3)), mix((DOWN, 1), (LEFT, 0.4)))
    seq(S, 0, 0.22, [up, on, on], LONE)
    return S


@sign('right_direction', 'SIGN_RIGHT__DIRECTION')
def right_dir():
    S = Sign('right (direction)')
    a = H('R', P('space', 0.03, 0.08, -0.03), mix((UP, 1), (FWD, 0.5)), mix((FWD, 1), (LEFT, 0.3)))
    b = at(a, x=-0.14)
    S.key(0, a).key(0.25, a).key(0.7, b).key(1.0, b)
    return S


@sign('read')
def read():
    S = Sign('read')
    # v3 review (wrist bent): the V's fingertips stop ~3 cm short of the left palm (they reached into it, and the hands'
    # separation then pushed the right hand into the chest); left palm further out
    L = H('flat', (0.05, 1.25, 0.32), mix((UP, 1), (FWD, 0.5)), mix((BACK, 1), (RIGHT, 0.4)))
    top = H('V', palm(L, 0.11) + np.array([-0.03, 0.02, -0.19]), mix((FWD, 1), (DOWN, 0.5), (LEFT, 0.2)), mix((DOWN, 1), (BACK, 0.5)))
    low = at(top, y=-0.10)
    seq(S, 0, 0.3, [top, low, top, low, low], L)
    return S


@sign('window')
def window():
    S = Sign('window')
    L = H('flat', (0.04, 1.20, 0.28), mix((LEFT, 0.0), (RIGHT, 1), (FWD, 0.3)), mix((BACK, 1), (UP, 0.4)))
    on = H('flat', (-0.04, 1.255, 0.28), mix((LEFT, 1), (FWD, 0.3)), mix((BACK, 1), (DOWN, 0.4)))
    up = at(on, y=0.07)
    seq(S, 0, 0.22, [on, up, on, up, on, on], L)
    return S


@sign('room')
def room():
    S = Sign('room')
    R0, L0 = pair('flat', 0.12, 1.24, 0.29, mix((FWD, 1), (UP, 0.3)), LEFT)
    R1 = H('flat', (-0.05, 1.24, 0.38), mix((LEFT, 1), (UP, 0.3)), BACK)
    L1 = H('flat', (0.05, 1.24, 0.22), mix((RIGHT, 1), (UP, 0.3)), FWD)
    S.key(0, R0, L0).key(0.3, R0, L0).key(0.8, R1, L1).key(1.1, R1, L1)
    return S


@sign('book')
def book():
    S = Sign('book')
    R0, L0 = pair('flat', 0.03, 1.25, 0.30, mix((FWD, 1), (UP, 0.6)), LEFT)
    R1, L1 = pair('flat', 0.08, 1.23, 0.28, mix((FWD, 1), (UP, 0.4)), mix((UP, 1), (LEFT, 0.3)))
    S.key(0, R0, L0).key(0.3, R0, L0).key(0.8, R1, L1).key(1.1, R1, L1)
    return S


@sign('close')
def close():
    S = Sign('close')
    R0, L0 = pair('flat', 0.18, 1.28, 0.27, mix((UP, 1), (FWD, 0.5)), mix((FWD, 1), (LEFT, 0.7)))
    R1, L1 = pair('flat', 0.03, 1.28, 0.31, mix((UP, 1), (FWD, 0.5)), mix((FWD, 1), (LEFT, 0.2)))
    S.key(0, R0, L0).key(0.25, R0, L0).key(0.6, R1, L1).key(0.95, R1, L1)
    return S


@sign('open')
def open_():
    S = Sign('open')
    R0, L0 = pair('flat', 0.03, 1.28, 0.31, mix((UP, 1), (FWD, 0.5)), mix((FWD, 1), (LEFT, 0.2)))
    R1, L1 = pair('flat', 0.17, 1.28, 0.27, mix((UP, 1), (FWD, 0.5)), mix((FWD, 1), (LEFT, 0.7)))
    S.key(0, R0, L0).key(0.25, R0, L0).key(0.6, R1, L1).key(0.95, R1, L1)
    return S


@sign('more')
def more():
    """Flat-O hands, fingertips tap together twice (Lifeprint MORE). v3 review: hand through the other hand. A flat O's
    fingertips point along its palm normal, so the palms face each other."""
    S = Sign('more')
    f, p = mix((FWD, 1), (UP, 0.45)), mix((LEFT, 1), (DOWN, 0.35))
    Ra, La = pair('flatO', 0.04, 1.30, 0.31, f, p, tip='Middle4')
    Rb, Lb = pair('flatO', 0.006, 1.30, 0.31, f, p, tip='Middle4')
    S.key(0, Ra, La).key(0.2, Rb, Lb).key(0.38, Ra, La).key(0.56, Rb, Lb).key(0.9, Rb, Lb)
    return S


@sign('most')
def most():
    S = Sign('most')
    L = H('A', (0.04, 1.20, 0.29), mix((FWD, 1), (RIGHT, 0.2)), mix((RIGHT, 1), (DOWN, 0.2)))
    lo = H('A', (-0.02, 1.15, 0.30), mix((FWD, 1), (LEFT, 0.2)), LEFT)
    hi = H('A', (-0.03, 1.33, 0.30), mix((FWD, 1), (LEFT, 0.2), (UP, 0.3)), LEFT)
    S.key(0, lo, L).key(0.2, lo, L).key(0.55, hi, L).key(0.9, hi, L)
    return S


@sign('every')
def every():
    S = Sign('every')
    L = H('A', (0.04, 1.20, 0.29), mix((FWD, 1), (RIGHT, 0.2)), mix((RIGHT, 1), (DOWN, 0.2)))
    hi = H('A', (-0.015, 1.25, 0.30), mix((FWD, 1), (LEFT, 0.2)), LEFT)
    lo = at(hi, y=-0.05)
    seq(S, 0, 0.22, [hi, lo, hi, lo, lo], L)
    return S


@sign('welcome')
def welcome():
    S = Sign('welcome')
    a = H('flat', P('space', -0.06, -0.03, 0.06), mix((FWD, 1), (RIGHT, 0.4)), UP)
    b = H('flat', P('stomach', -0.02, 0.06, 0.12), mix((FWD, 1), (LEFT, 0.6)), UP)
    S.key(0, a).key(0.25, a).key(0.75, b).key(1.05, b)
    return S


@sign('what_rhetorical', 'SIGN_WHAT__RHETORICAL_WHAT')
def what_rh():
    S = Sign('what (rhetorical)', brows='down')
    R, L = pair('5', 0.14, 1.20, 0.30, mix((FWD, 1), (LEFT, 0.35), (UP, 0.15)), mix((UP, 1), (LEFT, 0.2)))
    t = 0.0
    for k in range(5):
        dx = 0.022 * (1 if k % 2 else -1) if 0 < k < 4 else 0.0
        S.key(t, at(R, x=dx), at(L, x=dx))
        t += 0.17
    S.key(t + 0.25, R, L)
    return S


@sign('shop', 'SIGN_SHOP__GOING_TO_STORE_TO_BUY_GOODS')
def shop():
    """STORE = the SELL movement (v3 review: wrists looked fractured -- same fix as SELL)."""
    from signs_b2 import _sell_pair
    S = Sign('store')
    R0, L0 = _sell_pair(0)
    R1, L1 = _sell_pair(1)
    S.key(0, R0, L0).key(0.22, R1, L1).key(0.42, R0, L0).key(0.64, R1, L1).key(0.84, R0, L0).key(1.04, R1, L1)
    S.key(1.3, R1, L1)
    return S


@sign('meet_many', 'SIGN_MEET__TO_MEET_MANY_PEOPLE')
def meet_many():
    S = Sign('meet (many people)')
    R0, L0 = pair('5', 0.16, 1.27, 0.30, mix((UP, 1), (FWD, 0.5)), mix((LEFT, 1), (BACK, 0.2)))
    R1, L1 = pair('5', 0.05, 1.27, 0.31, mix((UP, 1), (FWD, 0.5)), mix((LEFT, 1), (BACK, 0.2)))
    S.key(0, R0, L0).key(0.25, R0, L0).key(0.6, R1, L1).key(0.95, R1, L1)
    return S


@sign('thanks')
def thanks():
    S = Sign('thank you')
    on = H('flat', P('chin', -0.005, -0.005, 0.015), mix((UP, 1), (LEFT, 0.25)), BACK, tip='Middle4')
    off = H('flat', P('chin', -0.03, -0.12, 0.20), mix((UP, 0.6), (FWD, 1)), mix((UP, 1), (BACK, 0.6)))
    S.key(0, at(on, z=0.03)).key(0.2, on).key(0.4, on).key(0.85, off).key(1.15, off)
    return S


@sign('tomorrow')
def tomorrow():
    S = Sign('tomorrow')
    on = H('A', P('cheek', -0.035, -0.01, 0.0), mix((UP, 1), (FWD, 0.5)), mix((LEFT, 1), (BACK, 0.2)), tip='Thumb4')
    # v3 review ("wrong movement"): a clear arc forward from the cheek, the thumb turning to point forward
    off = H('A', on.at + np.array([-0.04, -0.05, 0.17]), mix((UP, 0.35), (FWD, 1)), mix((LEFT, 1), (DOWN, 0.2)), tip='Thumb4')
    S.key(0, on).key(0.25, on).key(0.65, off).key(0.95, off)
    return S


@sign('tell')
def tell():
    S = Sign('tell')
    on = H('1', P('chin', -0.01, -0.005, 0.035), mix((UP, 1), (LEFT, 0.3), (FWD, 0.2)), mix((BACK, 1), (LEFT, 0.5)), tip='Index4')
    off = H('1', P('chin', -0.03, -0.08, 0.19), mix((FWD, 1), (UP, 0.3)), mix((UP, 1), (LEFT, 0.3)))
    S.key(0, on).key(0.25, on).key(0.65, off).key(0.95, off)
    return S


@sign('speak')
def speak():
    S = Sign('speak')
    on = H('1', P('chin', -0.01, 0.0, 0.02), mix((UP, 1), (LEFT, 0.3)), mix((LEFT, 1), (BACK, 0.6)), tip='Index2')
    seq(S, 0, 0.2, [on, at(on, z=0.06, y=-0.01), on, at(on, z=0.06, y=-0.01), at(on, z=0.06, y=-0.01)])
    return S


@sign('watch')
def watch():
    S = Sign('watch')
    a = H('V', P('eyes', -0.035, -0.02, 0.07), mix((FWD, 1), (LEFT, 0.2)), mix((DOWN, 1), (LEFT, 0.2)))
    b = at(a, z=0.14, y=-0.06)
    S.key(0, a).key(0.3, a).key(0.75, b).key(1.05, b)
    return S


@sign('look')
def look():
    return watch()


@sign('walk')
def walk():
    S = Sign('walk')
    R, L = pair('flat', 0.08, 1.18, 0.29, mix((FWD, 1), (UP, 0.0)), DOWN)
    Rf = H('flat', np.add(R.at, (0, 0.01, 0.06)), mix((FWD, 1), (DOWN, 0.4)), mix((DOWN, 1), (BACK, 0.4)))
    Lf = H('flat', np.add(L.at, (0, 0.01, 0.06)), mix((FWD, 1), (DOWN, 0.4)), mix((DOWN, 1), (BACK, 0.4)))
    S.key(0, Rf, L).key(0.25, R, Lf).key(0.5, Rf, L).key(0.75, R, Lf).key(1.0, R, L)
    return S


@sign('sit')
def sit():
    S = Sign('sit')
    L = H('H', (0.05, 1.20, 0.28), mix((FWD, 1), (RIGHT, 0.4)), DOWN)
    on = H('bentV', palm(L, 0.09) + np.array([-0.02, 0.035, -0.02]), mix((FWD, 1), (LEFT, 0.4)), DOWN)
    S.key(0, at(on, y=0.06), L).key(0.25, at(on, y=0.06), L).key(0.5, on, L).key(0.85, on, L)
    return S


@sign('sleep')
def sleep():
    S = Sign('sleep')
    a = H('5', P('eyes', -0.01, 0.0, 0.07), mix((UP, 1), (LEFT, 0.2)), BACK)
    b = H('flatO', P('chin', -0.01, -0.02, 0.09), mix((UP, 0.6), (LEFT, 0.3), (FWD, 0.3)), BACK)
    S.key(0, a).key(0.25, a).key(0.8, b, head=(10, 0, 0)).key(1.15, b, head=(10, 0, 0))
    return S


@sign('drive')
def drive():
    S = Sign('drive')
    R, L = pair('S', 0.11, 1.25, 0.32, mix((UP, 1), (FWD, 0.5)), mix((LEFT, 1), (BACK, 0.3)))
    seq(S, 0, 0.3, [(R, L), (at(R, y=0.04), at(L, y=-0.04)), (at(R, y=-0.04), at(L, y=0.04)), (R, L), (R, L)])
    S.keys = [(t, r[0], r[1], e, h) for (t, r, _, e, h) in S.keys]
    return S


@sign('use')
def use():
    S = Sign('use')
    c = np.asarray(LS.at) + np.array([-0.01, 0.06, 0.0])
    mk = lambda cx, sz: H('U', c + [0.03 * cx, 0.0, 0.03 * sz], mix((UP, 1), (FWD, 0.5)), mix((FWD, 1), (LEFT, 0.5)))
    t = circle(S, 0, 8, 0.6, mk, turns=2, L=LS)
    S.key(t + 0.2, mk(1, 0), LS)
    return S


@sign('try')
def try_():
    S = Sign('try')
    R0, L0 = pair('S', 0.12, 1.25, 0.25, mix((UP, 1), (FWD, 0.5)), mix((FWD, 1), (LEFT, 0.6)))
    R1, L1 = pair('S', 0.13, 1.19, 0.36, mix((UP, 0.5), (FWD, 1)), mix((FWD, 1), (LEFT, 0.6), (DOWN, 0.5)))
    S.key(0, R0, L0).key(0.25, R0, L0).key(0.65, R1, L1).key(0.95, R1, L1)
    return S


@sign('visit')
def visit():
    S = Sign('visit')
    t = 0.0
    for k in range(9):
        a = k / 8 * 2 * np.pi * 2
        R = H('V', (-0.11 + 0.03 * np.sin(a), 1.27 + 0.03 * np.cos(a), 0.30), mix((UP, 1), (FWD, 0.4)), mix((BACK, 1), (LEFT, 0.2)))
        L = H('V', (0.11 + 0.03 * np.sin(a + np.pi), 1.27 + 0.03 * np.cos(a + np.pi), 0.30), mix((UP, 1), (FWD, 0.4)),
              mix((BACK, 1), (RIGHT, 0.2)))
        S.key(t, R, L)
        t += 0.12
    S.key(t + 0.15, R, L)
    return S


@sign('take')
def take():
    S = Sign('take')
    a = H('5', P('space', 0.02, 0.0, 0.08), mix((FWD, 1), (UP, 0.3)), mix((DOWN, 1), (LEFT, 0.3)))
    b = H('S', P('space', 0.0, 0.03, -0.06), mix((UP, 1), (FWD, 0.4)), mix((BACK, 1), (LEFT, 0.3)))
    S.key(0, a).key(0.25, a).key(0.65, b).key(0.95, b)
    return S


@sign('turn', 'SIGN_TURN__TURN_AROUND')
def turn():
    S = Sign('turn around')
    c = np.array(P('space', 0.03, 0.04, -0.02))
    # v3 review (arm through the body, wrist bent): index down-forward (not straight down from a level forearm), the
    # circle further out in front
    c = c + np.array([0.0, -0.02, 0.05])
    mk = lambda cx, sz: H('1', c + [0.04 * cx, 0.0, 0.04 * sz], mix((DOWN, 1), (FWD, 1.1), (LEFT, 0.15)),
                          mix((BACK, 1), (LEFT, 0.4), (DOWN, 0.3)))
    t = circle(S, 0, 8, 0.7, mk, turns=1.5)
    S.key(t + 0.2, mk(-1, 0))
    return S

"""Avatar vocabulary v4, phase 1 (part 2): two-hand and neutral-space signs. Conventions as signs_v4_p1.py."""
import numpy as np

from signkit import Sign, H, P, mix, fixed, UP, DOWN, FWD, BACK, LEFT, RIGHT
from v4kit import feasible as F, feasible_left as FL
from signs_b2 import palm
from signs_v4_p1 import v4, at, shake, LF, HS


def pair(shape, x, y, z, f, p, **kw):
    """Mirrored right / left keys; f, p given for the right hand."""
    fx, px = np.array(f, float), np.array(p, float)
    m = np.array([-1.0, 1, 1])
    return H(shape, (-x, y, z), fx, px, **kw), H(shape, (x, y, z), fx * m, px * m, **kw)


def mirror_dir(d):
    return np.asarray(d, float) * np.array([-1.0, 1, 1])


# ---------------------------------------------------------------- modals / negation (two hands)
@v4('can', ['can', 'could', 'able', 'possible'], ['CAN'], 'can, be able to', LF + 'c/can.htm')
def can():
    """Both S hands, palms down, move down together once, firmly."""
    S = Sign('can')
    R0, L0 = pair('S', 0.10, 1.33, 0.30, mix((FWD, 1), (LEFT, 0.25)), DOWN)
    R1, L1 = pair('S', 0.10, 1.245, 0.31, mix((FWD, 1), (LEFT, 0.25), (DOWN, 0.15)), DOWN)
    S.key(0, R0, L0).key(0.22, R0, L0).key(0.45, R1, L1).key(0.8, R1, L1)
    return S


@v4('cant', ["can't", 'cant', 'cannot', 'can not', "couldn't", 'couldnt'], ["CAN'T"], 'cannot', LF + 'c/cant.htm')
def cant():
    """Index fingers, palms down; the right index strikes down past the tip of the still left index. Head shake."""
    S = Sign('cant')
    L = H('1', (0.04, 1.24, 0.29), mix((FWD, 1), (RIGHT, 0.45)), mix((DOWN, 1), (RIGHT, 0.2)))
    tipL = np.asarray(L.at) + np.asarray(L.f) * 0.17
    f, p = mix((FWD, 1), (LEFT, 0.35)), mix((DOWN, 1), (LEFT, 0.2))
    hi = H('1', tipL + (-0.01, 0.08, 0.02), f, p, tip='Index3')
    lo = H('1', tipL + (-0.01, -0.035, 0.03), f, mix((DOWN, 1), (BACK, 0.2)), tip='Index3')
    S.key(0, hi, L).key(0.2, hi, L).key(0.38, lo, L, head=(0, 10, 0))
    shake(S, 0.55, lo, L, n=3, deg=10)
    return S


@v4('dont', ["don't", 'dont', 'do not', "doesn't", 'doesnt', "didn't", 'didnt'], ["DON'T"],
    "don't (emphatic negation)", LF + 'd/dont.htm')
def dont():
    """Flat hands crossed in front of the chest, palms down; they sweep apart and down. Head shake."""
    S = Sign('dont')
    R0 = H('flat', (0.04, 1.32, 0.30), mix((FWD, 1), (LEFT, 0.5)), mix((DOWN, 1), (FWD, 0.15)))
    L0 = H('flat', (-0.04, 1.29, 0.29), mix((FWD, 1), (RIGHT, 0.5)), mix((DOWN, 1), (FWD, 0.15)))
    R1, L1 = pair('flat', 0.18, 1.25, 0.30, mix((FWD, 1), (LEFT, 0.15)), mix((DOWN, 1), (FWD, 0.25)))
    S.key(0, R0, L0).key(0.22, R0, L0).key(0.5, R1, L1, head=(0, 10, 0))
    shake(S, 0.65, R1, L1, n=3, deg=10)
    return S


@v4('not_yet', ['not yet'], ['NOT-YET'], 'not yet', LF + 'n/not-yet.htm')
def not_yet():
    """Flat hand at the right side, arm hanging, palm back, fingers down; flaps backward twice from the wrist.
    Mouth TH, slight head shake."""
    S = Sign('not yet')
    S.face = {'viseme_TH': 0.7}
    a = F(H('flat', (-0.20, 1.08, 0.24), mix((DOWN, 1), (FWD, 0.3)), mix((BACK, 1), (DOWN, 0.3)), tip='Middle1'), max_deg=40)
    b = F(H('flat', (-0.20, 1.09, 0.15), mix((DOWN, 1), (FWD, 0.1)), mix((BACK, 1), (DOWN, 0.1)), tip='Middle1'), max_deg=40)
    S.key(0, a).key(0.25, a, head=(0, 6, 0)).key(0.42, b, head=(0, -6, 0)).key(0.6, a, head=(0, 6, 0))
    S.key(0.78, b, head=(0, -6, 0)).key(0.95, a, head=(0, 0, 0)).key(1.25, a)
    return S


# ---------------------------------------------------------------- pointing / relations
@v4('that', ['that'], ['THAT'], 'that (generic)', LF + 't/that.htm')
def that():
    """Left flat hand palm up; the right Y hand, palm down, comes down onto it once."""
    S = Sign('that')
    L = H('flat', (0.05, 1.22, 0.28), mix((FWD, 1), (RIGHT, 0.55)), UP)
    spot = palm(L, 0.07)
    on = H('Y', spot + (0, 0.022, 0), mix((FWD, 1), (LEFT, 0.4)), DOWN, tip='Middle1')
    S.key(0, at(on, y=0.09), L).key(0.2, at(on, y=0.09), L).key(0.42, on, L).key(0.8, on, L)
    return S


@v4('also', ['also', 'too', 'as well'], ['ALSO'], 'also, too', LF + 'a/also.htm')
def also():
    """Index fingers side by side, pointing forward, palms down; they touch, separate, move left and touch again."""
    S = Sign('also')

    def k(x, gap):
        R = H('1', (x - gap, 1.26, 0.33), mix((FWD, 1), (LEFT, 0.1)), mix((DOWN, 1), (LEFT, 0.3)))
        L = H('1', (x + gap, 1.26, 0.33), mix((FWD, 1), (RIGHT, 0.1)), mix((DOWN, 1), (RIGHT, 0.3)))
        return R, L
    a, b, c, d = k(-0.06, 0.018), k(-0.03, 0.05), k(0.02, 0.05), k(0.04, 0.018)
    S.key(0, *b).key(0.2, *a).key(0.38, *b).key(0.58, *c).key(0.76, *d).key(1.05, *d)
    return S


@v4('with', ['with', 'together with'], ['WITH'], 'with', LF + 'w/with.htm')
def with_():
    """A hands, palms facing each other, come together in front of the body."""
    S = Sign('with')
    R0, L0 = pair('A', 0.11, 1.25, 0.30, mix((FWD, 1), (UP, 0.35)), LEFT)
    R1, L1 = pair('A', 0.03, 1.25, 0.31, mix((FWD, 1), (UP, 0.35)), LEFT)
    S.key(0, R0, L0).key(0.2, R0, L0).key(0.5, R1, L1).key(0.85, R1, L1)
    return S


@v4('about', ['about'], ['ABOUT'], 'about (concerning)', LF + 'a/about.htm')
def about():
    """Left flat O, fingertips to the right; the right index circles around the fingertips."""
    S = Sign('about')
    L = H('flatO', (0.07, 1.25, 0.28), mix((FWD, 1), (UP, 0.35)), mix((RIGHT, 1), (FWD, 0.25)))
    c = np.array([-0.025, 1.27, 0.35])
    ref = F(H('1', c, mix((LEFT, 1), (FWD, 0.8)), mix((DOWN, 1), (BACK, 0.2)), tip='Index4'))
    f, p = ref.f, ref.p
    t = 0.0
    for k in range(9):
        a = k / 8 * 2 * np.pi
        S.key(t, H('1', c + (0, 0.04 * np.cos(a), 0.04 * np.sin(a)), f, p, tip='Index4'), L)
        t += 0.11 if k else 0.25
    S.key(t + 0.2, H('1', c + (0, 0.04, 0), f, p, tip='Index4'), L)
    return S


# ---------------------------------------------------------------- time
@v4('later', ['later', 'after a while'], ['LATER'], 'later', LF + 'l/later.htm')
def later():
    """Left flat hand upright, palm right; the right L hand's thumb tip on the left palm, index up, pivots forward."""
    S = Sign('later')
    L = fixed(H('flat', (0.05, 1.22, 0.29), mix((UP, 1), (FWD, 0.35), (RIGHT, 0.1)), mix((RIGHT, 1), (BACK, 0.1))))
    spot = palm(L, 0.075) + np.array([-0.012, 0, 0])
    up = H('L', spot, mix((UP, 1), (FWD, 0.1)), mix((FWD, 1), (LEFT, 0.25)), tip='Thumb4')
    fwd = H('L', spot, mix((FWD, 1), (UP, 0.25)), mix((DOWN, 1), (LEFT, 0.2)), tip='Thumb4')
    S.key(0, at(up, x=-0.04), L).key(0.2, up, L).key(0.32, up, L).key(0.7, fwd, L).key(1.0, fwd, L)
    return S


@v4('night', ['night'], ['NIGHT'], 'night', LF + 'n/night.htm')
def night():
    """Left forearm across the body, palm down (horizon); the right bent hand rests its wrist on the back of the left
    hand, fingers down over it (the sun gone down)."""
    S = Sign('night')
    L = H('flat', (-0.01, 1.20, 0.30), mix((RIGHT, 1), (FWD, 0.35)), DOWN)
    up = H('flat', (-0.02, 1.27, 0.29), mix((FWD, 1), (UP, 0.3), (LEFT, 0.2)), mix((DOWN, 1), (BACK, 0.25)))
    dn = H('bentB', (-0.02, 1.25, 0.29), mix((FWD, 1), (DOWN, 0.55), (LEFT, 0.2)), mix((DOWN, 1), (BACK, 0.5)))
    S.key(0, up, L).key(0.25, up, L).key(0.6, dn, L).key(1.05, dn, L)
    return S


@v4('next', ['next'], ['NEXT'], 'next', LF + 'n/next.htm')
def next_():
    """Left flat hand palm in, fingers right; the right flat hand behind it arcs up over it to the front."""
    S = Sign('next')
    L = fixed(H('flat', (0.06, 1.24, 0.31), mix((RIGHT, 1), (UP, 0.25)), mix((BACK, 1), (RIGHT, 0.2))))
    a = H('flat', (-0.06, 1.24, 0.25), mix((LEFT, 1), (UP, 0.25), (FWD, 0.2)), mix((BACK, 1), (LEFT, 0.3)))
    top = H('flat', (-0.06, 1.32, 0.31), mix((LEFT, 1), (UP, 0.15), (FWD, 0.2)), mix((BACK, 0.6), (DOWN, 1)))
    b = H('flat', (-0.06, 1.25, 0.38), mix((LEFT, 1), (UP, 0.25), (FWD, 0.2)), mix((BACK, 1), (LEFT, 0.3)))
    S.key(0, a, L).key(0.2, a, L).key(0.42, top, L).key(0.62, b, L).key(0.95, b, L)
    return S


@v4('last', ['last', 'final', 'finally'], ['LAST'], 'last, final', LF + 'l/last.htm')
def last():
    """I hands; the right little finger comes down and strikes off the tip of the left little finger."""
    S = Sign('last')
    L = H('I', (0.03, 1.24, 0.33), mix((FWD, 1), (RIGHT, 0.3), (UP, 0.3)), mix((BACK, 0.4), (RIGHT, 1)))
    tipL = np.asarray(L.at) + mix((FWD, 1), (RIGHT, 0.3), (UP, 0.3)) * 0.075 + np.array([0, 0.03, 0])
    f, p = mix((FWD, 1), (LEFT, 0.2), (UP, 0.2)), mix((LEFT, 1), (BACK, 0.3))
    hi = H('I', tipL + (0, 0.07, 0.0), f, p, tip='Pinky4')
    lo = H('I', tipL + (0, -0.04, 0.03), f, p, tip='Pinky4')
    S.key(0, hi, L).key(0.25, hi, L).key(0.45, lo, L).key(0.8, lo, L)
    return S


@v4('before', ['before', 'earlier', 'prior'], ['BEFORE'], 'before (in time)', HS + '177/')
def before():
    """Left flat hand in front, palm toward the signer; the right flat hand, palm in, starts at the left palm and moves
    back toward the body."""
    S = Sign('before')
    L = FL(H('flat', (0.06, 1.33, 0.35), mix((UP, 1), (RIGHT, 0.45), (FWD, 0.15)), mix((BACK, 1), (RIGHT, 0.3)),
             tip='Middle1'))
    a = F(H('flat', (0.02, 1.33, 0.31), mix((UP, 1), (LEFT, 0.45), (FWD, 0.15)), mix((BACK, 1), (LEFT, 0.3)),
            tip='Middle1'))
    b = F(H('flat', (-0.02, 1.33, 0.20), mix((UP, 1), (LEFT, 0.45), (FWD, 0.15)), mix((BACK, 1), (LEFT, 0.3)),
            tip='Middle1'))
    S.key(0, at(a, z=0.03), L).key(0.2, a, L).key(0.32, a, L).key(0.65, b, L).key(0.95, b, L)
    return S


@v4('after', ['after', 'afterward', 'afterwards'], ['AFTER'], 'after', LF + 'a/after.htm')
def after():
    """Left flat hand palm down, fingers right; the right flat hand, little-finger edge down, slides forward over the
    back of the left hand and off its fingers."""
    S = Sign('after')
    L = H('flat', (0.06, 1.23, 0.33), mix((RIGHT, 1), (FWD, 0.4)), DOWN)
    f, p = mix((FWD, 1), (LEFT, 0.2)), mix((LEFT, 1), (DOWN, 0.15))
    a = H('flat', palm(L, 0.04) + (0.0, 0.02, -0.035), f, p)
    b = H('flat', palm(L, 0.04) + (-0.02, 0.025, 0.11), f, p)
    S.key(0, at(a, y=0.04), L).key(0.2, a, L).key(0.6, b, L).key(0.9, b, L)
    return S


@v4('still', ['still'], ['STILL'], 'still, continuing', LF + 's/still.htm')
def still():
    """Y hands palm down near the body arch forward and down, then up."""
    S = Sign('still')
    a = pair('Y', 0.12, 1.26, 0.25, mix((FWD, 1), (LEFT, 0.2)), DOWN)
    m = pair('Y', 0.12, 1.20, 0.33, mix((FWD, 1), (LEFT, 0.2), (DOWN, 0.1)), DOWN)
    b = pair('Y', 0.12, 1.24, 0.40, mix((FWD, 1), (LEFT, 0.2), (UP, 0.1)), DOWN)
    S.key(0, *a).key(0.2, *a).key(0.45, *m).key(0.7, *b).key(1.0, *b)
    return S


# ---------------------------------------------------------------- mind / feelings
@v4('remember', ['remember', 'remembered', 'recall'], ['REMEMBER'], 'remember', HS + '1797/')
def remember():
    """10 hand, thumb at the forehead; moves down onto the thumb of the left 10 hand."""
    S = Sign('remember')
    L = H('10', (0.04, 1.20, 0.29), mix((FWD, 1), (RIGHT, 0.3)), mix((RIGHT, 1), (DOWN, 0.1)))
    tipL = np.asarray(L.at) + np.array([-0.01, 0.075, 0.035])
    head = F(H('10', P('temple', -0.012, 0.0, 0.03), mix((FWD, 1), (UP, 0.35)), mix((LEFT, 1), (BACK, 0.1)),
               tip='Thumb4'))
    on = F(H('10', tipL + (0, 0.015, 0), mix((FWD, 1), (LEFT, 0.2)), mix((LEFT, 1), (DOWN, 0.2)), tip='Thumb4'))
    S.key(0, at(head, z=0.04), L).key(0.2, head, L).key(0.32, head, L).key(0.75, on, L).key(1.05, on, L)
    return S


@v4('agree', ['agree', 'agreed'], ['AGREE'], 'agree (THINK + SAME)', HS + '54/')
def agree():
    """Index at the temple (THINK), then down beside the left index: both index fingers side by side, palms down.
    Head nod."""
    S = Sign('agree')
    head = F(H('1', P('temple', -0.005, 0.0, 0.015), mix((LEFT, 1), (UP, 0.4), (FWD, 0.2)), mix((BACK, 1), (LEFT, 0.2)),
               tip='Index4'))
    R1, L1 = pair('1', 0.018, 1.26, 0.34, mix((FWD, 1), (LEFT, 0.05)), mix((DOWN, 1), (LEFT, 0.3)))
    Lw = H('1', (0.07, 1.26, 0.34), mix((FWD, 1), (RIGHT, 0.05)), mix((DOWN, 1), (RIGHT, 0.3)))
    S.key(0, at(head, x=-0.03), Lw).key(0.2, head, Lw).key(0.3, head, Lw).key(0.75, R1, L1, head=(8, 0, 0))
    S.key(0.95, R1, L1, head=(0, 0, 0)).key(1.15, R1, L1, head=(7, 0, 0)).key(1.4, R1, L1)
    return S


@v4('disagree', ['disagree', 'disagreed'], ['DISAGREE'], 'disagree (THINK + OPPOSITE)', HS + '584/')
def disagree():
    """Index at the temple (THINK), then both index fingers point at each other and pull apart. Slight head shake."""
    S = Sign('disagree')
    head = F(H('1', P('temple', -0.005, 0.0, 0.015), mix((LEFT, 1), (UP, 0.4), (FWD, 0.2)), mix((BACK, 1), (LEFT, 0.2)),
               tip='Index4'))
    R1, L1 = pair('1', 0.045, 1.26, 0.32, mix((LEFT, 1), (FWD, 0.9)), mix((DOWN, 1), (LEFT, 0.2)))
    R2, L2 = pair('1', 0.16, 1.25, 0.32, mix((FWD, 1), (LEFT, 0.55)), mix((DOWN, 1), (LEFT, 0.2)))
    Lw = at(L1, x=0.05)
    S.key(0, at(head, x=-0.03), Lw).key(0.2, head, Lw).key(0.3, head, Lw).key(0.7, R1, L1)
    S.key(1.0, R2, L2, head=(0, 7, 0)).key(1.15, R2, L2, head=(0, -7, 0)).key(1.3, R2, L2, head=(0, 0, 0))
    S.key(1.5, R2, L2)
    return S


@v4('happen', ['happen', 'happened', 'happens', 'occur'], ['HAPPEN'], 'happen', LF + 'h/happen.htm')
def happen():
    """Both index fingers pointing forward, palms up; the hands roll over to palms down."""
    S = Sign('happen')
    R0, L0 = pair('1', 0.10, 1.26, 0.30, mix((FWD, 1), (LEFT, 0.25)), mix((UP, 1), (LEFT, 0.2)))
    R1, L1 = pair('1', 0.10, 1.26, 0.32, mix((FWD, 1), (LEFT, 0.25)), mix((DOWN, 1), (LEFT, 0.2)))
    S.key(0, R0, L0).key(0.25, R0, L0).key(0.6, R1, L1).key(0.95, R1, L1)
    return S


@v4('problem', ['problem', 'problems', 'trouble'], ['PROBLEM'], 'problem', LF + 'p/problem.htm')
def problem():
    """Bent-V hands, knuckles back to back in front of the chest, palms in; they twist in opposite directions."""
    S = Sign('problem')

    def k(a):
        fR = mix((LEFT, 0.8), (UP, 0.6 + np.sin(a)), (FWD, 0.3))
        R = H('bentV', (-0.065, 1.27 - 0.015 * np.sin(a), 0.30), fR, mix((BACK, 1), (LEFT, 0.3)))
        fL = mix((RIGHT, 0.8), (UP, 0.6 - np.sin(a)), (FWD, 0.3))
        L = H('bentV', (0.065, 1.27 + 0.015 * np.sin(a), 0.30), fL, mix((BACK, 1), (RIGHT, 0.3)))
        return R, L
    t = 0.0
    for a in (0, 0.5, -0.5, 0.5, -0.5, 0):
        S.key(t, *k(a))
        t += 0.22 if t else 0.25
    S.key(t + 0.2, *k(0))
    return S


@v4('worry', ['worry', 'worried', 'worrying', 'anxious'], ['WORRY'], 'worry', LF + 'w/worry.htm')
def worry():
    """Flat hands, palms angled toward each other in front of the face, circle alternately (down, forward, up, back)."""
    S = Sign('worry')
    S.face = {'browInnerUp': 0.6, 'mouthFrownLeft': 0.3, 'mouthFrownRight': 0.3}

    def k(a):
        fR, pR = mix((UP, 1), (FWD, 0.8), (LEFT, 0.25)), mix((LEFT, 1), (BACK, 0.4))
        R = H('flat', (-0.10, 1.25 + 0.03 * np.cos(a), 0.29 + 0.03 * np.sin(a)), fR, pR)
        b = a + np.pi
        L = H('flat', (0.10, 1.25 + 0.03 * np.cos(b), 0.29 + 0.03 * np.sin(b)), mirror_dir(fR), mirror_dir(pR))
        return R, L
    t = 0.0
    for i in range(13):
        S.key(t, *k(i / 6 * 2 * np.pi))
        t += 0.1 if t else 0.25
    S.key(t + 0.2, *k(0))
    return S


@v4('careful', ['careful', 'be careful', 'carefully', 'take care'], ['CAREFUL'], 'be careful, take care',
    LF + 'c/careful.htm')
def careful():
    """K hands, right stacked on the left; the right taps down on the left twice."""
    S = Sign('careful')
    L = H('K', (0.02, 1.23, 0.34), mix((FWD, 1), (RIGHT, 0.3)), mix((RIGHT, 1), (DOWN, 0.2)))
    on = H('K', (-0.02, 1.275, 0.34), mix((FWD, 1), (LEFT, 0.3)), mix((LEFT, 1), (DOWN, 0.2)))
    up = at(on, y=0.045)
    S.key(0, up, L).key(0.2, on, L).key(0.38, up, L).key(0.56, on, L).key(0.9, on, L)
    return S


@v4('fun', ['fun'], ['FUN'], 'fun', LF + 'f/fun.htm')
def fun():
    """Right H fingertips touch the nose, then come down onto the back of the left H fingers."""
    S = Sign('fun')
    L = H('H', (0.03, 1.21, 0.29), mix((FWD, 1), (RIGHT, 0.55)), DOWN)
    tipL = np.asarray(L.at) + np.asarray(L.f) * 0.09 + np.array([0, 0.025, 0])
    nose = F(H('H', P('nose', -0.005, 0.0, 0.012), mix((UP, 1), (LEFT, 0.6), (BACK, 0.3)), mix((BACK, 1), (DOWN, 0.2)),
               tip='Middle4'))
    on = F(H('H', tipL, mix((FWD, 1), (LEFT, 0.4), (DOWN, 0.3)), DOWN, tip='Middle3'))
    S.key(0, at(nose, z=0.04), L).key(0.2, nose, L).key(0.32, nose, L).key(0.7, on, L).key(1.0, on, L)
    return S


@v4('hope', ['hope', 'hoping', 'hoped'], ['HOPE'], 'hope', LF + 'h/hope.htm')
def hope():
    """Index at the forehead, then flat hands face each other beside the head (right high, left lower in front);
    the fingers bend twice."""
    S = Sign('hope')
    head = F(H('1', P('forehead', -0.035, 0.0, 0.012), mix((UP, 1), (LEFT, 0.4), (BACK, 0.3)),
               mix((BACK, 1), (LEFT, 0.3)), tip='Index4'))
    Ra = H('flat', (-0.18, 1.38, 0.26), mix((UP, 1), (FWD, 0.35)), mix((LEFT, 1), (FWD, 0.2)))
    Rb = H('bentB', (-0.18, 1.38, 0.26), mix((UP, 1), (FWD, 0.35)), mix((LEFT, 1), (FWD, 0.2)))
    La = H('flat', (0.02, 1.21, 0.31), mix((UP, 1), (FWD, 0.7)), mix((RIGHT, 1), (BACK, 0.1)))
    Lb = H('bentB', (0.02, 1.21, 0.31), mix((UP, 1), (FWD, 0.7)), mix((RIGHT, 1), (BACK, 0.1)))
    Ld = at(La, y=-0.10, z=-0.02)
    S.key(0, at(head, z=0.04), Ld).key(0.2, head, Ld).key(0.32, head, Ld).key(0.8, Ra, La).key(0.98, Rb, Lb).key(1.16, Ra, La)
    S.key(1.34, Rb, Lb).key(1.52, Ra, La).key(1.8, Ra, La)
    return S


@v4('maybe', ['maybe', 'perhaps', 'might', 'possibly'], ['MAYBE'], 'maybe', LF + 'm/maybe.htm')
def maybe():
    """Flat hands palms up, fingers forward; they rise and fall alternately (a see-saw)."""
    S = Sign('maybe')

    def k(d):
        R, L = pair('flat', 0.12, 1.26, 0.29, mix((FWD, 1), (LEFT, 0.25)), UP)
        return at(R, y=d), at(L, y=-d)
    t = 0.0
    for d in (0, 0.035, -0.035, 0.035, -0.035, 0):
        S.key(t, *k(d))
        t += 0.2 if t else 0.25
    S.key(t + 0.2, *k(0))
    return S


@v4('wonderful', ['wonderful', 'great', 'amazing', 'awesome', 'excellent'], ['WONDERFUL'], 'wonderful, great',
    LF + 'w/wonderful.htm')
def wonderful():
    """5 hands, palms forward, fingers up, push forward twice."""
    S = Sign('wonderful')
    S.face = {'mouthSmileLeft': 0.4, 'mouthSmileRight': 0.4, 'browInnerUp': 0.3}
    a = pair('5', 0.14, 1.28, 0.27, mix((UP, 1), (FWD, 0.25), (RIGHT, 0.1)), mix((FWD, 1), (LEFT, 0.1)))
    b = pair('5', 0.15, 1.30, 0.34, mix((UP, 1), (FWD, 0.3), (RIGHT, 0.1)), mix((FWD, 1), (LEFT, 0.1)))
    S.key(0, *a).key(0.2, *a).key(0.38, *b).key(0.56, *a).key(0.74, *b).key(1.05, *b)
    return S


# ---------------------------------------------------------------- communication
@v4('whats_up', ["what's up", 'whats up', 'sup', "what's new", 'whats new'], ["WHAT'S-UP"], "what's up",
    LF + 'w/whats-up.htm')
def whats_up():
    """Open-8 hands (middle fingers bent), middle fingertips near the chest; the hands flip up and out, palms up."""
    S = Sign('whats up')
    S.brows = 'wh'
    a = pair('open8', 0.075, 1.19, 0.24, mix((UP, 1), (LEFT, 0.35), (FWD, 0.2)), mix((BACK, 1), (DOWN, 0.2)))
    b = pair('open8', 0.14, 1.24, 0.32, mix((FWD, 1), (UP, 0.5), (LEFT, 0.15)), mix((UP, 1), (BACK, 0.3)))
    S.key(0, *a).key(0.25, *a).key(0.6, *b).key(0.95, *b)
    return S


@v4('sign', ['sign', 'signs', 'signing'], ['SIGN'], 'sign, sign language', LF + 's/sign.htm')
def sign_():
    """Index fingers, pointing up and slightly in, circle alternately toward the body (pedalling), 2 turns."""
    S = Sign('sign')
    t = 0.0
    for k in range(13):
        a = k / 6 * 2 * np.pi
        R = H('1', (-0.12, 1.20 + 0.045 * np.sin(a), 0.31 + 0.045 * np.cos(a)), mix((UP, 1), (LEFT, 0.2), (FWD, 0.35)),
              mix((FWD, 1), (LEFT, 0.25)))
        b = a + np.pi
        L = H('1', (0.12, 1.20 + 0.045 * np.sin(b), 0.31 + 0.045 * np.cos(b)), mix((UP, 1), (RIGHT, 0.2), (FWD, 0.35)),
              mix((FWD, 1), (RIGHT, 0.25)))
        S.key(t, R, L)
        t += 0.1 if t else 0.25
    S.key(t + 0.2, R, L)
    return S


@v4('language', ['language', 'languages'], ['LANGUAGE'], 'language', LF + 'l/language.htm')
def language():
    """L hands, palms forward-down, thumbs near each other; they pull apart with a small twisting shake."""
    S = Sign('language')

    def k(x, tw):
        f = mix((UP, 1), (FWD, 0.5), (LEFT, tw))
        R = H('L', (-x, 1.27, 0.30), f, mix((FWD, 1), (DOWN, 0.5)))
        L = H('L', (x, 1.27, 0.30), mirror_dir(f), mix((FWD, 1), (DOWN, 0.5)))
        return R, L
    S.key(0, *k(0.05, 0)).key(0.25, *k(0.05, 0))
    t = 0.25
    for i, x in enumerate((0.08, 0.11, 0.14, 0.17)):
        t += 0.14
        S.key(t, *k(x, 0.25 if i % 2 == 0 else -0.15))
    S.key(t + 0.3, *k(0.17, 0))
    return S


@v4('very', ['very'], ['VERY'], 'very', LF + 'v/very.htm')
def very():
    """V hands, fingertips touching, palms forward; they move apart in arcs."""
    S = Sign('very')
    from v4kit import kit
    tipR = H('V', (-0.012, 1.31, 0.34), mix((UP, 1), (LEFT, 1.0), (FWD, 0.3)), mix((FWD, 1), (LEFT, 0.3)), tip='Middle4')
    wR = np.asarray(tipR.at) - kit().tip_offset(tipR, 'Right')
    a = (H('V', wR, tipR.f, tipR.p), H('V', wR * np.array([-1.0, 1, 1]), mirror_dir(tipR.f), mirror_dir(tipR.p)))
    m = pair('V', 0.11, 1.26, 0.34, mix((UP, 1), (LEFT, 0.4), (FWD, 0.3)), mix((FWD, 1), (LEFT, 0.2)))
    b = pair('V', 0.16, 1.21, 0.34, mix((UP, 1), (LEFT, 0.15), (FWD, 0.3)), mix((FWD, 1), (LEFT, 0.1)))
    S.key(0, *a).key(0.25, *a).key(0.5, *m).key(0.75, *b).key(1.05, *b)
    return S


@v4('but', ['but', 'however'], ['BUT'], 'but', HS + '290/')
def but():
    """Index fingers crossed in front of the chest, palms forward; they pull apart to the sides."""
    S = Sign('but')
    R0 = H('1', (0.015, 1.29, 0.31), mix((UP, 1), (LEFT, 0.45)), mix((FWD, 1), (LEFT, 0.15)))
    L0 = H('1', (-0.015, 1.27, 0.28), mix((UP, 1), (RIGHT, 0.45)), mix((FWD, 1), (RIGHT, 0.15)))
    R1, L1 = pair('1', 0.15, 1.27, 0.30, mix((UP, 1), (LEFT, 0.1)), mix((FWD, 1), (LEFT, 0.1)))
    S.key(0, R0, L0).key(0.22, R0, L0).key(0.55, R1, L1).key(0.9, R1, L1)
    return S

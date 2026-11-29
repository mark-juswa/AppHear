"""Avatar vocabulary v4, phase 7: school words whose Lifeprint page has images only, authored from HandSpeak's
written description (the second written source), made with the baseline in docs/avatar-lessons-learned.md.
Conventions as signs_v4_p1.py.

HandSpeak (links only): MEETING (both bent hands, thumbs touching, palms facing; the fingers draw together twice),
REQUIRE (the clawed index tip touches the base palm; both hands move back firmly; also "mandatory"), OUT (the
dominant 5 hand, palm down, under the base hand, draws outward and upward and ends in a flat O), PEN (baby-O hand
points at the palm-up base hand and makes a short N-like writing movement), HOLD (S hand, palm up, a tiny circle
twice), DUE (the palm-down index tip taps the palm-up base hand twice; HandSpeak: DEADLINE uses DUE).
Still fingerspelled (video only on both sites): TOPIC / SUBJECT, PROGRAM, PROJECT, AVAILABLE, QUOTE.
"""
import numpy as np

from signkit import Sign, H, mix, fixed, UP, DOWN, FWD, BACK, LEFT, RIGHT
from signs_b2 import palm
from signs_v4_p1 import v4, at
from signs_v4_p1b import pair
from v4kit import feasible as F, feasible_left as FL

HS = 'https://www.handspeak.com/word/'
LPALM = H('flat', (0.05, 1.23, 0.35), mix((FWD, 1), (RIGHT, 0.5)), mix((UP, 1), (RIGHT, 0.12)))     # palm up
# base hand that receives a contact: a natural orientation, pinned (lesson from phase 6 REVIEW)
LWALL = fixed(H('flat', (0.04, 1.26, 0.37), mix((FWD, 1), (UP, 0.85), (RIGHT, 0.1)), mix((RIGHT, 1), (BACK, 0.15))))


@v4('meeting', ['meeting', 'meetings'], ['MEETING'], 'meeting (people gathering)', HS + '1374/', phase=7)
def meeting():
    """Both open hands side by side, fingers up, palms facing, thumb tips touching; the fingers draw together into
    flat O hands, twice."""
    S = Sign('meeting')
    f, p = mix((FWD, 1), (UP, 0.7), (LEFT, 0.15)), mix((LEFT, 1), (UP, 0.2))   # fingers forward-up: reachable
    o = pair('5', 0.004, 1.28, 0.37, f, p, tip='Thumb4')
    c = pair('flatO', 0.004, 1.28, 0.37, f, p, tip='Thumb4')
    o, c = (F(o[0], max_deg=45), FL(o[1], max_deg=45)), (F(c[0], max_deg=45), FL(c[1], max_deg=45))
    S.key(0, *o).key(0.22, *o).key(0.42, *c).key(0.58, *o).key(0.76, *c).key(1.05, *c)
    return S


@v4('require', ['require', 'requires', 'required', 'requirement', 'requirements', 'mandatory', 'compulsory'],
    ['REQUIRE'], 'require, requirement', HS + '1804/', phase=7)
def require():
    """Left hand palm right (a wall); the right X (clawed index) tip hooks the left palm, then both hands move back
    toward the signer firmly."""
    S = Sign('require')

    def keys(dz):
        L = fixed(at(LWALL, z=dz))
        tipp = palm(L, 0.075) + (-0.006, 0.0, 0.0)
        R = F(H('X', tipp, mix((LEFT, 1), (FWD, 0.3), (DOWN, 0.2)), mix((DOWN, 1), (BACK, 0.3)), tip='Index3'),
              max_deg=45)
        return R, L
    a, b = keys(0.0), keys(-0.07)
    S.key(0, at(a[0], x=-0.04, y=0.02), a[1]).key(0.25, *a).key(0.4, *a).key(0.65, *b).key(0.95, *b)
    return S


@v4('out', ['out'], ['OUT'], 'out (away from, not in)', HS + '1573/', phase=7)
def out():
    """Left flat hand palm down (still); the right 5 hand, palm down, starts under it and draws out (forward) and up
    past its edge, closing into a flat O."""
    S = Sign('out')
    L = H('flat', (0.04, 1.29, 0.33), mix((RIGHT, 1), (FWD, 0.4)), mix((DOWN, 1), (FWD, 0.1)))
    a = H('5', (-0.02, 1.235, 0.33), mix((FWD, 1), (LEFT, 0.3)), mix((DOWN, 1), (FWD, 0.1)))
    b = H('flatO', (-0.03, 1.31, 0.45), mix((FWD, 1), (UP, 0.35), (LEFT, 0.2)), mix((DOWN, 1), (BACK, 0.2)))
    S.key(0, a, L).key(0.22, a, L).key(0.62, b, L).key(0.92, b, L)
    return S


# PEN deferred (2026-11-29): the baby-O tip ends 9-10 cm above the base palm on the posed clip (the dominant hand's
# bulk sits over the base hand and the finishing passes push it off). Not registered.
def pen():
    """Left flat hand palm up; the right baby-O hand (thumb and index together) points at the palm and makes a short
    N-like writing movement just above it."""
    S = Sign('pen')
    L = fixed(H('flat', LPALM.at, LPALM.f, LPALM.p))   # receives the writing: pinned
    c0 = palm(L, 0.07) + (0.0, 0.025, 0.0)
    f, p = mix((DOWN, 1), (FWD, 0.5), (LEFT, 0.3)), mix((LEFT, 1), (BACK, 0.3))
    pts = [c0 + d for d in ((0.015, 0, 0.01), (-0.015, 0, -0.005), (0.015, 0, -0.015), (-0.015, 0, -0.03))]
    keys = [F(H('babyO', q, f, p, tip='Index4'), max_deg=45) for q in pts]
    S.key(0, at(keys[0], y=0.04), L).key(0.22, keys[0], L)
    for i, k in enumerate(keys[1:]):
        S.key(0.36 + 0.13 * i, k, L)
    S.key(1.05, keys[-1], L)
    return S


@v4('hold', ['hold', 'holds', 'holding', 'held'], ['HOLD'], 'hold (keep in the hand)', HS + '1043/', phase=7)
def hold():
    """S hand, palm up, in front of the body: a tiny circle, twice."""
    S = Sign('hold')
    f, p = mix((FWD, 1), (LEFT, 0.35)), mix((UP, 1), (BACK, 0.1))
    c = np.array([-0.11, 1.26, 0.35])
    pts = [c + (0.012 * np.cos(a), 0.0, 0.012 * np.sin(a)) for a in np.linspace(0, 4 * np.pi, 9)]
    S.key(0, H('S', pts[0], f, p)).key(0.22, H('S', pts[0], f, p))
    for i, q in enumerate(pts[1:]):
        S.key(0.3 + 0.07 * i, H('S', q, f, p))
    S.key(1.1, H('S', pts[-1], f, p))
    return S


@v4('due', ['due', 'deadline', 'deadlines'], ['DUE'], 'due (date), deadline', HS + '6328/', phase=7)
def due():
    """Left flat hand palm up; the right index (palm down) taps the palm with its tip twice."""
    S = Sign('due')
    L = fixed(H('flat', LPALM.at, LPALM.f, LPALM.p))   # receives the tap: pinned
    on = F(H('1', palm(L, 0.075) + (0.0, 0.006, 0.0), mix((DOWN, 1), (FWD, 0.6), (LEFT, 0.3)),
             mix((DOWN, 0.4), (BACK, 1)), tip='Index4'), max_deg=45)
    off = at(on, y=0.04)
    S.key(0, at(off, y=0.03), L).key(0.22, off, L).key(0.36, on, L).key(0.5, off, L).key(0.64, on, L).key(0.95, on, L)
    return S

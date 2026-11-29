"""Avatar vocabulary v4, phase 6: everyday / school words still fingerspelled most (the app's fallback report,
2026-11-29), made with the baseline in docs/avatar-lessons-learned.md. Conventions as signs_v4_p1.py.

Written descriptions (Lifeprint, links only):
UP (index finger pointed into the air), DOWN (pointing down), MAJOR (both B hands, base palm right, dominant palm
left, the dominant hand moves forward off the base hand), MATH (M hands, double movement; brushing across each other,
the standard form), RIDE (bent V "sits" in the base C hand, both move forward a short way), TWENTY (G or the more
common L hand, index and thumb close together a couple of times), JUST / ONLY (index up, palm forward, one twist to palm toward the
signer), PRINCIPAL (P hand circles above the
palm-down base hand, then drops onto it). REVIEW (R hand, backward circle on the base palm) drafted, deferred.
Not authored: NOON (elbow resting on the base hand), LONG (index along the forearm), HANDS (slicing the wrists):
the solver cannot yet place an elbow on a hand or a contact along a forearm. Chin contacts (LIGHT, LUCK, CAFETERIA)
stay fingerspelled (known face-contact limit). Images only on Lifeprint: OUT, TOPIC / SUBJECT, PROJECT, PROGRAM,
REQUIRE, DEPARTMENT, RETURN, HOLD. ON: Lifeprint says it is usually not needed -> a text rule (AslGlossRules).
"""
import numpy as np

import signkit as K
from signkit import Sign, H, mix, fixed, UP, DOWN, FWD, BACK, LEFT, RIGHT
from signs_b2 import palm
from signs_v4_p1 import v4, at, LF
from v4kit import feasible as F

SPOT = np.array([-0.15, 1.31, 0.31])   # in front of the right shoulder, chest height (numbers, letters)
LPALM_DOWN = H('flat', (0.04, 1.24, 0.35), mix((RIGHT, 1), (FWD, 0.5)), mix((DOWN, 1), (FWD, 0.1)))
LWALLR = H('flat', (0.06, 1.27, 0.34), mix((UP, 1), (FWD, 0.35), (RIGHT, 0.15)), mix((RIGHT, 1), (BACK, 0.15)))


@v4('up', ['up'], ['UP'], 'up (direction)', LF + 'u/up.htm', phase=6)
def up():
    """Index finger pointing up, palm forward, the hand rises a little."""
    S = Sign('up')
    f, p = mix((UP, 1), (FWD, 0.1)), mix((FWD, 1), (LEFT, 0.3))
    a = H('1', (-0.13, 1.28, 0.31), f, p)
    b = at(a, y=0.07)
    S.key(0, a).key(0.2, a).key(0.5, b).key(0.8, b)
    return S


@v4('down', ['down'], ['DOWN'], 'down (direction)', LF + 'd/down.htm', phase=6)
def down():
    """Index finger pointing down, palm toward the signer, the hand moves down a little."""
    S = Sign('down')
    f, p = mix((DOWN, 1), (FWD, 0.15)), mix((BACK, 1), (LEFT, 0.3))
    a = H('1', (-0.13, 1.34, 0.32), f, p)
    b = at(a, y=-0.07)
    S.key(0, a).key(0.2, a).key(0.5, b).key(0.8, b)
    return S


@v4('major', ['major', 'majors', 'majoring', 'majored'], ['MAJOR'], 'major (field of study)', LF + 'm/major.htm',
    phase=6)
def major():
    """Left B hand, fingers forward, palm right (still); the right B hand, palm left, little-finger edge on the left
    index edge, moves forward off the left hand."""
    S = Sign('major')
    fl = mix((FWD, 1), (RIGHT, 0.25))
    L = H('B', (0.0, 1.25, 0.38), fl, mix((RIGHT, 1), (BACK, 0.1)))
    edge = np.asarray(L.at) + np.asarray(fl) * 0.06 + (0.0, 0.05, 0.0)    # the left index edge, mid-finger
    f, p = mix((FWD, 1), (RIGHT, 0.1)), mix((LEFT, 1), (UP, 0.15))
    a = H('B', edge - np.asarray(fl) * 0.02 + (0.0, 0.012, 0.0), f, p, tip='Pinky2')
    b = H('B', edge + np.asarray(fl) * 0.09 + (0.0, 0.012, 0.0), f, p, tip='Pinky2')
    S.key(0, at(a, y=0.04), L).key(0.22, a, L).key(0.6, b, L).key(0.9, b, L)
    return S


@v4('math', ['math', 'maths', 'mathematics'], ['MATH'], 'math', LF + 'm/math.htm', phase=6)
def math():
    """M hands: the right M brushes down across the left M (fingers crossing), twice."""
    S = Sign('math')
    L = H('M', (0.05, 1.26, 0.34), mix((UP, 1), (FWD, 0.5), (RIGHT, 0.2)), mix((RIGHT, 0.6), (BACK, 1)))
    f, p = mix((UP, 1), (FWD, 0.5), (LEFT, 0.3)), mix((LEFT, 0.6), (BACK, 1))
    a = H('M', (-0.06, 1.31, 0.36), f, p)
    b = H('M', (0.0, 1.25, 0.37), f, p)
    S.key(0, a, L).key(0.22, a, L).key(0.42, b, L).key(0.6, a, L).key(0.8, b, L).key(1.05, b, L)
    return S


@v4('ride', ['ride', 'rides', 'riding', 'rode'], ['RIDE'], 'ride (in a vehicle)', LF + 'r/ride.htm', phase=6)
def ride():
    """Left C hand opening up-right; the right bent V (two fingers) sits in it; both move forward a short way."""
    S = Sign('ride')

    def keys(dz):
        L = H('C', (0.0, 1.25, 0.39 + dz), mix((FWD, 1), (UP, 0.3), (RIGHT, 0.1)), mix((RIGHT, 1), (UP, 0.4)))
        R = H('bentV', (-0.035, 1.32, 0.39 + dz), mix((FWD, 1), (LEFT, 0.25), (DOWN, 0.2)), mix((DOWN, 1), (BACK, 0.3)))
        return R, L
    S.key(0, *keys(0)).key(0.25, *keys(0)).key(0.75, *keys(0.08)).key(1.0, *keys(0.08))
    return S


@v4('twenty', ['twenty'], ['TWENTY'], 'number 20', LF + 'n/numbers11-20.htm', phase=6)
def twenty():
    """L hand (the more common form, Lifeprint numbers), index up, palm forward, in the number place; index and
    thumb close together twice. (A G hand pointing forward read as pointing at someone in the sheets.)"""
    S = Sign('twenty')
    f, p = mix((UP, 1), (FWD, 0.15), (LEFT, 0.1)), mix((FWD, 1), (LEFT, 0.25))
    o = H('L', SPOT, f, p)
    c = H('babyO', SPOT, f, p)
    S.key(0, o).key(0.2, o).key(0.34, c).key(0.48, o).key(0.62, c).key(0.9, c)
    return S


@v4('just', ['just', 'only'], ['ONLY'], 'just, only', LF + 'j/just.htm', phase=6)
def just():
    """Index up in the fingerspelling place, palm forward; one twist until the palm faces the signer."""
    S = Sign('just')
    f = mix((UP, 1), (FWD, 0.1))
    s0 = SPOT + (-0.03, -0.06, 0.03)    # lower / to the side: at SPOT the index ended in front of the face (sheet)
    a = H('1', s0, f, mix((FWD, 1), (LEFT, 0.2)))
    m = H('1', s0 + (0.005, 0.005, 0), f, mix((LEFT, 1), (FWD, 0.1)))
    b = H('1', s0 + (0.01, 0.01, 0), f, mix((BACK, 1), (LEFT, 0.2)))
    S.key(0, a).key(0.22, a).key(0.42, m).key(0.6, b).key(0.9, b)
    return S


# NURSE deferred (2026-11-29, phase 7 re-gate): the hand-contact check on the posed clip showed the N fingertips
# 6.6-7.2 cm above the base wrist (the old check compared authored positions and passed it). Not registered.
def nurse():
    """Left hand palm up; the right N fingertips tap the inside of the left wrist twice (taking the pulse)."""
    S = Sign('nurse')
    # pinned base hand (it receives the tap): unpinned, the wrist limits turned it and the tap stopped 6.6 cm short
    L = fixed(H('flat', (0.05, 1.23, 0.35), mix((FWD, 1), (RIGHT, 0.45)), mix((UP, 1), (RIGHT, 0.1))))
    pulse = np.asarray(L.at) + np.asarray(L.p) * 0.02 + np.asarray(L.f) * 0.005
    f, p = mix((DOWN, 1), (LEFT, 0.5), (FWD, 0.3)), mix((LEFT, 0.4), (BACK, 1), (DOWN, 0.2))
    on = F(H('N', pulse + (0, 0.008, 0), f, p, tip='Middle4'), max_deg=45)
    off = at(on, y=0.035)
    S.key(0, at(off, y=0.03), L).key(0.22, off, L).key(0.36, on, L).key(0.5, off, L).key(0.64, on, L).key(0.95, on, L)
    return S


@v4('principal', ['principal', 'principals'], ['PRINCIPAL'], 'school principal', LF + 'p/principal.htm', phase=6)
def principal():
    """Left flat hand palm down (still); the right P hand circles once above it, then drops onto its back."""
    S = Sign('principal')
    L = LPALM_DOWN
    top = np.asarray(L.at) + np.asarray(L.f) * 0.06 + (0, 0.022, 0)     # back of the left hand
    f, p = mix((FWD, 1), (LEFT, 0.3), (DOWN, 0.2)), mix((LEFT, 0.5), (DOWN, 1))
    land = H('P', top, f, p, tip='Middle4')
    c = [at(land, x=0.035 * np.cos(a), z=0.035 * np.sin(a), y=0.08) for a in np.linspace(0, 2 * np.pi, 5)]
    S.key(0, c[0], L).key(0.22, c[0], L)
    for i, k in enumerate(c[1:]):
        S.key(0.32 + 0.12 * i, k, L)
    S.key(1.0, land, L).key(1.3, land, L)
    return S


# REVIEW deferred (2026-11-29): three rounds; the contact on the base palm is reached (29-34 mm) but the right wrist
# bends 55.6-55.8 deg (limit 55). Not registered.
def review():
    """Left flat hand, palm right (a wall); the right R fingertips on it draw a backward circle (a backward LATER)."""
    S = Sign('review')
    # base hand as it rests naturally (fingers forward-up), pinned: the comfort shift moved the base hand 6-8 cm away
    # from the point the right fingertips were aimed at (lesson: a base hand that receives a contact is fixed)
    L = fixed(H('flat', (0.04, 1.26, 0.36), mix((FWD, 1), (UP, 0.85), (RIGHT, 0.1)), mix((RIGHT, 1), (BACK, 0.15))))
    c0 = palm(L, 0.07) + (-0.004, 0.0, 0.0)
    f, p = mix((LEFT, 1), (UP, 0.4), (FWD, 0.2)), mix((DOWN, 0.4), (BACK, 1))
    pts = [c0 + (0, 0.025 * np.cos(a), -0.025 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 7)]   # top -> back
    keys = [F(H('R', q, f, p, tip='Index4'), max_deg=45) for q in pts]
    S.key(0, at(keys[0], x=-0.04), L).key(0.22, keys[0], L)
    for i, k in enumerate(keys[1:]):
        S.key(0.32 + 0.1 * i, k, L)
    S.key(1.2, keys[-1], L)
    return S

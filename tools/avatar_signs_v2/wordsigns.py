"""Word signs re-authored for v3 (2026-11-27) where the captured clip was not the sign or not repairable.

Descriptions follow Lifeprint (lifeprint.com/asl101) and HandSpeak; right-handed signer. Coordinates: world
metres, avatar faces +Z, its right is -X (see signkit.LOC for landmarks). Each function returns a Sign.
"""
from signkit import (Sign, H, P, v, mix, UP, DOWN, FWD, BACK, LEFT, RIGHT, IN)

SIGNS = {}


def sign(word, anim=None):
    def deco(fn):
        SIGNS[word] = (anim or f'SIGN_{word.upper()}', fn)
        return fn
    return deco


@sign('table')
def table():
    # forearms stacked horizontally in front of the body, palms down; the right arm pats the left twice
    S = Sign('table')
    L = H('flat', (-0.05, 1.14, 0.23), mix((RIGHT, 1), (FWD, 0.2)), DOWN)
    up = H('flat', (0.06, 1.245, 0.215), mix((LEFT, 1), (FWD, 0.2)), DOWN)
    down = H('flat', (0.06, 1.205, 0.215), mix((LEFT, 1), (FWD, 0.2)), DOWN)
    S.key(0, up, L).key(0.22, down, L).key(0.40, up, L).key(0.58, down, L).key(0.85, down, L)
    return S


@sign('i')
def i_me():
    # index finger points to / touches the centre of the chest
    S = Sign('i')
    f, p = mix((LEFT, 1), (BACK, 0.5), (DOWN, 0.2)), mix((BACK, 1), (RIGHT, 0.5), (DOWN, 0.6))
    near = H('1', P('chest', -0.015, -0.07, 0.0), f, p, tip='Index4')
    off = H('1', P('chest', -0.03, -0.07, 0.045), f, p, tip='Index4')
    S.key(0, off).key(0.22, near).key(0.42, off).key(0.60, near).key(0.95, near)
    return S


@sign('country')
def country():
    # Y hand, palm on the left forearm near the elbow, small circles; left forearm across the body
    S = Sign('country')
    L = H('S', (-0.07, 1.22, 0.30), mix((RIGHT, 1), (UP, 0.15)), mix((DOWN, 1), (BACK, 0.2)))
    pts = [(0.0, 0.0), (0.02, 0.012), (0.0, 0.024), (-0.02, 0.012)]
    t = 0.0
    for lap in range(2):
        for dx, dz in pts:
            S.key(t, H('Y', (0.13 + dx, 1.27, 0.25 + dz), mix((LEFT, 1), (FWD, 0.6)), mix((DOWN, 1), (BACK, 0.25))), L)
            t += 0.15
    S.key(t, H('Y', (0.13, 1.27, 0.25), mix((LEFT, 1), (FWD, 0.6)), mix((DOWN, 1), (BACK, 0.25))), L)
    S.key(t + 0.25, H('Y', (0.13, 1.27, 0.25), mix((LEFT, 1), (FWD, 0.6)), mix((DOWN, 1), (BACK, 0.25))), L)
    return S


@sign('bed')
def bed():
    # both flat hands palm to palm against the right cheek, head tilted onto them
    S = Sign('bed')
    Lh = H('flat', (-0.125, 1.465, 0.075), mix((UP, 1), (BACK, 0.2), (LEFT, 0.15)), RIGHT)
    Rh = H('flat', (-0.150, 1.465, 0.075), mix((UP, 1), (BACK, 0.2), (LEFT, 0.15)), LEFT)
    Lf = H('flat', (-0.12, 1.40, 0.17), mix((UP, 1), (FWD, 0.1)), RIGHT)
    Rf = H('flat', (-0.15, 1.40, 0.17), mix((UP, 1), (FWD, 0.1)), LEFT)
    S.key(0, Rf, Lf).key(0.35, Rh, Lh, head=(4, 0, 22)).key(1.05, Rh, Lh, head=(4, 0, 22))
    return S


import signs_b2  # noqa: E402,F401  (registers batch 2)
import signs_b3  # noqa: E402,F401  (batch 3: v2 questions)
import signs_b4  # noqa: E402,F401  (batch 4: major redos)
import signs_b5  # noqa: E402,F401  (batch 5: v3-review remakes)

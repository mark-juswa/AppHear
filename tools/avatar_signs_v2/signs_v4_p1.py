"""Avatar vocabulary v4, phase 1: conversation core (docs/avatar-vocab-v4.md). Authored from Lifeprint (and HandSpeak
where Lifeprint has no text); right-handed signer; conventions as wordsigns.py (world metres, avatar faces +Z, its
right is -X; f = finger direction, p = palm direction). Round-2 rules: signing space chest to face, elbows low, wrist
keys the forearm can follow, the left base hand still, contact keys exact.
"""
import numpy as np

import letters as LT
import signkit as K
from signkit import Sign, H, P, mix, fixed, UP, DOWN, FWD, BACK, LEFT, RIGHT
from wordsigns import sign
from v4kit import feasible as F
from signs_b2 import palm, at as _at


def at(h, *a, **kw):
    """signs_b2.at that keeps a key's 'fixed' mark (no comfort shift) on the moved copy."""
    o = _at(h, *a, **kw)
    o.fixed = getattr(h, 'fixed', False)
    return o

FIST = LT.FIST

LF = 'https://www.lifeprint.com/asl101/pages-signs/'
HS = 'https://www.handspeak.com/word/'
V4 = []


def v4(id_, english, gloss, meaning, reference, phase=1):
    """Registers a v4 sign: SIGN_<ID>_V4, its English forms (aliases), gloss and reference (link only)."""
    def deco(fn):
        V4.append({'id': id_, 'english': english, 'gloss': gloss, 'meaning': meaning, 'reference': reference,
                   'phase': phase})
        return sign(id_, f'SIGN_{id_.upper()}_V4')(fn)
    return deco


def mirror(h):
    m = np.array([-1.0, 1, 1])
    o = H(h.shape, np.asarray(h.at) * m, np.asarray(h.f) * m, np.asarray(h.p) * m, h.tip)
    o.fixed = getattr(h, 'fixed', False)
    return o


def shake(S, t, R, L=None, n=4, deg=11, step=0.14, nod=0):
    """Head shake (turn left / right) while the hands hold R / L; returns the time after it."""
    for k in range(n):
        S.key(t, R, L, head=(nod, deg * (1 if k % 2 == 0 else -1), 0))
        t += step
    S.key(t, R, L, head=(nod, 0, 0))
    return t


# ---------------------------------------------------------------- negation / modals
@v4('not', ['not'], ['NOT'], 'negation', LF + 'n/not.htm')
def not_():
    """10 hand (thumb up), thumb tip under the chin, palm left; flicks forward a few inches. Head shake."""
    S = Sign('not')
    f, p = mix((FWD, 1), (UP, 0.8), (LEFT, 0.15)), mix((LEFT, 1), (BACK, 0.1))
    on = F(H('10', P('chin', -0.005, -0.024, 0.004), f, p, tip='Thumb4'))
    out = fixed(H('10', P('chin', -0.03, -0.07, 0.13), mix((FWD, 1), (UP, 0.5)), p, tip='Thumb4'))
    S.key(0, at(on, z=0.04)).key(0.2, on).key(0.45, out, head=(0, 10, 0)).key(0.6, out, head=(0, -10, 0))
    S.key(0.75, out, head=(0, 8, 0)).key(0.9, out, head=(0, 0, 0)).key(1.1, out)
    return S


@v4('will', ['will', 'future', 'gonna'], ['FUTURE'], 'future / will', LF + 'w/will.htm')
def will():
    """Flat hand beside the cheek, palm left, fingers up; moves forward (FUTURE)."""
    S = Sign('will')
    a = H('flat', (-0.13, 1.50, 0.13), mix((UP, 1), (FWD, 0.25)), mix((LEFT, 1), (FWD, 0.1)))
    b = fixed(H('flat', (-0.15, 1.50, 0.33), mix((UP, 1), (FWD, 0.8)), mix((LEFT, 1), (FWD, 0.15))))
    S.key(0, a).key(0.2, a).key(0.6, b).key(0.9, b)
    return S


@v4('fine', ['fine'], ['FINE'], 'fine, OK (how I am)', LF + 'f/fine.htm')
def fine():
    """5 hand, palm left, fingers up; the thumb tip taps the chest twice."""
    S = Sign('fine')
    f, p = mix((UP, 1), (LEFT, 0.55), (FWD, 0.3)), mix((LEFT, 1), (DOWN, 0.35), (FWD, 0.25))
    on = F(H('5', P('chest', -0.02, -0.01, 0.005), f, p, tip='Thumb4'))
    off = at(on, z=0.035)
    S.key(0, off).key(0.2, on).key(0.36, off).key(0.52, on).key(0.85, on)
    return S


# ---------------------------------------------------------------- pointing / pronouns
@v4('ix', ['it', 'this', 'there'], ['IX'], 'pointing to a thing or place (it / this / there)', LF + 'i/it.htm')
def ix():
    """Index points to the referent's place, off to the signer's right; a small push toward it."""
    S = Sign('ix')
    f, p = mix((FWD, 1), (RIGHT, 0.45), (DOWN, 0.25)), mix((DOWN, 1), (LEFT, 0.3))
    a = H('1', (-0.11, 1.26, 0.28), f, p)
    b = at(a, f=0.04)
    S.key(0, a).key(0.15, a).key(0.35, b).key(0.7, b)
    return S


@v4('we', ['we'], ['WE'], 'we (me and others)', LF + 'w/we.htm')
def we():
    """Index touches the right side of the chest, arcs forward and touches the left side (as US, index finger)."""
    S = Sign('we')
    a = F(H('1', P('chestR', -0.01, 0.0, 0.04), mix((UP, 1), (FWD, 0.5), (LEFT, 0.3)), mix((LEFT, 1), (BACK, 0.4)),
            tip='Index3'))
    b = F(H('1', P('chestL', 0.0, 0.0, 0.05), mix((UP, 1), (LEFT, 0.2), (FWD, 0.2)), mix((BACK, 1), (RIGHT, 0.5)),
            tip='Index3'))
    mid = F(H('1', P('chest', -0.01, 0.02, 0.13), mix((UP, 1), (FWD, 0.3)), mix((BACK, 1), (LEFT, 0.3)), tip='Index3'))
    S.key(0, at(a, p=0.02)).key(0.2, a).key(0.5, mid).key(0.8, b).key(1.1, b)
    return S


@v4('for', ['for'], ['FOR'], 'for (purpose / recipient)', LF + 'f/for.htm')
def for_():
    """Index tip at the temple, then twists forward and out so the finger points forward."""
    S = Sign('for')
    on = F(H('1', P('temple', -0.005, 0.0, 0.015), mix((LEFT, 1), (UP, 0.4), (FWD, 0.2)), mix((BACK, 1), (LEFT, 0.2)),
             tip='Index4'))
    out = H('1', (-0.18, 1.47, 0.30), mix((FWD, 1), (UP, 0.25), (RIGHT, 0.1)), mix((DOWN, 0.6), (LEFT, 1)))
    S.key(0, at(on, x=-0.03)).key(0.2, on).key(0.35, on).key(0.85, out).key(1.15, out)
    return S


@v4('talk', ['talk', 'speak with voice'], ['TALK'], 'talk (with the voice)', LF + 't/talk.htm')
def talk():
    """4 hand, palm left, fingers up; the index side taps the chin twice."""
    S = Sign('talk')
    f, p = mix((UP, 1), (FWD, 0.2)), mix((LEFT, 1), (FWD, 0.15))
    on = F(H('4', P('chin', -0.008, -0.012, 0.022), f, p, tip='Index2'))
    off = at(on, z=0.035, x=-0.01)
    S.key(0, off).key(0.2, on).key(0.36, off).key(0.52, on).key(0.85, on)
    return S


@v4('i_love_you', ['i love you', 'love you'], ['I-LOVE-YOU'], 'I love you', HS + '1098/')
def i_love_you():
    """ILY hand held up in front of the right shoulder, palm forward; a small shake toward the addressee."""
    S = Sign('i love you')
    a = fixed(H('ILY', (-0.15, 1.36, 0.30), mix((UP, 1), (FWD, 0.15)), mix((FWD, 1), (LEFT, 0.15))))
    S.key(0, a).key(0.25, a)
    t = 0.25
    for k in range(3):
        S.key(t + 0.14, at(a, x=0.012 if k % 2 == 0 else -0.012, z=0.01))
        t += 0.14
    S.key(t + 0.14, a).key(t + 0.5, a)
    return S


@v4('forget', ['forget', 'forgot', 'forgotten'], ['FORGET'], 'forget', LF + 'f/forget.htm')
def forget():
    """Open flat hand across the forehead, palm in, fingers left; wipes to the right closing into an A."""
    S = Sign('forget')
    on = F(H('flat', P('forehead', -0.01, -0.01, 0.035), mix((LEFT, 1), (UP, 0.75)), mix((BACK, 1), (DOWN, 0.1)),
             tip='Middle1'))
    mid = H('relaxed', (-0.12, 1.60, 0.22), mix((LEFT, 1), (UP, 0.75), (FWD, 0.2)), mix((BACK, 1), (RIGHT, 0.2)))
    end = H('A', (-0.18, 1.45, 0.27), mix((UP, 0.6), (FWD, 1), (LEFT, 0.2)), mix((LEFT, 1), (BACK, 0.2)))
    S.key(0, at(on, z=0.03)).key(0.2, on).key(0.5, mid).key(0.75, end).key(1.05, end)
    return S


@v4('dont_know', ["don't know", 'dont know', 'do not know', 'dunno'], ['DON\'T-KNOW'], "don't know",
    LF + 'd/dont-know.htm')
def dont_know():
    """Flat hand, fingertips on the forehead (as KNOW), then twists out and away, palm forward. Slight head shake."""
    S = Sign('dont know')
    on = F(H('flat', P('forehead', -0.035, 0.0, 0.005), mix((UP, 1), (LEFT, 0.6), (BACK, 0.2)),
             mix((BACK, 1), (LEFT, 0.3)), tip='Middle4'))
    out = H('flat', (-0.20, 1.45, 0.30), mix((UP, 1), (RIGHT, 0.5), (FWD, 0.3)), mix((FWD, 1), (RIGHT, 0.2)))
    S.key(0, at(on, z=0.04)).key(0.2, on).key(0.32, on).key(0.65, out, head=(0, 8, 0))
    shake(S, 0.8, out, n=2, deg=7)
    return S

"""Avatar vocabulary v4, phase 5a: directional phrase clips (docs/avatar-vocab-v4.md), made with the baseline in
docs/avatar-lessons-learned.md. Conventions as signs_v4_p1.py. In ASL these verbs show who acts on whom by their
direction, so "help me" is one HELP movement toward the signer, not HELP + ME. The English forms are multi-word
aliases, so the clip plays inside any sentence ("can you help me with homework").

References (Lifeprint, written directional forms): HELP ("you-HELP-me": start near the other person and bring the
sign toward yourself), SHOW ("SHOW-me": start farther away and move closer), GIVE (X-hand version; "gave it to me":
start farther from the body, end nearer), ASK (index changing to X; "I-ASK-you" moves forward, "he-ASK-me" palm
toward the signer, moving back toward the signer).
Not authored: TELL-ME and WASH-HANDS (Lifeprint shows images / video only; no written description).
Handshapes of HELP and SHOW as the approved v3 clips (signs_b4.py).
"""
import numpy as np

from signkit import Sign, H, mix, UP, DOWN, FWD, BACK, LEFT, RIGHT
from signs_b2 import palm
from signs_v4_p1 import v4, at, LF
from v4kit import feasible as F

NEAR, FAR = 0.31, 0.46       # hand depth near the signer / out toward the other person


def _base(z, y=1.24):
    """Left flat hand, palm up, fingers forward-right (HELP's base, as LBASE in the approved HELP)."""
    return H('flat', (0.05, y, z), mix((FWD, 1), (RIGHT, 0.55)), mix((UP, 1), (RIGHT, 0.15)))


@v4('help_me', ['help me', 'you help me', 'please help me'], ['HELP-ME'], 'you help me (directional HELP)',
    LF + 'h/help.htm', phase=5)
def help_me():
    """A hand on the left palm; both start out toward the other person and come in toward the signer, rising a little."""
    S = Sign('help_me')
    f, p = mix((FWD, 1), (UP, 0.3)), LEFT
    L0, L1 = _base(FAR, 1.25), _base(NEAR + 0.03, 1.29)
    a0 = H('A', palm(L0, 0.06) + (-0.01, 0.04, 0.0), f, p)
    a1 = H('A', palm(L1, 0.06) + (-0.01, 0.04, 0.0), f, p)
    S.key(0, a0, L0).key(0.25, a0, L0).key(0.75, a1, L1).key(1.05, a1, L1)
    return S


@v4('show_me', ['show me'], ['SHOW-ME'], 'show me (directional SHOW)', LF + 's/show.htm', phase=5)
def show_me():
    """Index on the palm of the left hand (held up); both start out and move in toward the signer."""
    S = Sign('show_me')

    def keys(z):
        L = H('flat', (0.06, 1.27, z), mix((UP, 1), (FWD, 0.4)), mix((RIGHT, 1), (FWD, 0.2)))
        R = F(H('1', palm(L, 0.07) + (-0.005, 0.0, 0.0), mix((LEFT, 1), (FWD, 0.3)), DOWN, tip='Index4'), max_deg=45)
        return R, L
    S.key(0, *keys(FAR)).key(0.25, *keys(FAR)).key(0.75, *keys(NEAR + 0.02)).key(1.05, *keys(NEAR + 0.02))
    return S


@v4('give_me', ['give me', 'give it to me', 'give that to me', 'hand me'], ['GIVE-ME'],
    'give me (directional GIVE, X hand)', LF + 'g/give.htm', phase=5)
def give_me():
    """X hand, palm up, starts out toward the other person and comes in to the signer's chest."""
    S = Sign('give_me')
    f, p = mix((BACK, 1), (LEFT, 0.6), (UP, 0.4)), mix((UP, 1), (FWD, 0.1))
    a = H('X', (-0.09, 1.30, FAR + 0.05), f, p)
    b = H('X', (-0.06, 1.27, NEAR), f, p)
    mid = H('X', (-0.10, 1.29, FAR + 0.02), mix((BACK, 0.6), (LEFT, 1), (UP, 0.3)), mix((UP, 1), (RIGHT, 0.6)))
    S.key(0, mid).key(0.22, a).key(0.35, a).key(0.8, b).key(1.1, b)
    return S


@v4('ask_me', ['ask me', 'you ask me'], ['ASK-ME'], 'you ask me (directional ASK)', LF + 'a/ask.htm', phase=5)
def ask_me():
    """Index up, palm sideways toward the signer (Lifeprint: palm toward the signer; fully turned the elbow sank into
    the body), starts out and moves back toward the signer, bending into X."""
    S = Sign('ask_me')
    p = mix((LEFT, 1), (BACK, 0.6))
    a = H('1', (-0.12, 1.31, FAR), mix((UP, 1), (FWD, 0.15)), p)
    b = H('X', (-0.14, 1.29, NEAR + 0.06), mix((UP, 1), (BACK, 0.3)), p)
    S.key(0, a).key(0.25, a).key(0.7, b).key(1.0, b)
    return S


@v4('ask_you', ['ask you', 'i ask you', 'let me ask you'], ['I-ASK-YOU'], 'I ask you (directional ASK)',
    LF + 'a/ask.htm', phase=5)
def ask_you():
    """Index up near the signer, palm forward, moves forward toward the other person, bending into X."""
    S = Sign('ask_you')
    p = mix((FWD, 1), (LEFT, 0.2))
    a = H('1', (-0.08, 1.31, NEAR + 0.02), mix((UP, 1), (FWD, 0.15)), p)
    b = H('X', (-0.09, 1.29, FAR), mix((UP, 1), (FWD, 0.5)), p)
    S.key(0, a).key(0.25, a).key(0.7, b).key(1.0, b)
    return S

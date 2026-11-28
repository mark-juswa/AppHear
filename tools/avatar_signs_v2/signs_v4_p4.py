"""Avatar vocabulary v4, phase 4: feelings, needs, actions (docs/avatar-vocab-v4.md), made with the baseline in
docs/avatar-lessons-learned.md. Conventions as signs_v4_p1.py. References: the Lifeprint page of each sign.

Written descriptions (Lifeprint): ANGRY, NERVOUS, FULL, HURT, SHARE, BIRTHDAY, PATIENT; PUT (handshape
written, movement the standard dictionary form).
Drafted, not shipped: EXCITED (hands rose to the face / wrist bend), BORED (nose), THIRSTY (throat), MISS (chin), REST (crossed hands on the chest): the contact
keys failed the gate (contact error / audit-tool penetration / push) after three rounds.
Not authored (still fingerspelled): SCARED, FOLLOW, BRING, HURRY, HEAD (images only), CONFUSED (no page), LIGHT
(several signs, the meaning is ambiguous in text), BREAK (the "break time" use is evolving; REST covers "take a
break"). TOGETHER = WITH (Lifeprint) -> needs the v4 WITH entry to take the form (follow-up).
"""
import numpy as np

from signkit import Sign, H, P, mix, UP, DOWN, FWD, BACK, LEFT, RIGHT
from v4kit import feasible as F, feasible_left as FL
from signs_v4_p1 import v4, at, LF
from signs_v4_p1b import pair


@v4('angry', ['angry', 'mad', 'anger', 'furious'], ['ANGRY'], 'angry', LF + 'a/angry.htm', phase=4)
def angry():
    """Claw hands, fingertips just in front of the stomach, pull up and out forcefully while the fingers bend (angry face)."""
    S = Sign('angry')
    f, p = mix((UP, 1), (LEFT, 0.3), (FWD, 0.5)), mix((BACK, 1), (UP, 0.2))
    R0 = H('curved', P('stomach', -0.10, 0.12, 0.13), f, p, tip='Middle4')
    L0 = H('curved', P('stomach', 0.10, 0.12, 0.13), f * np.array([-1, 1, 1]), p, tip='Middle4')
    R1, L1 = pair('claw', 0.16, 1.27, 0.32, mix((UP, 1), (LEFT, 0.2), (FWD, 0.4)), mix((BACK, 1), (LEFT, 0.3)))
    S.key(0, at(R0, z=0.05), at(L0, z=0.05)).key(0.2, R0, L0).key(0.3, R0, L0).key(0.55, R1, L1).key(0.9, R1, L1)
    return S


# EXCITED deferred (2026-11-28): the open-8 hands rose to the face or bent the wrist past the limit. Not registered.
def excited():
    """Open-8 hands (middle fingers bent toward the chest) make alternating circles: up, out, down, in."""
    S = Sign('excited')
    t = 0.0
    for k in range(17):
        a = k / 8 * 2 * np.pi
        R = H('open8', (-0.135, 1.20 + 0.03 * np.sin(a), 0.31 + 0.03 * (1 - np.cos(a))),
              mix((LEFT, 1), (UP, 0.9), (FWD, 0.2)), mix((BACK, 1), (LEFT, 0.2)))
        b = a + np.pi
        L = H('open8', (0.135, 1.20 + 0.03 * np.sin(b), 0.31 + 0.03 * (1 - np.cos(b))),
              mix((RIGHT, 1), (UP, 0.9), (FWD, 0.2)), mix((BACK, 1), (RIGHT, 0.2)))
        S.key(t, R, L)
        t += 0.09 if t else 0.25
    S.key(t + 0.2, R, L)
    return S


# BORED deferred (2026-11-28): contact at the face / neck / chest failed the gate after three rounds. Not registered.
def bored():
    """Index fingertip at the side of the nose twists once (bored face)."""
    S = Sign('bored')
    a = F(H('1', P('nose', -0.022, -0.008, 0.002), mix((UP, 1), (BACK, 0.2), (LEFT, 0.3)),
            mix((LEFT, 1), (BACK, 0.3)), tip='Index4'), max_deg=50)
    b = F(H('1', P('nose', -0.022, -0.008, 0.002), mix((UP, 1), (BACK, 0.2), (LEFT, 0.3)),
            mix((LEFT, 1), (BACK, 0.5)), tip='Index4'), max_deg=50)
    S.key(0, at(a, z=0.04)).key(0.22, a).key(0.32, a).key(0.6, b).key(0.78, b)
    return S


@v4('nervous', ['nervous'], ['NERVOUS'], 'nervous', LF + 'n/nervous.htm', phase=4)
def nervous():
    """Both open hands held out in front, palms down, shaking as if they cannot keep still (worried face)."""
    S = Sign('nervous')
    a = pair('5', 0.12, 1.26, 0.37, mix((FWD, 1), (LEFT, 0.3)), mix((DOWN, 1), (BACK, 0.1)))
    S.key(0, *a).key(0.22, *a)
    t = 0.22
    for k in range(8):
        t += 0.11
        d = 0.012 if k % 2 == 0 else -0.012
        S.key(t, at(a[0], x=d, y=abs(d) * 0.3), at(a[1], x=-d, y=abs(d) * 0.3))
    S.key(t + 0.12, *a).key(t + 0.35, *a)
    return S


# THIRSTY deferred (2026-11-28): contact at the face / neck / chest failed the gate after three rounds. Not registered.
def thirsty():
    """The index fingertip runs down the throat."""
    S = Sign('thirsty')
    f, p = mix((LEFT, 1), (UP, 0.6), (BACK, 0.2)), mix((BACK, 1), (DOWN, 0.2))
    a = F(H('1', P('neck', -0.008, 0.012, 0.065), f, p, tip='Index4'), max_deg=60)
    b = F(H('1', P('neck', -0.008, -0.012, 0.068), f, p, tip='Index4'), max_deg=60)
    S.key(0, at(a, z=0.05)).key(0.22, a).key(0.32, a).key(0.7, b).key(0.95, b)
    return S


@v4('full', ['full', 'stuffed', 'full stomach'], ['FULL'], 'full', LF + 'f/full.htm', phase=4)
def full():
    """Left fist held out; the right flat hand, palm down, slides back across the top of the fist."""
    S = Sign('full')
    L = H('S', (0.05, 1.24, 0.37), mix((FWD, 1), (RIGHT, 0.3)), mix((RIGHT, 1), (DOWN, 0.2)))
    top = np.asarray(L.at) + (0.0, 0.05, 0.0)
    f, p = mix((LEFT, 1), (FWD, 0.3)), DOWN
    a = H('flat', top + (-0.05, 0.0, 0.07), f, p)
    b = H('flat', top + (-0.05, 0.0, -0.05), f, p)
    S.key(0, at(a, y=0.04), L).key(0.22, a, L).key(0.6, b, L).key(0.9, b, L)
    return S


@v4('hurt', ['hurt', 'hurts', 'pain', 'ache', 'painful', 'injured'], ['HURT'], 'hurt, pain', LF + 'h/hurt.htm',
    phase=4)
def hurt():
    """Index fingers point at each other; the tips jab toward each other twice (pained face)."""
    S = Sign('hurt')
    a = pair('1', 0.075, 1.28, 0.36, mix((LEFT, 1), (FWD, 0.3)), mix((BACK, 1), (DOWN, 0.4)), tip='Index4')
    b = pair('1', 0.03, 1.28, 0.36, mix((LEFT, 1), (FWD, 0.3)), mix((BACK, 1), (DOWN, 0.4)), tip='Index4')
    S.key(0, *a).key(0.22, *a).key(0.38, *b).key(0.54, *a).key(0.7, *b).key(1.0, *b)
    return S


# MISS deferred (2026-11-28): contact at the face / neck / chest failed the gate after three rounds. Not registered.
def miss():
    """The index fingertip touches the chin (missing someone; sad face)."""
    S = Sign('miss')
    on = F(H('1', P('chin', -0.004, -0.008, 0.016), mix((BACK, 1), (UP, 0.35)), mix((LEFT, 1), (UP, 0.2)),
             tip='Index4'), max_deg=50)
    S.key(0, at(on, z=0.05, y=-0.02)).key(0.25, on).key(0.4, at(on, z=0.012)).key(0.55, on).key(0.95, on)
    return S


# REST deferred (2026-11-28): contact at the face / neck / chest failed the gate after three rounds. Not registered.
def rest():
    """Loose hands cross on the upper chest, then the hands and arms relax and lie flatter."""
    S = Sign('rest')
    R0 = F(H('curved', P('chestL', -0.02, 0.02, 0.115), mix((LEFT, 1), (UP, 0.4)), BACK, tip='Middle3'), max_deg=45)
    L0 = FL(H('curved', P('chestR', 0.02, 0.0, 0.08), mix((RIGHT, 1), (UP, 0.4)), BACK, tip='Middle3'), max_deg=45)
    R1 = F(H('flat', P('chestL', -0.01, -0.01, 0.11), mix((LEFT, 1), (UP, 0.2)), BACK, tip='Middle3'), max_deg=45)
    L1 = FL(H('flat', P('chestR', 0.01, -0.03, 0.075), mix((RIGHT, 1), (UP, 0.2)), BACK, tip='Middle3'), max_deg=45)
    S.key(0, at(R0, z=0.06), at(L0, z=0.06)).key(0.3, R0, L0).key(0.45, R0, L0).key(0.85, R1, L1).key(1.15, R1, L1)
    return S


@v4('share', ['share', 'sharing', 'shared'], ['SHARE'], 'share', LF + 's/share.htm', phase=4)
def share():
    """Left flat hand, thumb up, fingers forward; the right hand's little-finger edge brushes along the left index
    edge toward the thumb, then back toward the fingertips."""
    S = Sign('share')
    L = H('flat', (0.05, 1.24, 0.35), mix((FWD, 1), (RIGHT, 0.3)), mix((RIGHT, 1), (BACK, 0.1)))
    fl = np.asarray(mix((FWD, 1), (RIGHT, 0.3)))
    edge = np.asarray(L.at) + fl * 0.07 + (0.0, 0.045, 0.0)
    f, p = mix((FWD, 0.6), (LEFT, 1)), mix((BACK, 1), (LEFT, 0.3), (DOWN, 0.15))
    a = H('flat', edge + fl * 0.03, f, p, tip='Pinky2')
    b = H('flat', edge - fl * 0.02, f, p, tip='Pinky2')
    S.key(0, at(a, y=0.04), L).key(0.22, a, L).key(0.42, b, L).key(0.62, a, L).key(0.82, b, L).key(1.1, b, L)
    return S


@v4('birthday', ['birthday', 'birthdays', 'happy birthday'], ['BIRTHDAY'], 'birthday', LF + 'b/birthday.htm',
    phase=4)
def birthday():
    """Open-8 hand: the middle fingertip touches the chin, then the heart."""
    S = Sign('birthday')
    c = F(H('open8', P('chin', -0.004, -0.01, 0.012), mix((UP, 1), (LEFT, 0.3)), mix((BACK, 1), (LEFT, 0.2)),
            tip='Middle4'), max_deg=40)
    h = F(H('open8', P('chestL', -0.01, 0.0, 0.01), mix((UP, 1), (LEFT, 0.5)), mix((BACK, 1), (LEFT, 0.2)),
            tip='Middle4'), max_deg=40)
    S.key(0, at(c, z=0.05)).key(0.22, c).key(0.34, c).key(0.7, h).key(1.0, h)
    return S


@v4('patient', ['patient', 'be patient', 'patience'], ['PATIENT'], 'patient (able to wait)', LF + 'p/patient.htm',
    phase=4)
def patient():
    """A hand, thumbnail on the chin, drags down about 5 cm."""
    S = Sign('patient')
    f, p = mix((UP, 1), (FWD, 0.3)), mix((LEFT, 1), (BACK, 0.3))
    a = F(H('A', P('chin', -0.003, 0.004, 0.012), f, p, tip='Thumb4'), max_deg=40)
    b = F(H('A', P('chin', -0.003, -0.045, 0.025), f, p, tip='Thumb4'), max_deg=40)
    S.key(0, at(a, z=0.05)).key(0.22, a).key(0.32, a).key(0.75, b).key(1.0, b)
    return S


@v4('put', ['put', 'place', 'putting'], ['PUT'], 'put, place (standard movement)', LF + 'p/put.htm', phase=4)
def put():
    """Flattened-O hands (thumb pads under the fingers, as if holding a card) move forward and down to a place."""
    S = Sign('put')
    a = pair('flatO', 0.08, 1.30, 0.30, mix((FWD, 1), (UP, 0.3)), mix((DOWN, 1), (FWD, 0.4)))
    b = pair('flatO', 0.08, 1.24, 0.43, mix((FWD, 1), (DOWN, 0.1)), mix((DOWN, 1), (FWD, 0.3)))
    S.key(0, *a).key(0.22, *a).key(0.6, *b).key(0.9, *b)
    return S

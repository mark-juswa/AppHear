"""Avatar vocabulary v4, phase 2a: numbers ONE..TEN, the days of the week, WEEKEND (docs/avatar-vocab-v4.md).
Made with the baseline in docs/avatar-lessons-learned.md. Conventions as signs_v4_p1.py.

References: Lifeprint numbers 1-10 (1-5 palm toward the signer when cited alone; 6-9 shown in images only: the
standard ASL forms are used -- 6 = thumb on the little finger, 7 = on the ring finger, 8 = on the middle finger,
9 = on the index finger; 10 = thumbs-up with a small shake). Days: Lifeprint (initialized letter circling in the air;
MONDAY palm up / back, SATURDAY palm up or forward, THURSDAY = H pointing up, SUNDAY = both open hands palm forward
circling). WEEKEND: Lifeprint / HandSpeak (WEEK on the base hand, then END).
"""
import numpy as np

import letters as LT
import signkit as K
from signkit import Sign, H, P, mix, fixed, UP, DOWN, FWD, BACK, LEFT, RIGHT
from signs_b2 import palm
from signs_v4_p1 import v4, at, LF, HS
from signs_v4_p1b import pair

FIST = LT.FIST
# 7: index, middle, little finger up; ring finger bent to meet the thumb tip
K._SH['7'] = ({'Index': (2, 3, 2, 10), 'Middle': (2, 3, 2, 0), 'Ring': (48, 62, 36, -4), 'Pinky': (3, 4, 2, -18)},
              LT.at(LT.R + 'Ring4', (0.004, -0.002, 0.008)))

NUM = 'https://www.lifeprint.com/asl101/pages-signs/n/numbers1-10.htm'
SPOT = np.array([-0.16, 1.31, 0.30])   # in front of the right shoulder, chest height (the fingerspelling place)


def _number(name, shape, palm_fwd, nudge=0.012):
    """Number handshape held up in front of the right shoulder, a small push toward the viewer (not a frozen pose)."""
    S = Sign(name)
    p = mix((FWD, 1), (LEFT, 0.25)) if palm_fwd else mix((BACK, 1), (LEFT, 0.15))
    f = mix((UP, 1), (FWD, 0.15), (LEFT, 0.1))
    a = H(shape, SPOT, f, p)
    b = at(a, z=nudge, y=0.004)
    S.key(0, a).key(0.2, a).key(0.42, b).key(0.75, b)
    return S


@v4('one', ['one', '1'], ['ONE'], 'number 1', NUM, phase=2)
def one():
    return _number('one', '1', False)


@v4('two', ['two', '2'], ['TWO'], 'number 2', NUM, phase=2)
def two():
    return _number('two', 'V', False)


@v4('three', ['three', '3'], ['THREE'], 'number 3 (thumb, index, middle)', NUM, phase=2)
def three():
    return _number('three', '3', False)


@v4('four', ['four', '4'], ['FOUR'], 'number 4', NUM, phase=2)
def four():
    return _number('four', '4', False)


@v4('five', ['five', '5'], ['FIVE'], 'number 5', NUM, phase=2)
def five():
    return _number('five', '5', False)


@v4('six', ['six', '6'], ['SIX'], 'number 6 (thumb on the little finger)', NUM, phase=2)
def six():
    return _number('six', 'W', True)


@v4('seven', ['seven', '7'], ['SEVEN'], 'number 7 (thumb on the ring finger)', NUM, phase=2)
def seven():
    return _number('seven', '7', True)


@v4('eight', ['eight', '8'], ['EIGHT'], 'number 8 (thumb on the middle finger)', NUM, phase=2)
def eight():
    return _number('eight', '8', True)


@v4('nine', ['nine', '9'], ['NINE'], 'number 9 (thumb on the index finger)', NUM, phase=2)
def nine():
    return _number('nine', 'F', True)


@v4('ten', ['ten', '10'], ['TEN'], 'number 10 (thumbs-up, small shake)', HS + '3357/', phase=2)
def ten():
    """10 hand (thumb up), knuckles forward, palm left; small twisting shake."""
    S = Sign('ten')
    f, p = mix((FWD, 1), (UP, 0.5), (LEFT, 0.1)), mix((LEFT, 1), (BACK, 0.2))
    a = H('10', SPOT + (0, -0.01, 0), f, p)
    tw = lambda d: H('10', SPOT + (0, -0.01, 0), f, mix((LEFT, 1), (BACK, 0.2 + d), (FWD, -d)))
    S.key(0, a).key(0.2, a).key(0.34, tw(0.45)).key(0.48, tw(-0.3)).key(0.62, tw(0.45)).key(0.76, a).key(1.0, a)
    return S


# ---------------------------------------------------------------- days of the week
DAY_SPOT = np.array([-0.17, 1.31, 0.35])


def _day(name, shape, f, p, laps=2, r=0.022):
    """Initialized handshape making small circles in the air in front of the right shoulder (plane facing the viewer)."""
    S = Sign(name)
    t = 0.0
    for k in range(int(laps * 8) + 1):
        a = k / 8 * 2 * np.pi
        S.key(t, H(shape, DAY_SPOT + (r * np.sin(a), r * (np.cos(a) - 1), 0), f, p))
        t += 0.075 if t else 0.25
    S.key(t + 0.2, H(shape, DAY_SPOT, f, p))
    return S


@v4('monday', ['monday'], ['MONDAY'], 'Monday', LF + 'm/monday.htm', phase=2)
def monday():
    return _day('monday', 'M', mix((UP, 1), (FWD, 0.15)), mix((FWD, 1), (LEFT, 0.3)))  # as the fingerspelled M


@v4('tuesday', ['tuesday'], ['TUESDAY'], 'Tuesday', LF + 't/tuesday.htm', phase=2)
def tuesday():
    return _day('tuesday', 'T', mix((UP, 1), (FWD, 0.15)), mix((FWD, 1), (LEFT, 0.3)))  # as the fingerspelled T


@v4('wednesday', ['wednesday'], ['WEDNESDAY'], 'Wednesday', LF + 'w/wednesday.htm', phase=2)
def wednesday():
    return _day('wednesday', 'W', mix((UP, 1), (FWD, 0.2)), mix((BACK, 1), (LEFT, 0.2)))


@v4('thursday', ['thursday'], ['THURSDAY'], 'Thursday (H pointing up)', LF + 't/thursday.htm', phase=2)
def thursday():
    return _day('thursday', 'U', mix((UP, 1), (FWD, 0.25)), mix((BACK, 1), (LEFT, 0.25)))


@v4('friday', ['friday'], ['FRIDAY'], 'Friday', LF + 'f/friday.htm', phase=2)
def friday():
    return _day('friday', 'F', mix((UP, 1), (FWD, 0.15)), mix((FWD, 1), (LEFT, 0.3)))


@v4('saturday', ['saturday'], ['SATURDAY'], 'Saturday', LF + 's/saturday.htm', phase=2)
def saturday():
    return _day('saturday', 'S', mix((UP, 1), (FWD, 0.25)), mix((FWD, 1), (LEFT, 0.3)))


@v4('sunday', ['sunday'], ['SUNDAY'], 'Sunday', LF + 's/sunday.htm', phase=2)
def sunday():
    """Both open hands, palms forward, in front of the shoulders, making small mirrored circles outward."""
    S = Sign('sunday')
    t = 0.0
    for k in range(17):
        a = k / 8 * 2 * np.pi
        dx, dy = 0.03 * np.sin(a), 0.03 * (np.cos(a) - 1)
        R = H('flat', (-0.16 - dx, 1.29 + dy, 0.31), mix((UP, 1), (FWD, 0.35), (RIGHT, 0.1)), mix((FWD, 1), (LEFT, 0.1)))
        L = H('flat', (0.16 + dx, 1.29 + dy, 0.31), mix((UP, 1), (FWD, 0.35), (LEFT, 0.1)), mix((FWD, 1), (RIGHT, 0.1)))
        S.key(t, R, L)
        t += 0.1 if t else 0.25
    S.key(t + 0.2, R, L)
    return S


@v4('weekend', ['weekend'], ['WEEKEND'], 'weekend (WEEK + END)', LF + 'w/weekend.htm', phase=2)
def weekend():
    """WEEK: the right index slides across the palm of the left flat hand; END: the right flat hand slides along the
    left hand's edge and drops off its fingertips."""
    S = Sign('weekend')
    L = H('flat', (0.06, 1.24, 0.33), mix((FWD, 1), (RIGHT, 0.55)), mix((UP, 1), (RIGHT, 0.2)))
    heel, tip = palm(L, 0.03), palm(L, 0.11)
    f1, p1 = mix((FWD, 1), (LEFT, 0.5)), mix((DOWN, 1), (LEFT, 0.2))
    w0 = H('1', heel + (0.0, 0.018, 0.0), f1, p1, tip='Index3')
    w1 = H('1', tip + (-0.01, 0.018, 0.02), f1, p1, tip='Index3')
    f2, p2 = mix((FWD, 1), (LEFT, 0.3)), mix((LEFT, 1), (DOWN, 0.2))
    e0 = H('flat', heel + (-0.02, 0.02, 0.0), f2, p2)
    e1 = H('flat', tip + (-0.03, 0.01, 0.06), mix((FWD, 1), (DOWN, 0.35), (LEFT, 0.3)), p2)
    S.key(0, at(w0, y=0.04), L).key(0.2, w0, L).key(0.45, w1, L).key(0.65, e0, L).key(0.95, e1, L).key(1.2, e1, L)
    return S

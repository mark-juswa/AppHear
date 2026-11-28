"""Avatar vocabulary v4, phase 3: college / university signs (docs/avatar-vocab-v4.md), made with the baseline in
docs/avatar-lessons-learned.md. Conventions as signs_v4_p1.py. References: the Lifeprint page of each sign.

Written descriptions (Lifeprint): SEMESTER, LOSE, SCHEDULE, JOIN, GRADUATE, NUMBER, COST, PICTURE, DORM, FIRST,
INTERNET (= ONLINE); FLOOR (Lifeprint caption: show a low, flat surface).
Not authored (still fingerspelled): CHANGE, BORROW (images / video only; the drafts did not read as the signs), SUBMIT, RETURN, REQUIRE, DEADLINE, SUBJECT, SECOND (no written description on
Lifeprint or HandSpeak); ON (Lifeprint: usually left out), OR (Lifeprint: a body shift, or fingerspelled O-R).
SHOULD / OUGHT-TO / HAVE-TO are the NEED sign (Lifeprint) -> synonyms in vocab-v4.json.
"""
import numpy as np

from signkit import Sign, H, P, mix, UP, DOWN, FWD, BACK, LEFT, RIGHT
from v4kit import feasible as F, feasible_left as FL
from signs_b2 import palm
from signs_v4_p1 import v4, at, LF
from signs_v4_p1b import pair

LPALM = H('flat', (0.06, 1.23, 0.34), mix((FWD, 1), (RIGHT, 0.55)), mix((UP, 1), (RIGHT, 0.15)))   # palm up
LWALLR = H('flat', (0.06, 1.27, 0.34), mix((UP, 1), (FWD, 0.35), (RIGHT, 0.15)), mix((RIGHT, 1), (BACK, 0.15)))  # palm right


@v4('semester', ['semester', 'semesters', 'term', 'terms'], ['SEMESTER'], 'semester', LF + 's/semester.htm', phase=3)
def semester():
    """Left flat hand palm right (still); the right S hand beside it moves to the right, then down."""
    S = Sign('semester')
    f, p = mix((UP, 1), (FWD, 0.3)), mix((FWD, 1), (LEFT, 0.4))
    a = H('S', (0.0, 1.31, 0.35), f, p)
    b = at(a, x=-0.08)
    c = at(b, y=-0.07)
    S.key(0, a, LWALLR).key(0.22, a, LWALLR).key(0.5, b, LWALLR).key(0.78, c, LWALLR).key(1.05, c, LWALLR)
    return S


@v4('lose', ['lose', 'lost', 'loses', 'losing', 'misplace', 'misplaced'], ['LOSE'], 'lose (misplace)',
    LF + 'l/lose.htm', phase=3)
def lose():
    """MORE (flat-O fingertips together), then both hands drop apart, turning palms down with relaxed fingers."""
    S = Sign('lose')
    a = pair('flatO', 0.03, 1.30, 0.35, mix((UP, 1), (FWD, 0.4)), mix((LEFT, 1), (UP, 0.6)), tip='Middle4')
    b = pair('relaxed', 0.10, 1.285, 0.38, mix((FWD, 1), (LEFT, 0.2), (UP, 0.25)), mix((DOWN, 1), (BACK, 0.25)))
    S.key(0, *a).key(0.25, *a).key(0.4, *a).key(0.78, *b).key(1.05, *b)
    return S


@v4('schedule', ['schedule', 'schedules', 'timetable'], ['SCHEDULE'], 'schedule', LF + 's/schedule.htm', phase=3)
def schedule():
    """Left 5 hand, palm toward the signer, fingers to the right; the right 4 hand (palm forward) drags its
    fingertips down the left palm, then across it."""
    S = Sign('schedule')
    L = H('5', (0.05, 1.29, 0.44), mix((RIGHT, 1), (UP, 0.35)), mix((BACK, 1), (RIGHT, 0.15)))
    fv, fh = mix((UP, 1), (FWD, 0.2)), mix((LEFT, 1), (FWD, 0.5), (UP, 0.15))
    p = mix((FWD, 1), (LEFT, 0.2))
    d0 = H('4', (-0.01, 1.32, 0.385), fv, p)
    d1 = at(d0, y=-0.07)
    h0 = H('4', (-0.06, 1.27, 0.385), fh, p)
    h1 = at(h0, x=0.06)
    S.key(0, at(d0, z=-0.03), L).key(0.22, d0, L).key(0.5, d1, L).key(0.72, h0, L).key(1.0, h1, L).key(1.25, h1, L)
    return S


@v4('join', ['join', 'joined', 'joining', 'enroll', 'enrolled', 'participate'], ['JOIN'], 'join, participate',
    LF + 'j/join.htm', phase=3)
def join():
    """Left C hand, opening to the right; the right H hand (fingers forward-down) moves into the C."""
    S = Sign('join')
    L = H('C', (0.05, 1.25, 0.36), mix((FWD, 1), (UP, 0.5)), mix((RIGHT, 1), (BACK, 0.2)))
    f, p = mix((FWD, 1), (DOWN, 0.6), (LEFT, 0.3)), mix((LEFT, 1), (DOWN, 0.2))
    a = H('U', (-0.07, 1.33, 0.36), mix((FWD, 1), (UP, 0.2)), mix((LEFT, 1), (DOWN, 0.2)))
    b = H('U', (0.005, 1.30, 0.36), f, p)
    S.key(0, a, L).key(0.22, a, L).key(0.55, b, L).key(0.9, b, L)
    return S


@v4('graduate', ['graduate', 'graduated', 'graduates', 'graduation'], ['GRADUATE'], 'graduate',
    LF + 'g/graduate.htm', phase=3)
def graduate():
    """The right G hand makes one somersault circle above the left palm and lands on it."""
    S = Sign('graduate')
    f, p = mix((FWD, 1), (LEFT, 0.2)), mix((LEFT, 1), (DOWN, 0.3))
    on = H('G', palm(LPALM, 0.07) + (-0.005, 0.012, 0), f, p, tip='Pinky2')
    c = np.asarray(on.at) + (0, 0.10, 0)
    t = 0.0
    S.key(t, H('G', c, f, p, tip='Pinky2'), LPALM)
    t = 0.22
    for k in range(1, 9):
        a = k / 8 * 2 * np.pi
        S.key(t, H('G', c + (0, 0.05 * np.sin(a), 0.05 * (1 - np.cos(a))), f, p, tip='Pinky2'), LPALM)
        t += 0.08
    S.key(t + 0.12, on, LPALM).key(t + 0.45, on, LPALM)
    return S


@v4('number', ['number', 'numbers', 'amount'], ['NUMBER'], 'number', LF + 'n/number.htm', phase=3)
def number():
    """Flat-O hands touch fingertips, separate and twist, then touch again."""
    S = Sign('number')
    c = np.array([0.0, 1.27, 0.36])
    fu, ff = mix((UP, 1), (FWD, 0.9)), mix((FWD, 1), (UP, 0.15))
    R0 = F(H('flatO', c + (-0.014, 0, 0), fu, mix((LEFT, 1), (BACK, 0.1)), tip='Middle4'), max_deg=45)
    L0 = FL(H('flatO', c + (0.014, 0, 0), fu, mix((RIGHT, 1), (BACK, 0.1)), tip='Middle4'), max_deg=45)
    R1 = H('flatO', c + (-0.05, 0, 0), mix((UP, 1), (FWD, 0.8)), mix((LEFT, 1), (BACK, 0.1)), tip='Middle4')
    L1 = H('flatO', c + (0.05, 0, 0), mix((UP, 1), (FWD, 0.8)), mix((RIGHT, 1), (BACK, 0.1)), tip='Middle4')
    R2 = F(H('flatO', c + (-0.014, 0, 0), ff, mix((LEFT, 1), (BACK, 0.1)), tip='Middle4'), max_deg=45)
    L2 = FL(H('flatO', c + (0.014, 0, 0), ff, mix((RIGHT, 1), (BACK, 0.1)), tip='Middle4'), max_deg=45)
    S.key(0, R0, L0).key(0.22, R0, L0).key(0.36, R0, L0).key(0.62, R1, L1).key(0.88, R2, L2).key(1.15, R2, L2)
    return S


@v4('cost', ['cost', 'costs', 'price', 'prices', 'fee', 'fees'], ['COST'], 'cost, price, fee',
    LF + 'c/cost.htm', phase=3)
def cost():
    """Left flat hand palm right; the right X hand, palm back, strikes down the left palm with the index knuckle."""
    S = Sign('cost')
    f, p = mix((LEFT, 1), (UP, 0.3)), mix((BACK, 1), (DOWN, 0.2))
    surf = palm(LWALLR, 0.03) + (-0.028, 0, 0)
    a = H('X', surf + (0, 0.04, 0), f, p)
    b = H('X', surf + (0, -0.035, 0), f, p)
    S.key(0, at(a, x=-0.04), LWALLR).key(0.22, a, LWALLR).key(0.42, b, LWALLR).key(0.8, b, LWALLR)
    return S


@v4('picture', ['picture', 'pictures', 'photo', 'photos', 'photograph'], ['PICTURE'], 'picture, photo',
    LF + 'p/picture.htm', phase=3)
def picture():
    """The right C hand beside the cheek moves down and lands on the left palm (palm right)."""
    S = Sign('picture')
    a = H('C', P('cheek', -0.10, -0.10, 0.03), mix((UP, 1), (FWD, 0.3)), mix((LEFT, 1), (FWD, 0.8)))
    b = H('C', palm(LWALLR, 0.065) + (-0.035, 0, 0), mix((UP, 1), (FWD, 0.3)), mix((LEFT, 1), (FWD, 0.15)))
    S.key(0, a, LWALLR).key(0.25, a, LWALLR).key(0.62, b, LWALLR).key(0.95, b, LWALLR)
    return S


@v4('dorm', ['dorm', 'dorms', 'dormitory', 'dormitories'], ['DORM'], 'dorm (D-initialized HOME)',
    LF + 'd/dorm.htm', phase=3)
def dorm():
    """D hand touches the cheek near the mouth, then the cheek near the ear (the HOME movement)."""
    S = Sign('dorm')
    f, p = mix((UP, 1), (FWD, 0.35)), mix((LEFT, 1), (BACK, 0.45))
    m = F(H('D', P('cheek', 0.008, -0.035, 0.014), f, p, tip='Thumb4'), max_deg=35)
    e = F(H('D', P('cheek', -0.008, 0.005, 0.004), f, p, tip='Thumb4'), max_deg=35)
    S.key(0, at(m, z=0.04)).key(0.22, m).key(0.32, m).key(0.48, at(m, z=0.03, x=-0.01)).key(0.66, e).key(0.95, e)
    return S


@v4('first', ['first', 'firstly', 'first place'], ['FIRST'], 'first', LF + 'f/first.htm', phase=3)
def first():
    """Left 10 hand (thumb up, the first item of a list); the right index strikes the left thumb tip and moves past."""
    S = Sign('first')
    L = H('10', (0.05, 1.24, 0.35), mix((FWD, 1), (UP, 0.5), (RIGHT, 0.1)), mix((RIGHT, 1), (BACK, 0.2)))
    thumb = np.asarray(L.at) + (-0.01, 0.07, 0.02)
    f, p = mix((LEFT, 1), (FWD, 0.4), (DOWN, 0.3)), mix((DOWN, 1), (BACK, 0.5))
    a = H('1', thumb + (-0.03, 0.04, 0), f, p, tip='Index4')
    b = H('1', thumb + (0.0, 0.012, 0), f, p, tip='Index4')
    c = H('1', thumb + (0.02, -0.02, 0.01), f, p, tip='Index4')
    S.key(0, at(a, x=-0.03), L).key(0.22, a, L).key(0.4, b, L).key(0.52, c, L).key(0.85, c, L)
    return S


@v4('internet', ['internet', 'online', 'web'], ['INTERNET'], 'internet, online', LF + 'i/internet.htm', phase=3)
def internet():
    """Open-8 hands, bent middle fingers toward each other; the hands pass forward and back alternately, the middle
    fingertips brushing as they pass."""
    S = Sign('internet')

    def k(d):
        R = H('open8', (-0.07, 1.24, 0.36 + d), mix((FWD, 1), (UP, 0.5)), mix((LEFT, 1), (BACK, 0.1)))
        L = H('open8', (0.07, 1.24, 0.36 - d), mix((FWD, 1), (UP, 0.5)), mix((RIGHT, 1), (BACK, 0.1)))
        return R, L
    t = 0.0
    for d in (0, 0.04, -0.04, 0.04, -0.04, 0):
        S.key(t, *k(d))
        t += 0.17 if t else 0.25
    S.key(t + 0.2, *k(0))
    return S


# CHANGE deferred (2026-11-28): Lifeprint images only; the draft did not read as the sign. Not registered.
def change():
    """X hands, the right above the left, palms toward each other; they twist half a turn around each other so their
    places swap (standard dictionary form; Lifeprint shows images)."""
    S = Sign('change')
    c = np.array([0.0, 1.28, 0.44])
    t = 0.0
    for k in range(5):
        th = k / 4 * np.pi * 0.85
        u = np.cos(th) * np.array(UP, float) + np.sin(th) * np.array(RIGHT, float)
        R = H('X', c + 0.03 * u + (-0.035, 0, 0), FWD, -u)
        L = H('X', c - 0.03 * u + (0.035, 0, 0), FWD, u)
        S.key(t, R, L)
        if k == 0:
            S.key(0.22, R, L)
            t = 0.22
        t += 0.14
    S.key(t + 0.2, R, L)
    return S


@v4('floor', ['floor', 'floors', 'ground'], ['FLOOR'], 'floor (standard form: a low flat surface)',
    LF + 'f/floor.htm', phase=3)
def floor():
    """Both flat hands palm down, index sides together, low in front of the body, move apart sideways (Lifeprint:
    show a low, flat surface)."""
    S = Sign('floor')
    a = pair('flat', 0.03, 1.15, 0.36, mix((FWD, 1), (LEFT, 0.3)), DOWN)
    b = pair('flat', 0.17, 1.15, 0.36, mix((FWD, 1), (LEFT, 0.3)), DOWN)
    S.key(0, *a).key(0.25, *a).key(0.65, *b).key(0.95, *b)
    return S


# BORROW deferred (2026-11-28): Lifeprint video only; the draft did not read as the sign. Not registered.
def borrow():
    """K hands crossed at the wrists, the right on top, move in toward the signer (standard dictionary form; Lifeprint
    links a video only)."""
    S = Sign('borrow')
    f = mix((FWD, 1), (UP, 0.6))
    R0 = H('K', (-0.015, 1.30, 0.42), f, mix((LEFT, 1), (DOWN, 0.2)))
    L0 = H('K', (0.02, 1.26, 0.42), f, mix((RIGHT, 1), (DOWN, 0.2)))
    R1, L1 = at(R0, z=-0.08, y=0.02), at(L0, z=-0.08, y=0.02)
    S.key(0, R0, L0).key(0.25, R0, L0).key(0.62, R1, L1).key(0.95, R1, L1)
    return S

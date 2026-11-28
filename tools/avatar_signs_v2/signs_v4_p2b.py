"""Avatar vocabulary v4, phase 2b: school and classroom signs (docs/avatar-vocab-v4.md), made with the baseline in
docs/avatar-lessons-learned.md. Conventions as signs_v4_p1.py. References: the Lifeprint page of each sign (HandSpeak
where named). MATH, SCIENCE, ENGLISH, ART, STAND: the Lifeprint pages show images only -- authored from the standard
dictionary form (docstring says so). Not authored: PEN and BUS (Lifeprint: fingerspelled), PARTNER, PROJECT, COPY,
CHECK, NOTES, ART, MATH (no reliable written description found; the ART draft did not read as the sign).
"""
import numpy as np

from signkit import Sign, H, P, mix, fixed, UP, DOWN, FWD, BACK, LEFT, RIGHT
from v4kit import feasible as F
from signs_b2 import palm
from signs_v4_p1 import v4, at, LF, HS
from signs_v4_p1b import pair, mirror_dir

LPALM = H('flat', (0.06, 1.23, 0.33), mix((FWD, 1), (RIGHT, 0.55)), mix((UP, 1), (RIGHT, 0.15)))   # left palm up (book)
LWALLR = H('flat', (0.06, 1.27, 0.33), mix((UP, 1), (FWD, 0.35), (RIGHT, 0.15)), mix((RIGHT, 1), (BACK, 0.15)))  # palm right


def _taps(S, t, up, down, L=None, n=2, step=0.17):
    for _ in range(n):
        S.key(t, up, L).key(t + step, down, L)
        t += 2 * step
    return t


# ---------------------------------------------------------------- classroom
@v4('question', ['question', 'questions'], ['QUESTION'], 'a question', HS + '1754/', phase=2)
def question():
    """Index traces a question mark in the air, palm forward, crooking into X at the bottom with a small forward dot."""
    S = Sign('question')
    p = mix((FWD, 1), (LEFT, 0.2))
    pts = [(-0.11, 1.37, 0.33, '1'), (-0.14, 1.39, 0.33, '1'), (-0.165, 1.35, 0.33, '1'), (-0.14, 1.31, 0.33, 'X'),
           (-0.135, 1.27, 0.33, 'X'), (-0.135, 1.24, 0.37, 'X')]
    t = 0.0
    for x, y, z, sh in pts:
        S.key(t, H(sh, (x, y - 0.1, z), mix((UP, 1), (FWD, 0.15)), p))
        t += 0.14 if t else 0.25
    S.key(t + 0.25, H('X', (-0.135, 1.17, 0.37), mix((UP, 1), (FWD, 0.15)), p))
    return S


@v4('answer', ['answer', 'answers', 'reply', 'respond', 'response'], ['ANSWER'], 'answer, reply', HS + '90/', phase=2)
def answer():
    """Index fingers up, the right one at the chin, the left lower in front; both tip forward and out together."""
    S = Sign('answer')
    r0 = F(H('1', P('mouth', -0.006, -0.016, 0.016), mix((UP, 1), (FWD, 0.3)), mix((LEFT, 1), (BACK, 0.2)), tip='Index4'),
           max_deg=30)
    l0 = H('1', (0.04, 1.27, 0.32), mix((UP, 1), (FWD, 0.2)), mix((RIGHT, 1), (BACK, 0.2)))
    r1 = H('1', (-0.07, 1.30, 0.40), mix((FWD, 1), (UP, 0.35)), mix((LEFT, 1), (DOWN, 0.3)))
    l1 = H('1', (0.04, 1.22, 0.39), mix((FWD, 1), (UP, 0.35)), mix((RIGHT, 1), (DOWN, 0.3)))
    S.key(0, at(r0, z=0.04), l0).key(0.2, r0, l0).key(0.32, r0, l0).key(0.7, r1, l1).key(1.0, r1, l1)
    return S


@v4('test', ['test', 'tests', 'exam', 'exams', 'quiz'], ['TEST'], 'test, exam', LF + 't/test.htm', phase=2)
def test():
    """Both index fingers up at shoulder height move down, crooking into X (a question-mark path), then open into
    palm-down 5 hands."""
    S = Sign('test')
    a = pair('1', 0.10, 1.33, 0.32, mix((UP, 1), (FWD, 0.2)), mix((FWD, 1), (LEFT, 0.3)))
    b = pair('X', 0.11, 1.26, 0.34, mix((UP, 1), (FWD, 0.4)), mix((FWD, 1), (LEFT, 0.3)))
    c = pair('5', 0.13, 1.21, 0.35, mix((FWD, 1), (LEFT, 0.25)), DOWN)
    S.key(0, *a).key(0.22, *a).key(0.5, *b).key(0.78, *c).key(1.05, *c)
    return S


@v4('homework', ['homework', 'assignment', 'assignments'], ['HOMEWORK'], 'homework (HOME + WORK)',
    LF + 'h/homework.htm', phase=2)
def homework():
    """HOME: flat-O fingertips touch the cheek once; WORK: the right S strikes the back of the left S once."""
    S = Sign('homework')
    home = F(H('flatO', P('cheek', -0.004, -0.02, 0.01), mix((UP, 1), (FWD, 0.4)), mix((LEFT, 1), (BACK, 0.4)),
               tip='Middle4'))
    L = H('S', (0.04, 1.23, 0.32), mix((FWD, 1), (RIGHT, 0.45)), DOWN)
    w0 = H('S', (-0.03, 1.31, 0.31), mix((FWD, 1), (LEFT, 0.45)), DOWN)
    w1 = H('S', (-0.03, 1.27, 0.31), mix((FWD, 1), (LEFT, 0.45)), DOWN)
    S.key(0, at(home, z=0.04), L).key(0.2, home, L).key(0.32, home, L).key(0.7, w0, L).key(0.86, w1, L)
    S.key(1.15, w1, L)
    return S


@v4('study', ['study', 'studying', 'studied'], ['STUDY'], 'study', LF + 's/study.htm', phase=2)
def study():
    """Left flat hand palm up (the book); the right open hand above it, fingers aimed at it, wiggling."""
    S = Sign('study')
    f, p = mix((DOWN, 0.8), (FWD, 1), (LEFT, 0.4)), mix((DOWN, 1), (BACK, 0.6), (LEFT, 0.2))
    a = H('5', (-0.05, 1.38, 0.24), f, p)
    b = H('curved', (-0.05, 1.375, 0.245), f, p)
    t = 0.0
    S.key(t, a, LPALM)
    t = 0.25
    for k in range(6):
        S.key(t, b if k % 2 == 0 else a, LPALM)
        t += 0.12
    S.key(t + 0.2, a, LPALM)
    return S


@v4('page', ['page', 'pages'], ['PAGE'], 'page', LF + 'p/page.htm', phase=2)
def page():
    """Left flat hand palm up; the right A hand's thumb tip strikes backward across the left palm twice."""
    S = Sign('page')
    f, p = mix((FWD, 1), (LEFT, 0.3), (UP, 0.4)), mix((LEFT, 1), (DOWN, 0.4))
    a = H('10', palm(LPALM, 0.10) + (0, 0.012, 0), f, p, tip='Thumb4')
    b = H('10', palm(LPALM, 0.05) + (0, 0.012, 0), f, p, tip='Thumb4')
    up = at(a, y=0.03)
    S.key(0, up, LPALM).key(0.2, a, LPALM).key(0.36, b, LPALM).key(0.52, up, LPALM).key(0.68, a, LPALM)
    S.key(0.84, b, LPALM).key(1.1, b, LPALM)
    return S


@v4('pencil', ['pencil', 'pencils'], ['PENCIL'], 'pencil', LF + 'p/pencil.htm', phase=2)
def pencil():
    """A pencil grip near the mouth moves down to the left palm and writes across it."""
    S = Sign('pencil')
    m = H('babyO', P('mouth', -0.01, -0.01, 0.05), mix((UP, 1), (FWD, 0.5), (LEFT, 0.2)), mix((LEFT, 1), (BACK, 0.3)))
    f, p = mix((FWD, 1), (DOWN, 0.6), (LEFT, 0.3)), mix((LEFT, 1), (DOWN, 0.2))
    w = [H('babyO', palm(LPALM, d) + (dx, 0.03, 0), f, p) for d, dx in ((0.05, 0.0), (0.07, -0.015), (0.09, 0.0),
                                                                        (0.11, -0.015))]
    S.key(0, m, LPALM).key(0.25, m, LPALM).key(0.6, w[0], LPALM)
    t = 0.6
    for k in w[1:]:
        t += 0.13
        S.key(t, k, LPALM)
    S.key(t + 0.25, w[-1], LPALM)
    return S


@v4('library', ['library', 'libraries'], ['LIBRARY'], 'library', LF + 'l/library.htm', phase=2)
def library():
    """L hand, palm forward, one clockwise circle (signer's view) in front of the right shoulder."""
    S = Sign('library')
    c = np.array([-0.16, 1.30, 0.34])
    f, p = mix((UP, 1), (FWD, 0.15)), mix((FWD, 1), (LEFT, 0.3))
    t = 0.0
    for k in range(9):
        a = -k / 8 * 2 * np.pi
        S.key(t, H('L', c + (0.035 * np.sin(a), 0.035 * (np.cos(a) - 1), 0), f, p))
        t += 0.1 if t else 0.25
    S.key(t + 0.25, H('L', c, f, p))
    return S


@v4('bathroom', ['bathroom', 'restroom', 'toilet', 'washroom', 'comfort room', 'cr'], ['BATHROOM'],
    'bathroom, restroom', LF + 'b/bathroom.htm', phase=2)
def bathroom():
    """T hand, palm facing away, shakes side to side a couple of times."""
    S = Sign('bathroom')
    f, p = mix((UP, 1), (FWD, 0.15)), mix((FWD, 1), (LEFT, 0.3))
    a = H('T', (-0.16, 1.30, 0.34), f, p)
    S.key(0, a).key(0.22, a)
    t = 0.22
    for k in range(4):
        t += 0.11
        S.key(t, at(a, x=0.018 if k % 2 == 0 else -0.018))
    S.key(t + 0.12, a).key(t + 0.4, a)
    return S


@v4('lunch', ['lunch'], ['LUNCH'], 'lunch (initialized EAT)', LF + 'l/lunch.htm', phase=2)
def lunch():
    """L hand at the mouth with the EAT movement: the thumb comes to the lips twice."""
    S = Sign('lunch')
    on = F(H('L', P('mouth', -0.005, -0.005, 0.016), mix((UP, 1), (FWD, 0.3), (LEFT, 0.3)), mix((LEFT, 1), (BACK, 0.4)),
             tip='Thumb4'))
    off = at(on, z=0.035)
    S.key(0, off).key(0.2, on).key(0.36, off).key(0.52, on).key(0.85, on)
    return S


@v4('breakfast', ['breakfast'], ['BREAKFAST'], 'breakfast (initialized EAT)', LF + 'b/breakfast.htm', phase=2)
def breakfast():
    """B hand in front of the mouth, a small rotation like eating soup, not touching the lips."""
    S = Sign('breakfast')
    c = np.asarray(P('mouth', -0.02, -0.07, 0.10))
    f, p = mix((LEFT, 1), (FWD, 0.5), (UP, 0.15)), mix((UP, 1), (BACK, 0.45))
    t = 0.0
    for k in range(13):
        a = k / 6 * 2 * np.pi
        S.key(t, H('flat', c + (0.012 * np.sin(a), 0.012 * np.cos(a), 0.008 * np.sin(a)), f, p, tip='Middle1'))
        t += 0.09 if t else 0.25
    S.key(t + 0.2, H('flat', c, f, p, tip='Middle1'))
    return S


@v4('group', ['group', 'groups', 'team'], ['GROUP'], 'group', LF + 'g/group.htm', phase=2)
def group():
    """Curved open hands, palms forward-in, index sides together; they move apart and forward around a ball and meet
    again, palms toward the signer."""
    S = Sign('group')
    a = pair('curved', 0.045, 1.22, 0.35, mix((UP, 0.7), (FWD, 1)), mix((FWD, 0.6), (LEFT, 1)))
    m = pair('curved', 0.13, 1.22, 0.40, mix((UP, 0.7), (FWD, 1)), mix((LEFT, 1), (FWD, 0.2)))
    b = pair('curved', 0.07, 1.22, 0.45, mix((UP, 0.7), (FWD, 1)), mix((BACK, 1), (LEFT, 0.8)))
    S.key(0, *a).key(0.22, *a).key(0.5, *m).key(0.78, *b).key(1.05, *b)
    return S


@v4('grade', ['grade', 'grades', 'grade level'], ['GRADE'], 'grade (school level)', LF + 'g/grade.htm', phase=2)
def grade():
    """G hand taps down onto the left palm twice (the SCHOOL movement, initialized)."""
    S = Sign('grade')
    f, p = mix((FWD, 1), (LEFT, 0.5)), mix((DOWN, 0.4), (LEFT, 1))
    on = H('G', palm(LPALM, 0.07) + (-0.005, 0.03, 0), f, p)
    up = at(on, y=0.05)
    S.key(0, up, LPALM)
    t = _taps(S, 0.2, up, on, LPALM)
    S.key(t + 0.2, on, LPALM)
    return S


# MATH deferred (2026-11-28): Lifeprint gives only "M hands, double movement"; the draft failed the elbow gate.
def math():
    """M hands; the right M brushes across the left M twice (standard dictionary form; Lifeprint shows images)."""
    S = Sign('math')
    L = H('M', (0.07, 1.25, 0.41), mix((UP, 1), (FWD, 0.7), (LEFT, 0.3)), mix((BACK, 1), (LEFT, 0.4)))
    a = H('M', (-0.10, 1.30, 0.40), mix((UP, 1), (FWD, 0.5), (LEFT, 0.15)), mix((BACK, 1), (LEFT, 0.3)))
    b = H('M', (0.01, 1.28, 0.42), mix((UP, 1), (FWD, 0.5), (LEFT, 0.15)), mix((BACK, 1), (LEFT, 0.3)))
    S.key(0, a, L).key(0.2, a, L).key(0.38, b, L).key(0.56, a, L).key(0.74, b, L).key(1.0, b, L)
    return S


@v4('science', ['science', 'sciences'], ['SCIENCE'], 'science (standard form: pouring A hands)',
    LF + 's/science.htm', phase=2)
def science():
    """A hands, thumbs down, pour alternately in small circles in front of the shoulders (standard dictionary form;
    Lifeprint: pouring chemicals from test tubes, images only)."""
    S = Sign('science')
    t = 0.0
    for k in range(13):
        a = k / 6 * 2 * np.pi
        R = H('A', (-0.12 + 0.02 * np.sin(a), 1.30 + 0.025 * np.cos(a), 0.33), mix((FWD, 1), (UP, 0.2)), RIGHT)
        b = a + np.pi
        L = H('A', (0.12 - 0.02 * np.sin(b), 1.30 + 0.025 * np.cos(b), 0.33), mix((FWD, 1), (UP, 0.2)), LEFT)
        S.key(t, R, L)
        t += 0.1 if t else 0.25
    S.key(t + 0.2, R, L)
    return S


@v4('english', ['english'], ['ENGLISH'], 'English (standard form)', LF + 'e/english.htm', phase=2)
def english():
    """The right curved hand holds the back of the left flat hand (palm down) and both pull back toward the body
    (standard dictionary form; Lifeprint shows images)."""
    S = Sign('english')
    L0 = H('flat', (0.03, 1.24, 0.36), mix((RIGHT, 1), (FWD, 0.4)), DOWN)
    R0 = H('curved', np.asarray(L0.at) + (-0.03, 0.035, 0.02), mix((LEFT, 1), (FWD, 0.6)), mix((DOWN, 1), (BACK, 0.2)))
    L1, R1 = at(L0, z=-0.06), at(R0, z=-0.06)
    S.key(0, at(R0, y=0.04), L0).key(0.22, R0, L0).key(0.36, R0, L0).key(0.7, R1, L1).key(1.0, R1, L1)
    return S


@v4('history', ['history'], ['HISTORY'], 'history', LF + 'h/history.htm', phase=2)
def history():
    """H hand, fingers forward-down, palm left, moves down, up, down."""
    S = Sign('history')
    f, p = mix((FWD, 1), (DOWN, 0.4)), mix((LEFT, 1), (DOWN, 0.1))
    a = H('U', (-0.14, 1.32, 0.33), f, p)
    b = at(a, y=-0.045)
    S.key(0, a).key(0.2, a).key(0.38, b).key(0.56, a).key(0.74, b).key(1.0, b)
    return S


# ART deferred (2026-11-28): no written reference and the draft did not read as the sign; not registered.
def art():
    """The right little finger draws a wavy line down the left palm (standard dictionary form; Lifeprint images)."""
    S = Sign('art')
    f, p = mix((LEFT, 1), (FWD, 0.4), (UP, 0.3)), mix((DOWN, 0.3), (LEFT, 0.4), (FWD, 1))
    pts = [palm(LWALLR, 0.11), palm(LWALLR, 0.085) + (0, 0, 0.012), palm(LWALLR, 0.06) + (0, 0, -0.012),
           palm(LWALLR, 0.035)]
    ref = F(H('I', pts[0] + (-0.012, 0, 0), f, p, tip='Pinky4'))
    keys = [H('I', q + (-0.012, 0, 0), ref.f, ref.p, tip='Pinky4') for q in pts]
    S.key(0, at(keys[0], x=-0.04), LWALLR)
    t = 0.2
    for k in keys:
        S.key(t, k, LWALLR)
        t += 0.17
    S.key(t + 0.2, keys[-1], LWALLR)
    return S


def _college(name, shape):
    """Right hand palm down on the left palm, then lifts in an upward circle (COLLEGE; U hand = UNIVERSITY)."""
    S = Sign(name)
    on = H(shape, palm(LPALM, 0.07) + (-0.01, 0.025, 0), mix((FWD, 1), (LEFT, 0.5)), DOWN)
    t = 0.0
    S.key(t, at(on, y=0.04), LPALM)
    S.key(0.2, on, LPALM)
    t = 0.32
    for k in range(1, 9):
        a = k / 8 * 2 * np.pi
        S.key(t, at(on, x=-0.035 * np.sin(a), y=0.02 + k * 0.012, z=0.035 * (1 - np.cos(a)) * 0.5), LPALM)
        t += 0.09
    S.key(t + 0.2, at(on, y=0.02 + 8 * 0.012), LPALM)
    return S


@v4('college', ['college', 'colleges'], ['COLLEGE'], 'college', LF + 'c/college.htm', phase=2)
def college():
    return _college('college', 'flat')


@v4('university', ['university', 'universities'], ['UNIVERSITY'], 'university (U-initialized COLLEGE)',
    LF + 'u/university.htm', phase=2)
def university():
    return _college('university', 'U')


@v4('practice', ['practice', 'practicing', 'rehearse', 'exercise'], ['PRACTICE'], 'practice',
    LF + 'p/practice.htm', phase=2)
def practice():
    """The right A hand brushes back and forth along the top of the left index finger (polishing)."""
    S = Sign('practice')
    L = H('1', (0.05, 1.24, 0.33), mix((FWD, 0.5), (RIGHT, 1)), mix((DOWN, 1), (BACK, 0.3)))
    tipL = np.asarray(L.at) + mix((FWD, 0.5), (RIGHT, 1)) * 0.09
    f, p = mix((FWD, 1), (LEFT, 0.3)), mix((DOWN, 1), (LEFT, 0.2))
    a = H('A', tipL + (0.035, 0.03, 0), f, p)
    b = H('A', tipL + (-0.01, 0.03, 0), f, p)
    S.key(0, at(a, y=0.04), L)
    t = 0.2
    for k in range(5):
        S.key(t, a if k % 2 == 0 else b, L)
        t += 0.15
    S.key(t + 0.2, a, L)
    return S


@v4('explain', ['explain', 'explained', 'explanation', 'describe', 'describe'], ['EXPLAIN'], 'explain',
    LF + 'e/explain.htm', phase=2)
def explain():
    """F hands, fingers forward, palms facing each other; they move forward and back alternately, twice."""
    S = Sign('explain')

    def k(d):
        R = H('F', (-0.07, 1.27, 0.33 + d), mix((FWD, 1), (UP, 0.3)), mix((LEFT, 1), (UP, 0.3)))
        L = H('F', (0.07, 1.27, 0.33 - d), mix((FWD, 1), (UP, 0.3)), mix((RIGHT, 1), (UP, 0.3)))
        return R, L
    t = 0.0
    for d in (0, 0.035, -0.035, 0.035, -0.035, 0):
        S.key(t, *k(d))
        t += 0.17 if t else 0.25
    S.key(t + 0.2, *k(0))
    return S


@v4('attention', ['attention', 'pay attention', 'focus', 'concentrate'], ['ATTENTION'], 'pay attention, focus',
    LF + 'a/attention.htm', phase=2)
def attention():
    """Flat hands beside the face like blinders, palms facing each other, move straight forward."""
    S = Sign('attention')
    a = pair('flat', 0.10, 1.45, 0.20, mix((UP, 1), (FWD, 0.5)), LEFT)
    b = pair('flat', 0.09, 1.36, 0.36, mix((FWD, 1), (UP, 0.6)), LEFT)
    S.key(0, *a).key(0.25, *a).key(0.65, *b).key(0.95, *b)
    return S


@v4('quiet', ['quiet', 'be quiet', 'shh', 'silent', 'hush'], ['QUIET'], 'quiet, shh', LF + 'q/quiet.htm', phase=2)
def quiet():
    """Index finger up against the lips (SHH), a slight lean forward."""
    S = Sign('quiet')
    on = F(H('1', P('mouth', -0.003, 0.0, 0.012), mix((UP, 1), (FWD, 0.15)), mix((LEFT, 1), (BACK, 0.4)),
             tip='Index3'), max_deg=40)
    S.key(0, at(on, z=0.04)).key(0.25, on, head=(4, 0, 0)).key(0.75, on, head=(4, 0, 0)).key(0.95, on)
    return S


@v4('stand', ['stand', 'stand up', 'standing'], ['STAND'], 'stand (standard form: V on the palm)',
    LF + 's/stand.htm', phase=2)
def stand():
    """Upside-down V (two legs) lands on the left palm (Lifeprint: upside-down V; images show the rest)."""
    S = Sign('stand')
    L = H('flat', (0.05, 1.22, 0.37), mix((FWD, 1), (RIGHT, 0.55)), mix((UP, 1), (RIGHT, 0.15)))
    f, p = mix((DOWN, 1), (FWD, 0.6)), mix((BACK, 1), (LEFT, 0.3))
    on = F(H('V', palm(L, 0.07) + (-0.01, 0.012, 0), f, p, tip='Middle4'))
    S.key(0, at(on, y=0.08), L).key(0.25, at(on, y=0.08), L).key(0.55, on, L).key(0.9, on, L)
    return S


@v4('late', ['late'], ['LATE'], 'late (as NOT-YET without its mouth)', HS + '1236/', phase=2)
def late():
    """Flat hand beside the hip, palm back, swings back from the elbow (NOT-YET without the TH mouth; HandSpeak)."""
    import signs_v4_p1b
    S = signs_v4_p1b.not_yet()
    S.name = 'late'
    S.face = None
    S.keys = [(tk, R, L, e, (0, 0, 0)) for tk, R, L, e, _ in S.keys]   # no head shake
    return S

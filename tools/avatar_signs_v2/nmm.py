"""ASL non-manual markers (NMM) for the resident avatar: facial expression, head movement, mouth morphemes.

Standard part of every avatar sign since v4 (2026-11-28, user review: "make facial expressions a standard part of
our 3D sign language assets"). A sign gets markers only when its grammar or meaning calls for them; most signs stay
neutral. Sources (links only, nothing copied):
- WH-question: brows down / furrowed, head tilted slightly back (Lifeprint non-manual markers; HandSpeak topic 73).
- Rhetorical WHAT: brows raised (yes/no-question brows; HandSpeak topic 72) -- not the WH brows.
- Negation: head shake with a slight frown (Lifeprint negation page).
- Affirmation: head nod.
- Mouth morphemes (HandSpeak topic 95 / 192): OO = small, CHA = very big, TH is part of NOT-YET.
- Emotion / attitude signs (HAPPY, SAD, SORRY, TIRED, SICK, BAD, WORRY ...): the face carries the meaning of the
  sign. The references give no intensity, so faces are kept moderate (weights 0.2-0.6), never exaggerated.

A marker = morph weights (ARKit-style targets on the avatar) + an optional head pattern. Weights ease in just before
the sign starts and out after it ends; head patterns run inside the sign. MARKERS and SIGNS are the reviewed table.
"""
import numpy as np

MARKERS = {
    'wh':       {'face': {'browDownLeft': 0.85, 'browDownRight': 0.85, 'eyeSquintLeft': 0.25, 'eyeSquintRight': 0.25},
                 'head': ('tilt_back', 4)},
    'yn':       {'face': {'browInnerUp': 0.65, 'browOuterUpLeft': 0.55, 'browOuterUpRight': 0.55,
                          'eyeWideLeft': 0.2, 'eyeWideRight': 0.2}, 'head': ('lean', 4)},
    'neg':      {'face': {'browDownLeft': 0.3, 'browDownRight': 0.3, 'mouthFrownLeft': 0.3, 'mouthFrownRight': 0.3},
                 'head': ('shake', 9)},
    'affirm':   {'face': {}, 'head': ('nod', 7)},
    'pleasant': {'face': {'mouthSmileLeft': 0.3, 'mouthSmileRight': 0.3}},
    'thanks':   {'face': {'mouthSmileLeft': 0.35, 'mouthSmileRight': 0.35}, 'head': ('nod', 4)},
    'polite':   {'face': {'browInnerUp': 0.3, 'mouthSmileLeft': 0.2, 'mouthSmileRight': 0.2}},
    'happy':    {'face': {'mouthSmileLeft': 0.55, 'mouthSmileRight': 0.55, 'cheekSquintLeft': 0.3,
                          'cheekSquintRight': 0.3, 'eyeSquintLeft': 0.15, 'eyeSquintRight': 0.15}},
    'delight':  {'face': {'mouthSmileLeft': 0.45, 'mouthSmileRight': 0.45, 'browInnerUp': 0.3,
                          'browOuterUpLeft': 0.2, 'browOuterUpRight': 0.2}},
    'sad':      {'face': {'browInnerUp': 0.6, 'mouthFrownLeft': 0.4, 'mouthFrownRight': 0.4, 'eyesLookDown': 0.15},
                 'head': ('down', 4)},
    'tired':    {'face': {'eyeBlinkLeft': 0.35, 'eyeBlinkRight': 0.35, 'browInnerUp': 0.3, 'mouthFrownLeft': 0.2,
                          'mouthFrownRight': 0.2}, 'head': ('down', 5)},
    'unwell':   {'face': {'browDownLeft': 0.3, 'browDownRight': 0.3, 'browInnerUp': 0.3, 'noseSneerLeft': 0.25,
                          'noseSneerRight': 0.25, 'mouthFrownLeft': 0.35, 'mouthFrownRight': 0.35,
                          'eyeSquintLeft': 0.3, 'eyeSquintRight': 0.3}},
    'dislike':  {'face': {'browDownLeft': 0.3, 'browDownRight': 0.3, 'noseSneerLeft': 0.3, 'noseSneerRight': 0.3,
                          'mouthFrownLeft': 0.35, 'mouthFrownRight': 0.35}},
    'worry':    {'face': {'browInnerUp': 0.6, 'mouthFrownLeft': 0.3, 'mouthFrownRight': 0.3}},
    'concern':  {'face': {'browDownLeft': 0.25, 'browDownRight': 0.25, 'mouthFrownLeft': 0.2, 'mouthFrownRight': 0.2}},
    'cold':     {'face': {'mouthStretchLeft': 0.35, 'mouthStretchRight': 0.35, 'eyeSquintLeft': 0.35,
                          'eyeSquintRight': 0.35}},
    'oo':       {'face': {'mouthPucker': 0.6, 'mouthFunnel': 0.3, 'eyeSquintLeft': 0.2, 'eyeSquintRight': 0.2}},
    'cha':      {'face': {'jawOpen': 0.3, 'mouthStretchLeft': 0.25, 'mouthStretchRight': 0.25,
                          'browInnerUp': 0.2}},
    'th':       {'face': {'viseme_TH': 0.7}},
    'careful':  {'face': {'eyeSquintLeft': 0.25, 'eyeSquintRight': 0.25, 'mouthPressLeft': 0.3, 'mouthPressRight': 0.3}},
    'unsure':   {'face': {'browInnerUp': 0.35, 'mouthPressLeft': 0.2, 'mouthPressRight': 0.2}},
    'shh':      {'face': {'mouthPucker': 0.55, 'mouthFunnel': 0.2}},
    'focus':    {'face': {'browDownLeft': 0.2, 'browDownRight': 0.2, 'eyeSquintLeft': 0.2, 'eyeSquintRight': 0.2}},
    # phase 4 (moderate, as the other emotion faces): ANGRY (Lifeprint: the angry face is very important), BORED,
    # HURT (Lifeprint: the more it hurts, the more the face shows it)
    'angry':    {'face': {'browDownLeft': 0.6, 'browDownRight': 0.6, 'eyeSquintLeft': 0.3, 'eyeSquintRight': 0.3,
                          'noseSneerLeft': 0.2, 'noseSneerRight': 0.2, 'mouthPressLeft': 0.3, 'mouthPressRight': 0.3}},
    'bored':    {'face': {'eyeBlinkLeft': 0.3, 'eyeBlinkRight': 0.3, 'mouthPressLeft': 0.25, 'mouthPressRight': 0.25,
                          'mouthFrownLeft': 0.1, 'mouthFrownRight': 0.1}},
    'pain':     {'face': {'browDownLeft': 0.35, 'browDownRight': 0.35, 'browInnerUp': 0.3, 'eyeSquintLeft': 0.4,
                          'eyeSquintRight': 0.4, 'mouthStretchLeft': 0.3, 'mouthStretchRight': 0.3}},
}

# sign id (Original catalog / v4 id) -> markers; 'head': False when the authored clip already moves the head
SIGNS = {
    # questions
    'what': ['wh'], 'where': ['wh'], 'when': ['wh'], 'who': ['wh'], 'why': ['wh'], 'how': ['wh'], 'which': ['wh'],
    'whats_up': ['wh'], 'what_rhetorical': ['yn'],
    # negation / affirmation
    'no': ['neg'], 'not': ['neg'], 'dont': ['neg'], 'cant': ['neg'], 'dont_know': ['neg'], 'disagree': ['neg'],
    'not_yet': ['th', 'neg'],
    'yes': ['affirm'], 'agree': ['affirm'], 'sure': ['affirm'],
    # social
    'hello': ['pleasant'], 'bye': ['pleasant'], 'welcome': ['pleasant'], 'please': ['pleasant'],
    'thank_you': ['thanks'], 'excuse_me': ['polite'], 'i_love_you': ['pleasant'], 'like_affection_for': ['pleasant'],
    'love': ['pleasant'],
    # emotion / attitude
    'happy': ['happy'], 'fun': ['happy'], 'congratulations': ['delight'], 'beautiful': ['delight'],
    'wonderful': ['delight'],
    'sad': ['sad'], 'sorry': ['sad'], 'tired': ['tired'], 'exhausted': ['tired'], 'sick': ['unwell'],
    'bad': ['dislike'], 'wrong': ['dislike'], 'worry': ['worry'], 'problem': ['concern'], 'cold': ['cold'],
    # mouth morphemes
    'little_small': ['oo'], 'big': ['cha'],
    # v4 phase 1 (Lifeprint: CAREFUL with a careful expression)
    'careful': ['careful'], 'hope': ['polite'], 'maybe': ['unsure'],
    # v4 phase 2 (Lifeprint QUIET: SHH with the lips; ATTENTION: focused look)
    'quiet': ['shh'], 'attention': ['focus'],
    # phase 4
    'angry': ['angry'], 'nervous': ['worry'], 'hurt': ['pain'], 'birthday': ['pleasant'],
}
# Reviewed as neutral (the hands carry the meaning; no grammatical or affective marker). Every new sign must be in
# SIGNS or NEUTRAL: vocab_v4.py build refuses a sign without a face decision.
NEUTRAL = {'will', 'fine', 'ix', 'we', 'for', 'talk', 'forget', 'can', 'that', 'also', 'with', 'about', 'later',
           'night', 'next', 'last', 'before', 'after', 'still', 'remember', 'happen', 'sign', 'language', 'very', 'but',
           # phase 2a: numbers and days carry no marker on their own
           'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'monday', 'tuesday',
           'wednesday', 'thursday', 'friday', 'saturday', 'sunday', 'weekend',
           # phase 2b: school / classroom nouns and verbs carry no marker on their own
           'question', 'answer', 'test', 'homework', 'study', 'page', 'pencil', 'library', 'bathroom', 'lunch',
           'breakfast', 'group', 'grade', 'science', 'english', 'history', 'college', 'university',
           'practice', 'explain', 'stand', 'late',
           # phase 3: college / university nouns and verbs carry no marker on their own
           'semester', 'lose', 'schedule', 'join', 'graduate', 'number', 'cost', 'picture', 'dorm', 'first',
           'internet', 'floor',
           # phase 4
           'full', 'share', 'patient', 'put',
           # phase 5a: directional verbs carry no marker on their own (a question adds its brows)
           'help_me', 'show_me', 'give_me', 'ask_me', 'ask_you',
           # phase 6: directions, school nouns, a number, ONLY: the hands carry the meaning
           'up', 'down', 'major', 'math', 'ride', 'twenty', 'just', 'principal',
           # phase 7: school nouns / verbs
           'meeting', 'require', 'out', 'hold', 'due'}
# phase 5b: yes/no-question copies (signs_v4_q.py) carry the yn marker on top of their base sign's own markers
from signs_v4_q import QUESTION as _Q  # noqa: E402
SIGNS.update({_qid: ['yn'] for _qid in _Q})
AUTHORED_HEAD = {'not', 'cant', 'dont', 'dont_know', 'not_yet', 'agree', 'disagree'}  # v4 clips with their own head


def active_span(t, hand_dist, lead=0.15):
    """(start, end) seconds of the sign itself: hands away from rest (>= 45 % of their largest distance)."""
    on = np.where(hand_dist >= 0.45 * hand_dist.max())[0]
    if len(on) == 0:
        return float(t[0]), float(t[-1])
    return float(t[on[0]]), float(t[on[-1]])


def envelope(t, a, b, rise=0.2, fall=0.2, lead=0.1):
    x = np.clip(np.minimum((t - (a - lead)) / rise, ((b + 0.05) - t) / fall + 1), 0, 1)
    return x * x * (3 - 2 * x)


def weights(sign_id, t, a, b, names, base=None):
    """Morph weights (N, len(names)) for the sign's markers, merged (max) with existing weights `base`."""
    W = np.zeros((len(t), len(names))) if base is None else np.array(base, float)
    env = envelope(t, a, b)
    for m in SIGNS.get(sign_id, []):
        for n, w in MARKERS[m]['face'].items():
            if n in names:
                i = names.index(n)
                W[:, i] = np.maximum(W[:, i], w * env)
    return W


def head_offsets(sign_id, t, a, b):
    """Per frame (nod +down, turn +left, tilt +right) degrees for the sign's head pattern, or None."""
    if sign_id in AUTHORED_HEAD:
        return None
    pats = [MARKERS[m]['head'] for m in SIGNS.get(sign_id, []) if 'head' in MARKERS[m]]
    if not pats:
        return None
    kind, deg = pats[0]
    out = np.zeros((len(t), 3))
    env = envelope(t, a, b)
    u = np.clip((t - a) / max(b - a, 1e-6), 0, 1)
    if kind == 'shake':      # ~2 side-to-side cycles across the sign, easing in and out
        out[:, 1] = deg * np.sin(2 * np.pi * 2.0 * u) * env
    elif kind == 'nod':      # 2 small nods
        out[:, 0] = deg * 0.5 * (1 - np.cos(2 * np.pi * 2.0 * u)) * env
    elif kind == 'tilt_back':
        out[:, 0] = -deg * env
    elif kind == 'lean':
        out[:, 0] = deg * env
    elif kind == 'down':
        out[:, 0] = deg * env
    return out


def apply_head(Q, offsets):
    """Neck / Head local rotations with the head pattern added (40 % neck, 60 % head, as signkit's head keys)."""
    from scipy.spatial.transform import Rotation as R
    out = dict(Q)
    if offsets is None:
        return out
    nod, turn, tilt = np.radians(offsets[:, 0]), np.radians(offsets[:, 1]), np.radians(offsets[:, 2])
    for bone, share in (('Neck', 0.4), ('Head', 0.6)):
        if bone not in Q:
            continue
        d = (R.from_rotvec(np.c_[np.zeros_like(turn), turn * share, np.zeros_like(turn)]) *
             R.from_rotvec(np.c_[nod * share, np.zeros_like(nod), np.zeros_like(nod)]) *
             R.from_rotvec(np.c_[np.zeros_like(tilt), np.zeros_like(tilt), -tilt * share]))
        out[bone] = (R.from_quat(Q[bone]) * d).as_quat()
    return out

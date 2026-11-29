"""Avatar vocabulary v4, phase 5b: yes/no-question copies of common last signs.

ASL marks a yes/no question with the face, not with a sign: raised eyebrows, eyes a little wider and the head tilted
forward, "near the end of questions" (Lifeprint yes/no facial expression + non-manual markers pages; HandSpeak topic
72). The player plays one clip at a time, so the brows go on the question's last sign: `<id>_q` is that sign with the
`yn` marker (nmm.py) added. The app swaps the last sign of a yes/no question for its copy (AslPhrasePlanner).

A copy is DERIVED, not re-authored: the approved clip's channels are reused as they are (same accessors, so the hands
are byte-identical to what the user approved), only the Neck / Head rotations (forward lean) and the face weights
(brows) are new. The same copy is made for every signer from that signer's own clip (tools/avatar_second_signer).
Lessons applied: head lean can bring the face toward a hand at the face, so a copy is refused when the hand goes
deeper into the body than in the approved clip (body_in_mm / audit_pen_mm, +3 mm).
"""
import numpy as np

YN = 'yn'
LIFEPRINT_YN = 'https://www.lifeprint.com/asl101/pages-layout/yesnofacial%20expression.htm'

# id of the copy -> (base sign id in the app catalog, the base's animation in the Original's v2 GLB, gloss)
# Bases: the most common last signs of yes/no questions in the everyday / school and held-out demo sentences.
QUESTION = {
    'you_q': ('you', 'SIGN_YOU_HUMAN_RETARGETED_PREVIEW_V3', 'YOU'),
    'understand_q': ('understand', 'SIGN_UNDERSTAND_HUMAN_AUTHORED_PREVIEW_V3', 'UNDERSTAND'),
    'finish_q': ('finish', 'SIGN_FINISH_HUMAN_AUTHORED_PREVIEW_V3', 'FINISH'),
    'ready_q': ('ready', 'SIGN_READY_V3', 'READY'),
    'ok_q': ('ok', 'SIGN_OK', 'OK'),
    'help_q': ('help', 'SIGN_HELP_V3', 'HELP'),
    'again_q': ('again', 'SIGN_AGAIN_HUMAN_RETARGETED_PREVIEW_V3', 'AGAIN'),
    'right_q': ('right', 'SIGN_RIGHT_V3', 'RIGHT'),
    'question_q': ('question', 'SIGN_QUESTION_V4', 'QUESTION'),
    'hungry_q': ('hungry', 'SIGN_HUNGRY_HUMAN_AUTHORED_PREVIEW_V3', 'HUNGRY'),
    'tired_q': ('tired', 'SIGN_TIRED_HUMAN_AUTHORED_PREVIEW_V3', 'TIRED'),
    'eat_q': ('eat', 'SIGN_EAT_V3', 'EAT'),
    'here_q': ('here', 'SIGN_HERE_HUMAN_RETARGETED_PREVIEW_V3', 'HERE'),
    'hard_q': ('hard', 'SIGN_HARD_V3', 'HARD'),
    'water_q': ('water', 'SIGN_WATER_V3', 'WATER'),
    'book_q': ('book', 'SIGN_BOOK_V3', 'BOOK'),
    'student_q': ('student', 'SIGN_STUDENT_V3', 'STUDENT'),
}


def anim_name(qid):
    return f'SIGN_{qid.upper()}_V4'


def _span(C, rig, t, Q):
    """(start, end) of the sign itself: hands away from the rest pose (nmm.active_span)."""
    import nmm
    _, wp = C.fk(rig, Q, len(t), ['RightHand', 'LeftHand'])
    _, rest = C.fk(rig, {bn: np.tile(rig.base_r[rig.index[bn]], (1, 1)) for bn in rig.names}, 1,
                   ['RightHand', 'LeftHand'])
    d = np.maximum(np.linalg.norm(wp['RightHand'] - rest['RightHand'][0], axis=1),
                   np.linalg.norm(wp['LeftHand'] - rest['LeftHand'][0], axis=1))
    return nmm.active_span(t, d)


def question_pose(rig, t, Q, W, names, gain=None):
    """(Q with the forward head lean, weights with the raised brows, (start, end) of the sign) for a sampled clip.
    gain {morph: factor}: a signer whose face shapes move less than the Original's gets them scaled (capped at 1)."""
    import cleanup as C
    import nmm
    a, b = _span(C, rig, t, Q)
    kind, deg = nmm.MARKERS[YN]['head']
    env = nmm.envelope(t, a, b)
    lean = np.zeros((len(t), 3))
    lean[:, 0] = deg * env
    Q2 = nmm.apply_head(Q, lean)
    W2 = np.zeros((len(t), len(names))) if W is None else np.array(W, float)
    for n, w in nmm.MARKERS[YN]['face'].items():
        if n in names:
            i = names.index(n)
            W2[:, i] = np.maximum(W2[:, i], min(1.0, w * (gain or {}).get(n, 1.0)) * env)
    return Q2, W2, (a, b)


def derive(app, gltf, binary, rig, names, base_anim, new_anim, mesh_node, depth=None):
    # gltf / binary: the base file (sampling); the new action goes into app.gltf (the Appender's copy)
    """Appends `new_anim` = `base_anim` + yes/no-question face and head lean. Returns (duration s, info).
    depth(Q, n) -> deepest hand-in-body (mm) for the refusal check (None: not checked)."""
    import cleanup as C
    assert new_anim not in {a['name'] for a in app.gltf['animations']}, new_anim
    base = next(a for a in app.gltf['animations'] if a['name'] == base_anim)
    t, Q, W = C.sample(gltf, binary, rig, base_anim)
    Q2, W2, (a, b) = question_pose(rig, t, Q, W, names)
    head = {rig.index['Neck'], rig.index['Head']}
    channels, samplers = [], []
    for ch in base['channels']:   # every other channel: the approved data itself (shared accessors)
        if ch['target']['path'] == 'weights' or ch['target'].get('node') in head:
            continue
        samplers.append(dict(base['samplers'][ch['sampler']]))
        channels.append({'sampler': len(samplers) - 1, 'target': dict(ch['target'])})

    def add(node, path, values, kind):
        samplers.append({'input': app.times(t), 'output': app.accessor(values, kind), 'interpolation': 'LINEAR'})
        channels.append({'sampler': len(samplers) - 1, 'target': {'node': node, 'path': path}})
    from rig import qnorm
    for bn in ('Neck', 'Head'):
        q = np.array([qnorm(x) for x in Q2[bn]])
        for k in range(1, len(q)):
            if np.dot(q[k], q[k - 1]) < 0:
                q[k] = -q[k]
        add(rig.index[bn], 'rotation', q, 'VEC4')
    add(mesh_node, 'weights', W2.reshape(-1, 1), 'SCALAR')
    app.gltf['animations'].append({'name': new_anim, 'channels': channels, 'samplers': samplers})
    info = {'derivedFrom': base_anim, 'signS': [round(a, 3), round(b, 3)]}
    if depth is not None:
        info['bodyInMm'] = [round(depth(Q, len(t)), 1), round(depth(Q2, len(t)), 1)]
    return float(t[-1]), info

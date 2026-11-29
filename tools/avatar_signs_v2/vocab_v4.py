"""Avatar vocabulary v4: new authored word signs (docs/avatar-vocab-v4.md), added to the round-2 GLB.

The approved round-2 GLB (every v1 / v2 / v3 action, sha 33cee630) is the base. The build (v4b, 2026-11-28):
1. existing word clips (v4_live_words.json): elbow-only arm repair where an elbow / forearm sits in the torso
   (cleanup.clear_arms: hands unchanged) and the sign's non-manual markers (nmm.py) -- only those channels change;
2. new `SIGN_<ID>_V4` signs, authored with signkit (signs_v4_*.py), finished by cleanup.finish_authored (incl. the
   arm-clearance elbow choice) or taken frozen as approved, plus their non-manual markers.
`check` proves every other channel is byte-identical and the repaired hands did not move.

  python -I tools/avatar_signs_v2/vocab_v4.py verify [id ...]            contact / direction error per key + metrics
  python -I tools/avatar_signs_v2/vocab_v4.py sheet <out.jpg> <id ...>   front, three-quarter, right-hand close-up
  python -I tools/avatar_signs_v2/vocab_v4.py build <out dir>            GLB + manifest (wordsV4 section)
  python -I tools/avatar_signs_v2/vocab_v4.py check <built glb>          every pre-existing action identical to round 2
  python -I tools/avatar_signs_v2/vocab_v4.py freeze <id ...>            keep approved signs exactly as built
"""
import hashlib
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cleanup as C  # noqa: E402
import words as WV  # noqa: E402
import wordsigns as WS  # noqa: E402
import signs_v4_p1  # noqa: E402,F401  (registers phase 1)
import signs_v4_p1b  # noqa: E402,F401  (phase 1, two-hand signs)
import signs_v4_p2a  # noqa: E402,F401  (phase 2a: numbers, days)
import signs_v4_p2b  # noqa: E402,F401  (phase 2b: school, classroom)
import signs_v4_p3  # noqa: E402,F401  (phase 3: college / university)
import signs_v4_p4  # noqa: E402,F401  (phase 4: feelings, needs, actions)
import signs_v4_p5  # noqa: E402,F401  (phase 5a: directional phrase clips)
import signs_v4_p6  # noqa: E402,F401  (phase 6: everyday / school words from the fallback report)
import signs_v4_p7  # noqa: E402,F401  (phase 7: school words from HandSpeak's written descriptions)
import signs_v4_q as VQ  # noqa: E402  (phase 5b: yes/no-question copies, derived from approved clips)
import nmm  # noqa: E402
from signs_b2 import palm  # noqa: E402
from signs_v4_p1 import V4  # noqa: E402

LIVE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v4_live_words.json')
ARM_REPAIR_MIN_MM = 10   # a repair must improve the worst elbow / forearm deficit by at least this


def clipping_sides(rig, Q, n, elbow_in=0.02, forearm_in=0.0, tol=0.005):
    """Sides whose elbow (closer than elbow_in to the torso outline) or forearm (inside it) actually enters the body
    while that hand is not touching the body. Approved clips are repaired only then (not merely for clearance)."""
    out = []
    for side in ('Right', 'Left'):
        de, df = C.arm_clearance(rig, Q, n, side)
        free = ~C._hand_on_body(rig, Q, n, side)
        if free.any() and max(float((elbow_in - de[free]).max()), float((forearm_in - df[free]).max())) > tol:
            out.append(side)
    return out


def repair_arms(rig, Q, n):
    """Elbow-only repair of the clipping sides: returns (new bones {name: (N, 4)}, {side: [before, after] mm})."""
    sides = clipping_sides(rig, Q, n)
    if not sides:
        return {}, {}
    Q2, arm = C.clear_arms(rig, Q)
    bones, rep = {}, {}
    for side in sides:
        before, after = arm.get(side, (0, 0))
        if after <= before - ARM_REPAIR_MIN_MM:
            for bn in (f'{side}Arm', f'{side}ForeArm', f'{side}Hand'):
                bones[bn] = Q2[bn]
            rep[side] = [before, after]
    return bones, rep

ROUND2_GLB = os.environ.get('AVATAR_ROUND2_GLB', 'I:/AppHear-AvatarSignsV2/v3b-build/fingerspelling-avatar-v2.glb')
ROUND2_SHA = '33cee630b351b75f'
# The last build the user approved: every action in it is frozen; new phases are appended to it.
# v4b (sha 940e30bb48cbb213, approved-v4b) -> phase 2 (c442aac8adb9, approved-p2) -> phase 3 (d8f006f496d8,
# approved 2026-11-28) -> approved-p3h: phase 3 + the HOW fix the user asked for in the second-signer review
# (2026-11-29; only SIGN_HOW_V3 re-solved, 1199 actions identical: tools/avatar_second_signer/original_patch.py)
# -> approved-p7: phases 4, 5a, 5b, 6, 7 approved by the user 2026-11-29 (build-p7, 43 signs on approved-p3h).
BASE_GLB = os.environ.get('AVATAR_V4_BASE', 'I:/AppHear-AvatarVocabV4/approved-p7/fingerspelling-avatar-v2.glb')
BASE_SHA = 'a2f055e3a544'
CACHE = os.environ.get('AVATAR_V4_CACHE', 'I:/AppHear-AvatarVocabV4/cache')
FROZEN = os.environ.get('AVATAR_V4_FROZEN', 'I:/AppHear-AvatarVocabV4/frozen')  # clips you approved, reused as built
REVIEW = os.environ.get('AVATAR_V4_REVIEW', 'I:/AppHear-AvatarVocabV4/review-p1')  # snapshot of the build under review
HERE = os.path.dirname(os.path.abspath(__file__))


def sha(data):
    return hashlib.sha256(data).hexdigest()


class V4Builder(WV.Words):
    def face(self, t, info, sgn):
        """Morph weights for the sign's face: WH brows, or named morphs {name: weight} held through the sign."""
        names = self.mesh.target_names
        if sgn.brows == 'wh':
            return self.brows(t, info, 'wh')
        face = getattr(sgn, 'face', None)
        if not face:
            return None
        W = np.zeros((len(t), len(names)))
        a, b = info['blendInS'], t[-1] - info['blendOutS']
        env = np.clip(np.minimum((t - a * 0.5) / 0.25, (b + 0.15 - t) / 0.25), 0, 1)
        env = env * env * (3 - 2 * env)
        for n, w in face.items():
            W[:, names.index(n)] = w * env
        return W

    def build_v4(self, word):
        anim, fn = WS.SIGNS[word]
        sgn = fn()
        fr = self.kit.frames(sgn)
        t, Q, info = C.finish_authored(self.rig, self.mesh, fr, anchors=self.kit.anchors)
        info['method'] = 'authored'
        return t, Q, self.face(t, info, sgn), info

    def finished(self, word):
        """The sign as it ships: frozen (approved) or freshly built, plus its non-manual markers (nmm.py)."""
        name = WS.SIGNS[word][0]
        frozen = os.path.join(FROZEN, f'{name}.npz')
        t, Q, W, info = self.load_npz(frozen) if os.path.exists(frozen) else self.cached(word)
        if os.path.exists(frozen):  # approved clip: elbow-only arm repair where an arm enters the body
            C.use_torso(self.rig, self.mesh)
            bones, rep = repair_arms(self.rig, Q, len(t))
            Q = {**Q, **bones}
            if rep:
                info = dict(info, armRepairMm=rep)
        a, b = info['blendInS'], float(t[-1]) - info['blendOutS']
        if word in nmm.SIGNS:
            W = nmm.weights(word, t, a, b, self.mesh.target_names, base=W)
            Q = nmm.apply_head(Q, nmm.head_offsets(word, t, a, b))
        info = dict(info, frozen=os.path.exists(frozen), nmm=nmm.SIGNS.get(word, []))
        return t, Q, W, info

    def cached(self, word, cache=CACHE):
        anim = WS.SIGNS[word][0]
        path = os.path.join(cache, f'{anim}-{self.version}.npz')
        if os.path.exists(path):
            return self.load_npz(path)
        t, Q, W, info = self.build_v4(word)
        os.makedirs(cache, exist_ok=True)
        names = sorted(Q)
        np.savez_compressed(path, t=t, Q=np.stack([Q[b] for b in names], 1), names=json.dumps(names),
                            W=W if W is not None else np.zeros(0), info=json.dumps(info))
        return t, Q, W, info


def metrics(rig, t, Q):
    """tracker.py metrics on a built clip: shake mm, hand-forearm bend deg (bind 18), finger hinge twist, flip deg."""
    from scipy.spatial.transform import Rotation as R
    n = len(t)
    out = {'shake': 0.0, 'bend': 0.0, 'twist': 0.0, 'flip': 0.0}
    for side in ('Right', 'Left'):
        h = f'{side}Hand'
        wr, wp = C.fk(rig, Q, n, [h])
        W = wp[h]
        out['shake'] = max(out['shake'], float(np.linalg.norm(W - C.lowpass(W, 7.0), axis=1).mean() * 1000))
        a = np.sum(wr[f'{side}ForeArm'].apply([0, 1, 0]) * wr[h].apply([0, 1, 0]), 1)
        out['bend'] = max(out['bend'], float(np.degrees(np.arccos(np.clip(a, -1, 1))).max()))
        out['flip'] = max(out['flip'], float(np.degrees((wr[h][1:] * wr[h][:-1].inv()).magnitude()).max()))
        for f in C.FINGERS:
            for j in (2, 3):
                b = f'{side}Hand{f}{j}'
                if b in Q:
                    rel = (R.from_quat(np.tile(rig.rest_r[rig.index[b]], (n, 1))).inv() * R.from_quat(Q[b])).as_quat()
                    _, sw = C._twist(rel, 0)
                    out['twist'] = max(out['twist'], float(np.degrees(R.from_quat(sw).magnitude()).max()))
    return {k: round(v, 1) for k, v in out.items()}


def elbow_height(rig, t, Q):
    """Highest elbow relative to its shoulder (m; > -0.05 = elbow near shoulder height) and lowest wrist (m)."""
    n = len(t)
    worst, low = -1.0, 9.0
    for side in ('Right', 'Left'):
        wr, wp = C.fk(rig, Q, n, [f'{side}ForeArm', f'{side}Arm', f'{side}Hand'])
        worst = max(worst, float((wp[f'{side}ForeArm'][:, 1] - wp[f'{side}Arm'][:, 1]).max()))
    wr, wp = C.fk(rig, Q, n, ['RightHand'])
    low = float(wp['RightHand'][:, 1].min())
    return round(worst, 3), round(low, 3)


def verify_all(b, words):
    for w in words:
        try:
            rows, info = WV.verify(b, w)
            t, Q, W, info2 = b.cached(w)
        except Exception as e:  # report and go on
            print(f'{w:12s} ERROR {e!r}', flush=True)
            continue
        hands = [h for k in WS.SIGNS[w][1]().keys for h in (k[1], k[2]) if h is not None]
        contact = [r[2] for r, h in zip(rows, hands) if h.tip]
        worst_c = max(contact) if contact else 0
        worst_d = max(rows, key=lambda r: r[3] + r[4])
        m = metrics(b.rig, t, Q)
        eh, low = elbow_height(b.rig, t, Q)
        flag = ''
        if worst_c > 20 or worst_d[3] > 25 or worst_d[4] > 30:
            flag += ' <-- key'
        if m['bend'] > 55 or m['twist'] > 5 or m['flip'] > 25 or m['shake'] > 1.5:
            flag += ' <-- metric'
        if eh > -0.02:
            flag += ' <-- elbow high'
        push = max(info['pushedOutMm'].values())
        if push > 15:
            flag += ' <-- body push'
        ce, cf = arm_gate(b, t, Q)
        if ce < GATE_ELBOW or cf < GATE_FOREARM:
            flag += ' <-- arm in body'
        print(f'{w:12s} contact {worst_c}mm dir t={worst_d[0]} {worst_d[1]} f {worst_d[3]}d p {worst_d[4]}d | '
              f'push {push:.0f} apart {info.get("handsApartMm", {}).get("worstMm", 0):.0f} | bend {m["bend"]:.0f} '
              f'flip {m["flip"]:.0f} twist {m["twist"]:.0f} shake {m["shake"]:.1f} | elbow {eh:+.2f} '
              f'arms e{ce:+.3f} f{cf:+.3f} {info["durationS"]:.2f}s{flag}', flush=True)


GATE_ELBOW, GATE_FOREARM = 0.05, 0.015  # m from the torso outside intended hand-body contact (v4 review)

# The quality gate: every lesson of the reviews that a number can check (docs/avatar-lessons-learned.md). A new sign
# that fails is refused by `build` unless GATE_EXCEPTIONS names the check with the reason the sign needs it.
GATE = {
    'contact_mm': 20,      # body-contact keys reach their target (v3: "fingertip should touch the chin")
    'hand_contact_mm': 40,  # hand-to-hand contacts: the capsule collision keeps touching hands 1-2 cm apart
    'contact_dir_deg': 30,  # contact keys keep their finger / palm direction (v3 round 2: wrong orientation)
    'bend_deg': 55,        # hand-to-forearm (bind 18): past ~40 deg beyond bind reads "fractured" (v3 round 2)
    'flip_deg': 25,        # hand turn between frames (approved clips <= 23): "goes crazy" (v3)
    'twist_deg': 5,        # finger hinge roll: "spaghetti fingers" (v3)
    'shake_mm': 1.5,       # wrist jitter above 7 Hz: "shaky" (v3)
    'elbow_high_m': 0.03,  # elbow above shoulder - 0: "arm raised / strained" (v3 round 2, v4 FOR / FORGET)
    'push_mm': 15,         # how far the body check had to push a hand: the authored pose was inside the body
    'body_in_mm': 10,      # deepest hand point inside the body mesh in the final clip
    'audit_pen_mm': 15,    # the audit tool's own torso / head volumes (its warning limit): same verdict as model-viewer
    'arm_elbow_m': GATE_ELBOW, 'arm_forearm_m': GATE_FOREARM,  # elbows / forearms clear of the torso (v4 review)
    'wrist_low_m': 1.08,   # lowest wrist height: hands at the hips read as resting (v4 NOT-YET, v3 round 2)
    'duration_s': (0.9, 3.2),
}
GATE_EXCEPTIONS = {  # sign id -> {check: reason}
    'not_yet': {'wrist_low_m': 'NOT-YET is signed beside the hip (Lifeprint); user approved 2026-11-28'},
    'late': {'wrist_low_m': 'LATE is the NOT-YET movement beside the hip (HandSpeak / Lifeprint)'},
}


def audit_penetration(rig, Q, n):
    """Port of the audit tool's 'hand inside the torso / head' check (tools/avatar_audit/audit.js): wrist, palm and
    fingertips against an elliptic torso cylinder between hips and neck and a head sphere, scaled by shoulder width.
    Returns the deepest penetration (m)."""
    names = ['Hips', 'Neck', 'Head', 'RightArm', 'LeftArm']
    pts = []
    for sd in ('Right', 'Left'):
        pts += [f'{sd}Hand', f'{sd}HandMiddle1'] + [f'{sd}Hand{f}4' for f in ('Index', 'Middle', 'Ring', 'Pinky')]
    _, wp = C.fk(rig, Q, n, names + pts)
    k = float(np.linalg.norm(wp['RightArm'][0] - wp['LeftArm'][0])) / 0.262
    Hh, Nn, Hd = wp['Hips'], wp['Neck'], wp['Head']
    worst = 0.0
    for pn in pts:
        P = wp[pn]
        band = (P[:, 1] > Hh[:, 1] + 0.05 * k) & (P[:, 1] < Nn[:, 1] - 0.03 * k)
        cx, cz = (Hh[:, 0] + Nn[:, 0]) / 2, (Hh[:, 2] + Nn[:, 2]) / 2 + 0.03 * k
        qv = ((P[:, 0] - cx) / (0.135 * k)) ** 2 + ((P[:, 2] - cz) / (0.105 * k)) ** 2
        d = np.where(band & (qv < 1), (1 - np.sqrt(np.minimum(qv, 1))) * 0.105 * k, 0)
        Cc = Hd + np.array([0, 0.075 * k, 0.025 * k])
        dh = 0.085 * k - np.linalg.norm(P - Cc, axis=1)
        worst = max(worst, float(d.max()), float(dh.max()))
    return worst


def contact_keys(sign):
    """{(key index, 'R' / 'L'): 'body' or 'hand'} for keys whose tip is meant to touch something: the body (within
    3 cm of the torso / head outline) or the other hand (within 6 cm of its key or of its palm / fingers). Approach
    keys in the air are not."""
    out = {}
    for i, (tk, Rk, Lk, _, _) in enumerate(sign.keys):
        for side, h, o in (('R', Rk, Lk), ('L', Lk, Rk)):
            if h is None or not h.tip:
                continue
            near_body = float(C.torso_distance(np.asarray(h.at)[None])[0]) < 0.03
            # the other hand's wrist key, or its palm / finger surface (palm contacts sit 7-9 cm from the wrist key:
            # phase 7 found REQUIRE / DUE / phase-6 MAJOR, PRINCIPAL never measured)
            # tip to tip (both keys aim a fingertip): 4 cm (HURT's tips stop 6 cm apart on purpose)
            near_hand = o is not None and min([np.linalg.norm(np.asarray(h.at) - np.asarray(o.at)) + (0.02 if o.tip else 0)] +
                                              [np.linalg.norm(np.asarray(h.at) - palm(o, d)) + 0.02 for d in (0.05, 0.08, 0.11)
                                               if not o.tip]) < 0.06   # palm points only from a wrist key
            if near_body or near_hand:
                out[(i, side)] = 'body' if near_body else 'hand'
    return out


HAND_PTS = ['Hand'] + [f'Hand{f}{j}' for f in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky') for j in (1, 2, 3, 4)]


def hand_contact_rel(rig, t, Q, S, contacts, lead, window=0.15, skin=0.012):
    """Hand-to-hand contacts measured on the clip as it ships: for each hand-contact key, the smallest distance
    (around the key time) from the touching tip to the other hand's skeleton (wrist, palm midpoints, finger joints)
    minus the skin. The authored world position is not the measure: hands working together are moved as one and the
    wrist limits turn them, so only their relation counts (phase 7: SHOW-ME / MEETING showed 9-13 cm 'misses' that were
    shifts, while real misses on the palm were never measured)."""
    worst = 0.0
    for (i, side), kind in contacts.items():
        if kind != 'hand':
            continue
        tk, Rk, Lk = S.keys[i][0], S.keys[i][1], S.keys[i][2]
        me, other = ('Right', 'Left') if side == 'R' else ('Left', 'Right')
        h = Rk if side == 'R' else Lk
        names = [f'{me}Hand{h.tip}'] + [f'{other}{p}' for p in HAND_PTS]
        sel = np.where(np.abs(t - (tk + lead)) <= window)[0]
        if len(sel) == 0:
            continue
        _, wp = C.fk(rig, {bn: q[sel] for bn, q in Q.items()}, len(sel), names)
        tip = wp[names[0]]
        pts = np.stack([wp[n] for n in names[1:]], 1)                       # (k, 21, 3)
        mids = (pts[:, :1] + pts[:, [5, 9, 13, 17]]) / 2                   # palm: wrist -> finger bases (Index1..Pinky1)
        allp = np.concatenate([pts, mids], 1)
        d = np.linalg.norm(allp - tip[:, None], axis=2).min(1) - skin
        worst = max(worst, float(max(d.min(), 0.0)) * 1000)
    return round(worst)


def gate(b, word):
    """(failures [(check, value, limit)], values {check: value}) for one sign as it ships."""
    rows, info = WV.verify(b, word)
    t, Q, W, info2 = b.finished(word)
    S = WS.SIGNS[word][1]()
    C.use_torso(b.rig, b.mesh)
    hands = [(i, side) for i, k in enumerate(S.keys) for side, h in (('R', k[1]), ('L', k[2])) if h is not None]
    contacts = contact_keys(S)
    crow = [r for r, hk in zip(rows, hands) if contacts.get(hk) == 'body']
    hrow = [r for r, hk in zip(rows, hands) if contacts.get(hk) == 'hand']
    hand_rel = hand_contact_rel(b.rig, t, Q, S, contacts, info2['blendInS'])
    m = metrics(b.rig, t, Q)
    eh, low = elbow_height(b.rig, t, Q)
    ce, cf = arm_gate(b, t, Q)
    body_in = max(float(np.linalg.norm(C.body_penetration(b.rig, Q, len(t), side, b.mesh), axis=1).max())
                  for side in ('Right', 'Left')) * 1000
    audit_pen = audit_penetration(b.rig, Q, len(t)) * 1000
    _, wp = C.fk(b.rig, Q, len(t), ['RightHand', 'LeftHand'])
    _, rest = C.fk(b.rig, {bn: np.tile(b.rig.base_r[b.rig.index[bn]], (1, 1)) for bn in b.rig.names}, 1,
                   ['RightHand', 'LeftHand'])
    lead, tail = info2['blendInS'], float(t[-1]) - info2['blendOutS']
    mid = (t >= lead) & (t <= tail)
    signing = [h for h in ('RightHand', 'LeftHand')   # a hand that stays at rest is not judged for height
               if np.linalg.norm(wp[h][mid] - rest[h][0], axis=1).max() > 0.08]
    low = min([float(wp[h][mid, 1].min()) for h in signing], default=9.0)
    vals = {'contact_mm': max([r[2] for r in crow], default=0), 'hand_contact_mm': hand_rel,
            'contact_dir_deg': max([max(r[3], r[4]) for r in crow + hrow], default=0),
            'bend_deg': m['bend'], 'flip_deg': m['flip'], 'twist_deg': m['twist'], 'shake_mm': m['shake'],
            'elbow_high_m': eh, 'push_mm': max(info['pushedOutMm'].values()), 'body_in_mm': body_in, 'audit_pen_mm': audit_pen,
            'arm_elbow_m': ce, 'arm_forearm_m': cf,
            'wrist_low_m': low, 'duration_s': float(t[-1])}
    fails = []
    for k, lim in GATE.items():
        v = vals[k]
        bad = (v < lim[0] or v > lim[1]) if isinstance(lim, tuple) else (v < lim if k in ('arm_elbow_m', 'arm_forearm_m', 'wrist_low_m') else v > lim)
        if bad and k not in GATE_EXCEPTIONS.get(word, {}):
            fails.append((k, round(v, 3), lim))
    if word not in nmm.SIGNS and word not in nmm.NEUTRAL:
        fails.append(('face_decision', None, 'nmm.SIGNS or nmm.NEUTRAL'))
    return fails, vals


def arm_gate(b, t, Q):
    """Smallest elbow / forearm clearance from the torso while no hand touches the body (m)."""
    C.use_torso(b.rig, b.mesh)
    n = len(t)
    ce = cf = 1.0
    for side in ('Right', 'Left'):
        de, df = C.arm_clearance(b.rig, Q, n, side)
        free = ~C._hand_on_body(b.rig, Q, n, side)
        if free.any():
            ce, cf = min(ce, float(de[free].min())), min(cf, float(df[free].min()))
    return ce, cf


VIEWS = {
    'front': ((-0.05, 1.33, 1.70), (-0.05, 1.30, 0.0), 30),
    'q34': ((-1.05, 1.42, 1.25), (-0.06, 1.30, 0.12), 30),
    'face': ((-0.30, 1.50, 0.75), (-0.06, 1.44, 0.12), 30),
    'side': ((-1.30, 1.40, 0.35), (-0.05, 1.38, 0.15), 30),
    'faceclose': ((-0.10, 1.63, 0.60), (-0.02, 1.60, 0.10), 20),
}


def hand_view(wpos, side='Right'):
    """Close-up camera that follows the hand: from the front-right (front-left for the left hand), 0.5 m away."""
    s = -1 if side == 'Right' else 1
    eye = np.asarray(wpos) + np.array([0.22 * s, 0.10, 0.45])
    return (tuple(eye), tuple(wpos), 26)


def sheet(b, out, words, cols=6, size=(190, 230), views=('front', 'q34', 'hand')):
    import cv2
    from render import render, label, sheet as grid
    rows = []
    for w in words:
        t, Q, W, info = b.finished(w)
        lead, tail = info['blendInS'], t[-1] - info['blendOutS']
        ks = np.linspace(np.searchsorted(t, lead * 0.8), np.searchsorted(t, tail), cols).astype(int)
        names = b.mesh.target_names
        for view in views:
            cells = []
            for k in ks:
                pose = {bn: q[k] for bn, q in Q.items()}
                morph = None if W is None else {n: float(W[k, i]) for i, n in enumerate(names) if W[k, i] > 0.01}
                v = b.mesh.skin(b.rig, pose, morph)
                if view == 'hand':
                    _, wp = C.fk(b.rig, {bn: q[k:k + 1] for bn, q in Q.items()}, 1, ['RightHandMiddle1'])
                    cam = hand_view(wp['RightHandMiddle1'][0])
                else:
                    cam = VIEWS[view]
                cells.append(label(render(b.mesh, v, cam, size=size), f'{w[:10]} {view} {t[k]:.2f}'))
            rows.append(grid(cells, cols))
    cv2.imwrite(out, np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 82])
    print('wrote', out)


POSE = 'pose:'
# The neutral pose AslAvatarCatalogPolicy.originalHuman adds to the Original catalog (Kotlin, in no manifest).
NEUTRAL_POSE = ('idle', ['idle', 'stand'])


def form_key(text):
    return ' '.join(text.lower().split())


def alias_owners(manifest, with_v4=True):
    """English form -> sign id for every word the app already plays (main manifest, original-words batch and
    registry, existing aliases, vocab-v4 synonyms minus removed aliases, approved wordsV4): a new sign must not take a
    form another sign owns (the app refuses the catalog: "Alias 'x' on two signs", phase 4 NERVOUS / 'anxious').
    Pose forms are owned by POSE + pose id ('pose:idle'): AslAnimationCatalog registers them too (2026-11-29, STAND /
    'stand' made the phone reject all of v4). See alias_conflicts for what a new sign may take."""
    root = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'android', 'app', 'src')
    v1 = os.path.join(root, 'aslOriginalWords', 'assets', 'asl_animations', 'original_words_v1')
    owners = {}
    batch = json.load(open(os.path.join(v1, 'manifest.json'), encoding='utf-8'))
    # The Original character keeps only the main-manifest clips the batch replaced (AslAvatarCatalogPolicy.originalHuman
    # drops legacy standalone clips, e.g. this_theirs) plus the poses.
    replaced = {r['id'] for r in batch['replacements']}
    for c in json.load(open(os.path.join(root, 'main', 'assets', 'asl_animations', 'manifest.json'), encoding='utf-8'))['clips']:
        pose = c['type'].lower() == 'pose'
        if pose or c['id'] in replaced:
            owners.update({form_key(a): (POSE if pose else '') + c['id'] for a in c['aliases']})
    owners.update({form_key(a): POSE + NEUTRAL_POSE[0] for a in NEUTRAL_POSE[1]})
    for c in batch['newClips']:
        owners.update({form_key(a): c['id'] for a in c.get('aliases', [])})
    for c in json.load(open(os.path.join(v1, 'fingerspelling-avatar.json'), encoding='utf-8')).get('wordAdditions', []):
        owners.update({form_key(a): c['id'] for a in c['english']})
    existing = os.path.join(root, 'main', 'assets', 'asl_animations', 'existing_aliases_asl.json')
    for c in json.load(open(existing, encoding='utf-8'))['aliases']:
        owners.update({form_key(a): c['signId'] for a in c['english']})
    vocab = json.load(open(os.path.join(root, 'avatarVocabV4', 'assets', 'asl_animations', 'original_words_v1',
                                        'vocab-v4.json'), encoding='utf-8'))
    for c in vocab['synonyms']:
        owners.update({form_key(a): c['signId'] for a in c['english']})
    for c in vocab['removedAliases']:
        for a in c['english']:
            if owners.get(form_key(a)) == c['signId']:
                del owners[form_key(a)]
    if with_v4:
        for c in manifest['wordsV4']:
            for a in c['english']:
                if not alias_conflicts(c['id'], [a], owners):
                    owners[form_key(a)] = c['id']
    return owners


def alias_conflicts(sign_id, english, owners):
    """[(form, owner)] of the forms sign_id may not take. AslAvatarVocabV4.apply hands a pose form to a new sign
    (the pose is never planned from text) unless it is the pose's own id ('idle': the player looks the pose up by it)."""
    out = []
    for a in english:
        owner = owners.get(form_key(a), sign_id)
        if owner == sign_id or (owner.startswith(POSE) and form_key(a) != owner[len(POSE):]):
            continue
        out.append((a, owner))
    return out


def audit_aliases(manifest_path=None):
    """Every English form of every wordsV4 sign in the manifest (default: the approved base) against the full
    Original catalog and the earlier v4 signs. Prints pose hand-overs; returns the conflicts (the app would reject v4)."""
    manifest = json.load(open(manifest_path or BASE_GLB[:-4] + '.json', encoding='utf-8'))
    owners = alias_owners(manifest, with_v4=False)
    conflicts = []
    for c in manifest['wordsV4']:
        taken = alias_conflicts(c['id'], c['english'], owners)
        conflicts += [(c['id'], a, o) for a, o in taken]
        for a in c['english']:
            if owners.get(form_key(a), '').startswith(POSE):
                print(f"{c['id']}: takes '{a}' from {owners[form_key(a)]} (AslAvatarVocabV4.apply hands it over)")
            if not taken:
                owners[form_key(a)] = c['id']
    for sign, a, o in conflicts:
        print(f"CONFLICT {sign}: '{a}' already belongs to {o}")
    n = sum(len(c['english']) for c in manifest['wordsV4'])
    print(f"{len(manifest['wordsV4'])} v4 signs, {n} English forms, {len(conflicts)} conflicts")
    return conflicts


def build(out_dir, words=None, force=False):
    """The approved base GLB (every action frozen) + the new signs not in it yet, each through the gate."""
    from rig import load_glb, Rig
    from export import Appender
    raw = open(BASE_GLB, 'rb').read()
    assert sha(raw).startswith(BASE_SHA), 'unexpected base GLB'
    manifest = json.load(open(BASE_GLB[:-4] + '.json', encoding='utf-8'))
    assert manifest['sha256'] == sha(raw)
    have = {e['id'] for e in manifest['wordsV4']}
    gltf, binary = load_glb(BASE_GLB)
    rig = Rig(gltf, binary)
    app = Appender(gltf, binary)
    mesh_node = rig.index['Wolf3D_Avatar']
    b = V4Builder()
    entries, refused = [], []
    owners = alias_owners(manifest)
    for e in V4:
        if e['id'] in have or (words and e['id'] not in words):
            continue
        taken = alias_conflicts(e['id'], e['english'], owners)
        if taken:
            refused.append((e['id'], [('alias', taken)]))
            print(f"REFUSED {e['id']}: English forms already belong to other signs: {taken}", flush=True)
            continue
        fails, vals = gate(b, e['id'])
        if fails and not force:
            refused.append((e['id'], fails))
            print(f"REFUSED {e['id']}: {fails}", flush=True)
            continue
        t, Q, W, info = b.finished(e['id'])
        frames = [(float(t[k]), {bn: q[k] for bn, q in Q.items()}) for k in range(len(t))]
        weights = None if W is None else [(float(t[k]), W[k]) for k in range(len(t))]
        name = WS.SIGNS[e['id']][0]
        app.add_clip(rig, name, frames, weights, mesh_node if weights is not None else None)
        entries.append({'id': e['id'], 'english': e['english'], 'gloss': e['gloss'], 'animationName': name,
                        'durationMs': int(round(float(t[-1]) * 1000)), 'reference': e['reference'],
                        'phase': e['phase'], 'meaning': e['meaning'], 'nmm': info['nmm'], 'frozen': False,
                        'armRepairMm': {}, 'gate': {k: (round(v, 3) if isinstance(v, float) else v) for k, v in vals.items()}})
        owners.update({form_key(a): e['id'] for a in e['english']})  # two new signs in one build can't share a form
        print(f'{name}: {t[-1]:.2f}s gate ok', flush=True)
    entries += build_questions(app, gltf, binary, rig, b, mesh_node, have, words, refused)
    glb = app.glb()
    os.makedirs(out_dir, exist_ok=True)
    open(os.path.join(out_dir, 'fingerspelling-avatar-v2.glb'), 'wb').write(glb)
    manifest['sha256'] = sha(glb)
    manifest['wordsV4'] = manifest['wordsV4'] + entries
    manifest['baseSha256'] = sha(raw)
    json.dump(manifest, open(os.path.join(out_dir, 'fingerspelling-avatar-v2.json'), 'w', encoding='utf-8'), indent=1)
    print(f'{out_dir}: {len(glb) / 2**20:.1f} MB, {len(entries)} new signs, {len(refused)} refused, sha {sha(glb)[:12]}')
    return refused


def build_questions(app, gltf, binary, rig, b, mesh_node, have, words, refused):
    """Phase 5b: yes/no-question copies (signs_v4_q.py) of approved clips: hands byte-identical (shared accessors),
    new head lean + brows. Refused when the lean takes a hand deeper into the body / face than the approved clip."""
    C.use_torso(rig, b.mesh)

    def depth(Q, n):
        mesh_in = max(float(np.linalg.norm(C.body_penetration(rig, Q, n, s, b.mesh), axis=1).max()) for s in ('Right', 'Left'))
        return max(mesh_in, audit_penetration(rig, Q, n)) * 1000
    out = []
    for qid, (base, base_anim, gloss) in VQ.QUESTION.items():
        if qid in have or (words and qid not in words):
            continue
        dur, info = VQ.derive(app, gltf, binary, rig, b.mesh.target_names, base_anim, VQ.anim_name(qid), mesh_node, depth)
        before, after = info['bodyInMm']
        if after > max(before + 3, GATE['body_in_mm']):
            app.gltf['animations'].pop()
            refused.append((qid, [('body_in_mm', after, f'approved clip {before} + 3')]))
            print(f'REFUSED {qid}: head lean takes a hand {after} mm into the body (approved clip {before})', flush=True)
            continue
        out.append({'id': qid, 'english': [], 'gloss': [gloss], 'animationName': VQ.anim_name(qid),
                    'durationMs': int(round(dur * 1000)), 'reference': VQ.LIFEPRINT_YN, 'phase': 5,
                    'meaning': f'{gloss} ending a yes/no question (raised brows, head forward)', 'nmm': ['yn'],
                    'questionOf': base, 'frozen': False, 'armRepairMm': {}, 'derived': info})
        print(f'{VQ.anim_name(qid)}: {dur:.2f}s from {base_anim}, hand depth {before} -> {after} mm', flush=True)
    return out


def build_v4b_from_round2(out_dir, words=None):
    """How the approved base was made (kept for the record): round-2 GLB + arm repair / faces + the v4 actions;
    manifest = the round-2 manifest + wordsV4 (and the new sha)."""
    from rig import load_glb, Rig
    from export import Appender
    raw = open(ROUND2_GLB, 'rb').read()
    assert sha(raw).startswith(ROUND2_SHA), 'unexpected round-2 GLB'
    manifest = json.load(open(ROUND2_GLB[:-4] + '.json', encoding='utf-8'))
    assert manifest['sha256'] == sha(raw)
    gltf, binary = load_glb(ROUND2_GLB)
    rig = Rig(gltf, binary)
    app = Appender(gltf, binary)
    mesh_node = rig.index['Wolf3D_Avatar']
    b = V4Builder()
    missing = [e['id'] for e in V4 if e['id'] not in nmm.SIGNS and e['id'] not in nmm.NEUTRAL]
    assert not missing, f'no non-manual marker decision (nmm.SIGNS / nmm.NEUTRAL) for: {missing}'
    upgraded = upgrade_existing(app, gltf, binary, rig, b.mesh, mesh_node)
    entries = []
    for e in V4:
        if words and e['id'] not in words:
            continue
        t, Q, W, info = b.finished(e['id'])
        frames = [(float(t[k]), {bn: q[k] for bn, q in Q.items()}) for k in range(len(t))]
        weights = None if W is None else [(float(t[k]), W[k]) for k in range(len(t))]
        name = WS.SIGNS[e['id']][0]
        app.add_clip(rig, name, frames, weights, mesh_node if weights is not None else None)
        entries.append({'id': e['id'], 'english': e['english'], 'gloss': e['gloss'], 'animationName': name,
                        'durationMs': int(round(float(t[-1]) * 1000)), 'reference': e['reference'],
                        'phase': e['phase'], 'meaning': e['meaning'], 'nmm': info['nmm'],
                        'frozen': info['frozen'], 'armRepairMm': info.get('armRepairMm', {})})
        print(f'{name}: {t[-1]:.2f}s', flush=True)
    glb = app.glb()
    os.makedirs(out_dir, exist_ok=True)
    open(os.path.join(out_dir, 'fingerspelling-avatar-v2.glb'), 'wb').write(glb)
    manifest['sha256'] = sha(glb)
    manifest['wordsV4'] = entries
    manifest['upgradesV4'] = upgraded
    manifest['round2Sha256'] = sha(raw)
    json.dump(manifest, open(os.path.join(out_dir, 'fingerspelling-avatar-v2.json'), 'w', encoding='utf-8'), indent=1)
    print(f'{out_dir}: {len(glb) / 2**20:.1f} MB, {len(entries)} v4 words, sha {sha(glb)[:12]}')


def upgrade_existing(app, gltf, binary, rig, mesh, mesh_node):
    """Existing word clips: elbow-only arm repair where needed, non-manual markers where the table has them."""
    C.use_torso(rig, mesh)
    names = mesh.target_names
    _, rest = C.fk(rig, {bn: np.tile(rig.base_r[rig.index[bn]], (1, 1)) for bn in rig.names}, 1,
                   ['RightHand', 'LeftHand'])
    out = []
    for c in json.load(open(LIVE, encoding='utf-8'))['clips']:
        t, Q, W = C.sample(gltf, binary, rig, c['animation'])
        n = len(t)
        bones, rep = repair_arms(rig, Q, n)
        W2 = None
        if c['id'] in nmm.SIGNS:
            _, wp = C.fk(rig, Q, n, ['RightHand', 'LeftHand'])
            dist = np.max([np.linalg.norm(wp[h] - rest[h][0], axis=1) for h in ('RightHand', 'LeftHand')], 0)
            a, b = nmm.active_span(t, dist)
            W2 = nmm.weights(c['id'], t, a, b, names, base=W)
            off = nmm.head_offsets(c['id'], t, a, b)
            if off is not None:
                head = nmm.apply_head(Q, off)
                bones['Neck'], bones['Head'] = head['Neck'], head['Head']
        if not bones and W2 is None:
            continue
        app.replace_channels(rig, c['animation'], t, bones, W2, mesh_node)
        out.append({'id': c['id'], 'animationName': c['animation'], 'armRepairMm': rep,
                    'nmm': nmm.SIGNS.get(c['id'], []), 'bones': sorted(bones)})
        print(f"{c['animation']}: arms {rep} nmm {nmm.SIGNS.get(c['id'], [])}", flush=True)
    return out


def compare(glb_path, out, anims, faces=False, size=(170, 205)):
    """Before (approved base GLB) / after (new GLB) at each clip's worst arm-clearance frame (front, side), or with
    faces=True the face close-up at the clip's middle frame. One row per clip."""
    import cv2
    from rig import load_glb, Rig
    from render import Mesh, render, label
    g0, b0 = load_glb(BASE_GLB)   # before = the approved base
    g1, b1 = load_glb(glb_path)
    rig, mesh = Rig(g1, b1), Mesh(g1, b1)
    C.use_torso(rig, mesh)
    names = mesh.target_names
    rows = []
    for a in anims:
        have0 = a in {x['name'] for x in g0['animations']}
        t1, Q1, W1 = C.sample(g1, b1, rig, a)
        n = len(t1)
        if faces:
            ks = [int(n * f) for f in (0.35, 0.5, 0.65)]
        else:
            dd = [np.minimum(*[x - c for x, c in zip(C.arm_clearance(rig, Q1 if not have0 else C.sample(g0, b0, rig, a)[1],
                                                                     n, s), (C.ELBOW_CLEAR, C.FOREARM_CLEAR))])
                  for s in ('Right', 'Left')]
            ks = [int(np.argmin(np.minimum(*dd)))]
        cells = []
        for tag, (g, b) in (('before', (g0, b0)), ('after', (g1, b1))):
            if tag == 'before' and not have0:
                continue
            t, Q, W = C.sample(g, b, rig, a)
            for k in ks:
                k = min(k, len(t) - 1)
                morph = None if W is None else {nm: float(W[k, i]) for i, nm in enumerate(names) if W[k, i] > 0.01}
                v = mesh.skin(rig, {bn: q[k] for bn, q in Q.items()}, morph)
                for view in (('faceclose',) if faces else ('front', 'side')):
                    cells.append(label(render(mesh, v, VIEWS[view], size=size), f'{a[5:15]} {tag} {view} {t[k]:.1f}'))
        rows.append(np.concatenate(cells, 1))
    w = max(r.shape[1] for r in rows)
    rows = [np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0))) for r in rows]
    cv2.imwrite(out, np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 80])
    print('wrote', out)


def freeze(ids):
    """Copies the current build of each approved sign to FROZEN: later builds reuse it byte-for-byte."""
    import shutil
    b = V4Builder()
    os.makedirs(FROZEN, exist_ok=True)
    for w in ids:
        b.cached(w)
        name = WS.SIGNS[w][0]
        src = os.path.join(REVIEW, f'{name}.npz')  # the build you reviewed (snapshot), else the current one
        if not os.path.exists(src):
            src = os.path.join(CACHE, f'{name}-{b.version}.npz')
        shutil.copyfile(src, os.path.join(FROZEN, f'{name}.npz'))
        print('frozen', name)


def check(glb_path):
    """Every action of the approved base must be in the new GLB with identical keyframe data."""
    from rig import load_glb, read_accessor
    g0, b0 = load_glb(BASE_GLB)
    g1, b1 = load_glb(glb_path)

    def data(g, b, anim):
        return [(ch['target'].get('node'), ch['target']['path'],
                 read_accessor(g, b, anim['samplers'][ch['sampler']]['input']).tobytes(),
                 read_accessor(g, b, anim['samplers'][ch['sampler']]['output']).tobytes()) for ch in anim['channels']]

    new = {a['name']: a for a in g1['animations']}
    for a in g0['animations']:
        assert a['name'] in new, f'missing {a["name"]}'
        assert data(g0, b0, a) == data(g1, b1, new[a['name']]), f'approved action changed: {a["name"]}'
    for key in ('nodes', 'skins', 'meshes', 'materials', 'textures', 'images', 'scenes'):
        assert g0.get(key) == g1.get(key), f'{key} changed'
    added = [n for n in new if n not in {a['name'] for a in g0['animations']}]
    print(f'{len(g0["animations"])} approved actions identical; added {len(added)}: {", ".join(added)}')


def check_v4b_against_round2(glb_path):
    """Every action of the round-2 GLB must be in the new GLB with identical keyframe data."""
    from rig import load_glb, read_accessor
    g0, b0 = load_glb(ROUND2_GLB)
    g1, b1 = load_glb(glb_path)

    def data(g, b, anim):
        out = []
        for ch in anim['channels']:
            s = anim['samplers'][ch['sampler']]
            out.append((ch['target'].get('node'), ch['target']['path'],
                        read_accessor(g, b, s['input']).tobytes(), read_accessor(g, b, s['output']).tobytes()))
        return out

    from rig import Rig
    manifest = json.load(open(glb_path[:-4] + '.json', encoding='utf-8'))
    allowed = {u['animationName']: u for u in manifest.get('upgradesV4', [])}
    rig = Rig(g1, b1)
    new = {a['name']: a for a in g1['animations']}
    same = changed = 0
    worst_hand = 0.0
    for a in g0['animations']:
        assert a['name'] in new, f'missing {a["name"]}'
        d0, d1 = data(g0, b0, a), data(g1, b1, new[a['name']])
        if d0 == d1:
            same += 1
            continue
        u = allowed.get(a['name'])
        assert u, f'changed without an upgrade entry: {a["name"]}'
        ok_nodes = {rig.index[bn] for bn in u['bones']}
        k0 = {(nd, pth): (i, o) for nd, pth, i, o in d0}
        k1 = {(nd, pth): (i, o) for nd, pth, i, o in d1}
        for key in set(k0) | set(k1):
            if k0.get(key) != k1.get(key):
                assert key[1] == 'weights' or key[0] in ok_nodes, f'{a["name"]}: unexpected change {key}'
        if any(bn.endswith('Hand') for bn in u['bones']):  # repaired arm: the hands must not move
            t0, Q0, _ = C.sample(g0, b0, rig, a['name'])
            t1, Q1, _ = C.sample(g1, b1, rig, a['name'])
            for side in ('Right', 'Left'):
                _, p0 = C.fk(rig, Q0, len(t0), [f'{side}HandMiddle4'])
                _, p1 = C.fk(rig, Q1, len(t1), [f'{side}HandMiddle4'])
                worst_hand = max(worst_hand, float(np.abs(p0[f'{side}HandMiddle4'] - p1[f'{side}HandMiddle4']).max()))
        changed += 1
    for key in ('nodes', 'skins', 'meshes', 'materials', 'textures', 'images', 'scenes'):
        assert g0.get(key) == g1.get(key), f'{key} changed'
    assert worst_hand < 0.002, f'a repaired hand moved {worst_hand * 1000:.1f} mm'
    added = [n for n in new if n not in {a['name'] for a in g0['animations']}]
    print(f'{same} round-2 actions identical; {changed} upgraded (only arm / head / face channels, hands moved '
          f'<= {worst_hand * 1000:.2f} mm); added {len(added)}')


if __name__ == '__main__':
    cmd = sys.argv[1]
    ids = [e['id'] for e in V4]
    if cmd == 'verify':
        verify_all(V4Builder(), sys.argv[2:] or ids)
    elif cmd == 'gate':  # gate [id ...]: pass / fail per sign against GATE
        b = V4Builder()
        for w in (sys.argv[2:] or ids):
            fails, vals = gate(b, w)
            print(f"{w:12s} {'PASS' if not fails else 'FAIL ' + str(fails)}  " +
                  ' '.join(f'{k}={v:.3g}' if isinstance(v, float) else f'{k}={v}' for k, v in vals.items()), flush=True)
    elif cmd == 'sheet':
        views = next((a.split('=', 1)[1].split(',') for a in sys.argv if a.startswith('--views=')), None)
        args = [a for a in sys.argv[3:] if not a.startswith('--')]
        sheet(V4Builder(), sys.argv[2], args or ids, **({'views': views} if views else {}))
    elif cmd == 'build':
        build(sys.argv[2], [a for a in sys.argv[3:] if not a.startswith('--')] or None, '--force' in sys.argv)
    elif cmd == 'check':
        check(sys.argv[2])
    elif cmd == 'aliases':  # aliases [manifest.json]: v4 English forms vs the full Original catalog; exit 1 on conflict
        sys.exit(1 if audit_aliases(sys.argv[2] if len(sys.argv) > 2 else None) else 0)
    elif cmd == 'freeze':
        freeze(sys.argv[2:])
    elif cmd == 'compare':  # compare <glb> <out.jpg> [--faces] <anim ...>
        compare(sys.argv[2], sys.argv[3], [a for a in sys.argv[4:] if not a.startswith('--')], '--faces' in sys.argv)

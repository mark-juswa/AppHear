"""Avatar vocabulary v4: new authored word signs (docs/avatar-vocab-v4.md), added to the round-2 GLB.

The approved round-2 GLB (every v1 / v2 / v3 action, sha 33cee630) is copied as it is and the new `SIGN_<ID>_V4`
actions are appended, so no existing clip can change. Signs are authored with signkit (signs_v4_*.py) and finished by
the same pass as the round-2 clips (cleanup.finish_authored).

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
from signs_v4_p1 import V4  # noqa: E402

ROUND2_GLB = os.environ.get('AVATAR_ROUND2_GLB', 'I:/AppHear-AvatarSignsV2/v3b-build/fingerspelling-avatar-v2.glb')
ROUND2_SHA = '33cee630b351b75f'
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
        print(f'{w:12s} contact {worst_c}mm dir t={worst_d[0]} {worst_d[1]} f {worst_d[3]}d p {worst_d[4]}d | '
              f'push {push:.0f} apart {info.get("handsApartMm", {}).get("worstMm", 0):.0f} | bend {m["bend"]:.0f} '
              f'flip {m["flip"]:.0f} twist {m["twist"]:.0f} shake {m["shake"]:.1f} | elbow {eh:+.2f} '
              f'{info["durationS"]:.2f}s{flag}', flush=True)


VIEWS = {
    'front': ((-0.05, 1.33, 1.70), (-0.05, 1.30, 0.0), 30),
    'q34': ((-1.05, 1.42, 1.25), (-0.06, 1.30, 0.12), 30),
    'face': ((-0.30, 1.50, 0.75), (-0.06, 1.44, 0.12), 30),
    'side': ((-1.30, 1.40, 0.35), (-0.05, 1.38, 0.15), 30),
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
        t, Q, W, info = b.cached(w)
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


def build(out_dir, words=None):
    """Round-2 GLB + the v4 actions; manifest = the round-2 manifest + wordsV4 (and the new sha)."""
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
    entries = []
    for e in V4:
        if words and e['id'] not in words:
            continue
        name = WS.SIGNS[e['id']][0]
        frozen = os.path.join(FROZEN, f'{name}.npz')
        t, Q, W, info = b.load_npz(frozen) if os.path.exists(frozen) else b.cached(e['id'])
        frames = [(float(t[k]), {bn: q[k] for bn, q in Q.items()}) for k in range(len(t))]
        weights = None if W is None else [(float(t[k]), W[k]) for k in range(len(t))]
        name = WS.SIGNS[e['id']][0]
        app.add_clip(rig, name, frames, weights, mesh_node if weights is not None else None)
        entries.append({'id': e['id'], 'english': e['english'], 'gloss': e['gloss'], 'animationName': name,
                        'durationMs': int(round(float(t[-1]) * 1000)), 'reference': e['reference'],
                        'phase': e['phase'], 'meaning': e['meaning']})
        print(f'{name}: {t[-1]:.2f}s', flush=True)
    glb = app.glb()
    os.makedirs(out_dir, exist_ok=True)
    open(os.path.join(out_dir, 'fingerspelling-avatar-v2.glb'), 'wb').write(glb)
    manifest['sha256'] = sha(glb)
    manifest['wordsV4'] = entries
    manifest['round2Sha256'] = sha(raw)
    json.dump(manifest, open(os.path.join(out_dir, 'fingerspelling-avatar-v2.json'), 'w', encoding='utf-8'), indent=1)
    print(f'{out_dir}: {len(glb) / 2**20:.1f} MB, {len(entries)} v4 words, sha {sha(glb)[:12]}')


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

    new = {a['name']: a for a in g1['animations']}
    same = 0
    for a in g0['animations']:
        assert a['name'] in new, f'missing {a["name"]}'
        assert data(g0, b0, a) == data(g1, b1, new[a['name']]), f'changed {a["name"]}'
        same += 1
    for key in ('nodes', 'skins', 'meshes', 'materials', 'textures', 'images', 'scenes'):
        assert g0.get(key) == g1.get(key), f'{key} changed'
    added = [n for n in new if n not in {a['name'] for a in g0['animations']}]
    print(f'{same} round-2 actions identical; added {len(added)}: {", ".join(added)}')


if __name__ == '__main__':
    cmd = sys.argv[1]
    ids = [e['id'] for e in V4]
    if cmd == 'verify':
        verify_all(V4Builder(), sys.argv[2:] or ids)
    elif cmd == 'sheet':
        views = next((a.split('=', 1)[1].split(',') for a in sys.argv if a.startswith('--views=')), None)
        args = [a for a in sys.argv[3:] if not a.startswith('--')]
        sheet(V4Builder(), sys.argv[2], args or ids, **({'views': views} if views else {}))
    elif cmd == 'build':
        build(sys.argv[2], sys.argv[3:] or None)
    elif cmd == 'check':
        check(sys.argv[2])
    elif cmd == 'freeze':
        freeze(sys.argv[2:])

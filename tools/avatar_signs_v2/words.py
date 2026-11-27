"""v3 word clips: every reviewed word clip of the Original character, cleaned (cleanup.py) or re-authored
(wordsigns.py), plus the review sheets.

  python -I tools/avatar_signs_v2/words.py sheet <out.jpg> <view> <cols> <ANIM or word ...>
"""
import hashlib
import json
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import load_glb, Rig  # noqa: E402
import cleanup as C  # noqa: E402
import signkit  # noqa: E402
import wordsigns as WS  # noqa: E402

SOURCE = 'android/app/src/aslOriginalWords/assets/asl_animations/original_words_v1/fingerspelling-avatar.glb'
V3 = '_V3'


def code_version():
    """Hash of the toolkit sources: cached clips are reused only while the code that made them is unchanged."""
    here = os.path.dirname(os.path.abspath(__file__))
    h = hashlib.sha256()
    for f in sorted(os.listdir(here)):
        if f.endswith('.py') and f not in ('tracker.py', 'serve.py', 'sheets.py', 'trace.py'):
            h.update(open(os.path.join(here, f), 'rb').read())
    return h.hexdigest()[:16]


class Words:
    def __init__(self, source=SOURCE):
        from render import Mesh
        self.gltf, self.binary = load_glb(source)
        self.rig = Rig(self.gltf, self.binary)
        self.mesh = Mesh(self.gltf, self.binary)
        self.kit = signkit.Kit(self.rig)
        self.by_anim = {a: w for w, (a, _) in WS.SIGNS.items()}
        self.version = code_version()

    def brows(self, t, info, kind):
        """WH-question brows (browDown both sides) held through the sign, eased in and out."""
        names = self.mesh.target_names
        W = np.zeros((len(t), len(names)))
        a, b = info['blendInS'], t[-1] - info['blendOutS']
        env = np.clip(np.minimum((t - a * 0.5) / 0.25, (b + 0.15 - t) / 0.25), 0, 1)
        env = env * env * (3 - 2 * env)
        for n, w in (('browDownLeft', 0.85), ('browDownRight', 0.85), ('eyeSquintLeft', 0.25), ('eyeSquintRight', 0.25)):
            if n in names:
                W[:, names.index(n)] = w * env
        return W

    def letter(self, anim):
        """v3 letters G / H / K: the v2 spec with a reachable, natural wrist (audit: G/H bent 81 deg)."""
        import letters as LT
        c = anim.split('_')[2]
        spec = dict(LT.LETTERS[c])
        if c in 'GH':
            spec.update(wrist=(-0.185, 1.345, 0.255), dir=(1.0, 0.06, 0.45), pole=(-0.95, -0.35, -0.1))
        if c == 'K':
            spec.update(palm=(0.6, 0.0, 0.8))
        saved = LT.LETTERS[c]
        LT.LETTERS[c] = spec
        try:
            self.kit.author._shape_cache.pop((f'letter_{c}', 'Right'), None)
            frames, dur = self.kit.author.letter_frames(c)
        finally:
            LT.LETTERS[c] = saved
        names = sorted({b for _, p in frames for b in p if b not in ('Armature', 'Wolf3D_Avatar')})
        Q = {b: C._qalign(np.array([p.get(b, self.rig.base_r[self.rig.index[b]]) for _, p in frames])) for b in names}
        Q = C.smooth_pose(self.rig, Q, fc_body=8, fc_arm=8, fc_hand=8, fc_fingers=10)
        t = np.array([tt for tt, _ in frames])
        return t, Q, None, {'method': 'authored', 'durationS': round(float(t[-1]), 3)}

    @staticmethod
    def load_npz(path):
        z = np.load(path, allow_pickle=False)
        names = json.loads(str(z['names']))
        Q = {b: z['Q'][:, i] for i, b in enumerate(names)}
        W = z['W'] if z['W'].size else None
        return z['t'], Q, W, json.loads(str(z['info']))

    def build_cached(self, anim, cache_dir):
        """build() with an on-disk cache (npz per clip, keyed by the toolkit source hash)."""
        path = os.path.join(cache_dir, f'{anim}-{self.version}.npz')
        if os.path.exists(path):
            return self.load_npz(path)
        t, Q, W, info = self.build(anim)
        os.makedirs(cache_dir, exist_ok=True)
        names = sorted(Q)
        np.savez_compressed(path, t=t, Q=np.stack([Q[b] for b in names], 1), names=json.dumps(names),
                            W=W if W is not None else np.zeros(0), info=json.dumps(info))
        return t, Q, W, info

    def build(self, anim):
        """(times, {bone: (N, 4)}, morph weights or None, info) for one source animation name."""
        if re.fullmatch(r'SIGN_LETTER_[A-Z]_V2', anim):
            return self.letter(anim)
        word = self.by_anim.get(anim)
        if word:
            sgn = WS.SIGNS[word][1]()
            fr = self.kit.frames(sgn)
            t, Q, info = C.finish_authored(self.rig, self.mesh, fr, anchors=self.kit.anchors)
            info['method'] = 'authored'
            W = self.brows(t, info, sgn.brows) if sgn.brows else None
            return t, Q, W, info
        t, Q, W, info = C.clean_clip(self.gltf, self.binary, self.rig, anim, self.mesh)
        info['method'] = 'cleaned'
        return t, Q, W, info


def sheet(words, out, view, cols, anims, size=(170, 205), old=True):
    import cv2
    from render import render, label, sheet as grid
    rows = []
    for a in anims:
        a = a if a.startswith('SIGN_') else WS.SIGNS[a][0]
        t, Q, W, info = words.build(a)
        print(a, info, flush=True)
        variants = [('new', t, Q)]
        if old:
            t0, Q0, _ = C.sample(words.gltf, words.binary, words.rig, a)
            variants.insert(0, ('old', t0, Q0))
        for tag, tt, QQ in variants:
            cells = []
            for k in np.linspace(0, len(tt) - 1, cols + 2).astype(int)[1:-1]:
                v = words.mesh.skin(words.rig, {b: q[k] for b, q in QQ.items()})
                cells.append(label(render(words.mesh, v, view, size=size), f'{tag} {a[5:17]} {tt[k]:.1f}'))
            rows.append(grid(cells, cols))
    cv2.imwrite(out, np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 80])


if __name__ == '__main__':
    if sys.argv[1] == 'sheet':
        args = [a for a in sys.argv[5:] if not a.startswith('--')]
        sheet(Words(), sys.argv[2], sys.argv[3], int(sys.argv[4]), args, old='--new' not in sys.argv)


def verify(words, word):
    """Per key: how far the authored point (wrist or tip) and directions ended up after the finishing pass.
    Returns rows (time, side, position error mm, finger dir error deg, palm dir error deg)."""
    from scipy.spatial.transform import Rotation as R
    anim, fn = WS.SIGNS[word]
    S = fn()
    fr = words.kit.frames(S)
    t, Q, info = C.finish_authored(words.rig, words.mesh, fr, anchors=words.kit.anchors)
    lead = info['blendInS']
    rows = []
    for (tk, Rk, Lk, _, _) in S.keys:
        k = int(round((tk + lead) * C.FPS))
        k = min(k, len(t) - 1)
        for side, h in (('Right', Rk), ('Left', Lk)):
            if h is None:
                continue
            pt = f'{side}Hand' + (h.tip if h.tip else '')
            wr, wp = C.fk(words.rig, {b: q[k:k + 1] for b, q in Q.items()}, 1, [pt, f'{side}Hand'])
            hw = wr[f'{side}Hand'][0]
            fe = np.degrees(np.arccos(np.clip(np.dot(hw.apply([0, 1, 0]), h.f), -1, 1)))
            pe = np.degrees(np.arccos(np.clip(np.dot(hw.apply([0, 0, 1]), h.p), -1, 1)))
            rows.append((round(tk, 2), side[0], round(float(np.linalg.norm(wp[pt][0] - h.at)) * 1000), round(fe), round(pe)))
    return rows, info


if __name__ == '__main__' and sys.argv[1] == 'verify':
    W = Words()
    for w in (sys.argv[2:] or list(WS.SIGNS)):
        try:
            rows, info = verify(W, w)
        except Exception as e:  # report and go on
            print(f'{w:12s} ERROR {e}', flush=True)
            continue
        worst = max(rows, key=lambda r: r[2] + r[3] + r[4])
        flag = '  <-- check' if worst[2] > 25 or worst[3] > 25 or worst[4] > 30 else ''
        print(f'{w:12s} worst t={worst[0]} {worst[1]} pos {worst[2]}mm fingers {worst[3]}deg palm {worst[4]}deg'
              f' push {info["pushedOutMm"]}{flag}', flush=True)

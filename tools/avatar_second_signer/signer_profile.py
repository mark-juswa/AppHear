"""Signer profile: run the vocabulary toolkit (tools/avatar_signs_v2) on another body, Original untouched.

The toolkit is written for the Original: sign keys are world positions on her body (signkit.LOC landmarks and plain
numbers), thumb targets are metres in her hand, the gate's wrist height is metres. A profile maps all of that onto
the new signer inside this process only (module state of this run; no toolkit file changes):

- landmarks measured on both meshes the same way (ray from the skull centre / spine to the surface, in the head /
  chest bone's own frame), so a key on the Original's chin lands on the new chin, 1 cm in front stays 1 cm in front;
- every key position goes through a thin-plate warp fitted to those landmarks + the main joints + a grid of
  signing-space points (scaled by arm length); finger / palm directions stay (they are anatomical already);
- thumb targets scale with hand length;
- the gate's wrist-height floor is warped; caches and frozen clips point to this signer's own folders.

The new GLB must come from convert.py (same joint names, bone axes and rest rotations as the Original).
"""
import copy
import hashlib
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
KIT_DIR = os.path.join(os.path.dirname(HERE), 'avatar_signs_v2')
sys.path.insert(0, KIT_DIR)
sys.path.insert(0, HERE)

ORIGINAL = 'I:/AppHear-AvatarVocabV4/approved-p3/fingerspelling-avatar-v2.glb'   # read only

FACE = ('forehead', 'eyes', 'nose', 'mouth', 'chin', 'cheek', 'cheekL', 'temple', 'ear')
TORSO = ('neck', 'chest', 'chestR', 'chestL', 'stomach')
# Per-signer key adjustments (applied after the warp; the Original's sign files stay untouched). Each entry says why.
OVERRIDES = {
    'rb_m': {
        # pilot 2026-11-29: claw hands at the stomach pinned the elbows 4.2 cm from the wider suit-jacket waist
        # (2.7 cm with the hands 2.5 cm further forward; 4.7 cm with them 3 cm further apart): 5 cm apart
        'angry': {'spread': 0.05},
        # vocabulary phase 7 (2026-11-29): the right wrist bent 55.4 deg (limit 55) reaching across the midline on
        # this broader body: both hands 2 cm toward the signer's right and 2 cm forward
        'show_me': {'shift': (-0.02, 0.0, 0.02)},
    },
}
PAIR_SCALE = 1.0   # touching hands keep their authored offset (hand-size scaling pulled them into each other)
ANCHOR_JOINTS = ('Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'HeadTop_End', 'RightShoulder',
                 'LeftShoulder', 'RightArm', 'LeftArm', 'RightEye', 'LeftEye')


def ray_out(V, T, o, d):
    """Distance along d from o to the outermost surface crossing (Moller-Trumbore over all triangles)."""
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    e1, e2 = b - a, c - a
    p = np.cross(d, e2)
    det = (e1 * p).sum(1)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    s = o - a
    u = (s * p).sum(1) * inv
    q = np.cross(s, e1)
    v = (q * d).sum(1) * inv
    t = (q * e2).sum(1) * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)
    return float(t[hit].max()) if hit.any() else np.nan


class TPS:
    """3-D thin-plate (biharmonic, phi = r) warp with an affine part."""

    def __init__(self, src, dst, reg=1e-4):
        src, dst = np.asarray(src, float), np.asarray(dst, float)
        n = len(src)
        K = np.linalg.norm(src[:, None] - src[None], axis=2) + reg * np.eye(n)
        P = np.c_[np.ones(n), src]
        A = np.zeros((n + 4, n + 4))
        A[:n, :n], A[:n, n:], A[n:, :n] = K, P, P.T
        rhs = np.zeros((n + 4, 3))
        rhs[:n] = dst
        self.src, self.coef = src, np.linalg.solve(A, rhs)

    def __call__(self, x):
        x = np.atleast_2d(np.asarray(x, float))
        U = np.linalg.norm(x[:, None] - self.src[None], axis=2)
        out = U @ self.coef[:len(self.src)] + np.c_[np.ones(len(x)), x] @ self.coef[len(self.src):]
        return out


class Profile:
    def __init__(self, glb, name, work):
        from rig import load_glb, Rig, qmat
        from render import Mesh
        from sigmesh import MultiMesh
        self.name, self.work, self.glb = name, work, glb
        self.pair = True   # touching hands warped as a pair (library.py tries both and keeps the better clip)
        self.g, self.b = load_glb(glb)
        self.rig = Rig(self.g, self.b)
        self.mesh = MultiMesh(self.g, self.b)
        # low-poly body: densify the torso / neck / head surface for the toolkit's 1 cm slice body model
        import cleanup as C
        self.dense_points = self.mesh.densify(self.rig.names, set(C.BODY_SKIN))
        og, ob = load_glb(ORIGINAL)
        self.rig_o, self.mesh_o = Rig(og, ob), Mesh(og, ob)
        self.glb_sha = hashlib.sha256(open(glb, 'rb').read()).hexdigest()[:12]
        self._qmat = qmat
        self.measure()

    # ------------------------------------------------------------ landmarks
    def _pose(self, rig, mesh, tris):
        wr, wp = rig.world({})
        J = {n: np.asarray(wp[rig.index[n]]) for n in rig.names if n in rig.index}
        Rm = {n: self._qmat(wr[rig.index[n]]) for n in rig.names}
        return mesh.skin(rig, {}), tris, J, Rm

    def measure(self):
        import signkit
        Vo, To, Jo, Ro = self._pose(self.rig_o, self.mesh_o, self.mesh_o.tris)
        Vn, Tn, Jn, Rn = self._pose(self.rig, self.mesh, self.mesh.opaque_tris)
        LOC = {k: np.asarray(v, float) for k, v in signkit.LOC.items()}
        k_head = np.linalg.norm(Jn['HeadTop_End'] - Jn['Head']) / np.linalg.norm(Jo['HeadTop_End'] - Jo['Head'])
        arm = lambda J, s: np.linalg.norm(J[f'{s}ForeArm'] - J[f'{s}Arm']) + np.linalg.norm(J[f'{s}Hand'] - J[f'{s}ForeArm'])
        k_arm = arm(Jn, 'Right') / arm(Jo, 'Right')
        k_sh = np.linalg.norm(Jn['RightArm'] - Jn['LeftArm']) / np.linalg.norm(Jo['RightArm'] - Jo['LeftArm'])
        hand = lambda J: sum(np.linalg.norm(J[b] - J[a]) for a, b in (('RightHand', 'RightHandMiddle1'),
                             ('RightHandMiddle1', 'RightHandMiddle2'), ('RightHandMiddle2', 'RightHandMiddle3'),
                             ('RightHandMiddle3', 'RightHandMiddle4')))
        self.k_hand = hand(Jn) / hand(Jo)
        new, offs = {}, {}
        co, cn = (Jo['Head'] + Jo['HeadTop_End']) / 2, (Jn['Head'] + Jn['HeadTop_End']) / 2
        for k in FACE:
            d = LOC[k] - co
            dist = np.linalg.norm(d)
            d /= dist
            to = ray_out(Vo, To, co, d)
            dn = Rn['Head'] @ (Ro['Head'].T @ d)
            tn = ray_out(Vn, Tn, cn, dn)
            offs[k] = round((dist - to) * 1000, 1)
            new[k] = cn + dn * (tn + (dist - to) * k_head)
        for k in TORSO:
            f = (LOC[k][1] - Jo['Hips'][1]) / (Jo['Neck'][1] - Jo['Hips'][1])
            co_ = Jo['Hips'] + f * (Jo['Neck'] - Jo['Hips'])
            cn_ = Jn['Hips'] + f * (Jn['Neck'] - Jn['Hips'])
            co_[0] = cn_[0] = 0.0
            d = LOC[k] - co_
            dist = np.linalg.norm(d)
            d /= dist
            to = ray_out(Vo, To, co_, d)
            dn = Rn['Spine2'] @ (Ro['Spine2'].T @ d)
            tn = ray_out(Vn, Tn, cn_, dn)
            offs[k] = round((dist - to) * 1000, 1)
            new[k] = cn_ + dn * (tn + (dist - to) * k_sh)
        for k, j in (('shoulderR', 'RightArm'), ('shoulderL', 'LeftArm')):
            new[k] = Jn[j] + (LOC[k] - Jo[j]) * k_sh
        for k in ('space', 'spaceL', 'spell'):
            new[k] = new['chest'] + (LOC[k] - LOC['chest']) * k_arm
        src = [LOC[k] for k in new] + [Jo[j] for j in ANCHOR_JOINTS]
        dst = [new[k] for k in new] + [Jn[j] for j in ANCHOR_JOINTS]
        for k in ('forehead', 'nose', 'mouth', 'chin', 'cheek', 'cheekL'):   # just in front of the face: moves with it
            src.append(LOC[k] + [0, 0, 0.12])
            dst.append(new[k] + np.array([0, 0, 0.12]) * k_arm)
        for dx in (-0.35, 0.0, 0.35):          # signing space in front of the body: scaled by arm length
            for dy in (-0.30, 0.0):
                for dz in (0.22, 0.45):
                    off = np.array([dx, dy, dz])
                    src.append(LOC['chest'] + off)
                    dst.append(new['chest'] + off * k_arm)
        self.warp = TPS(src, dst)
        self.landmarks = {k: np.round(v, 4).tolist() for k, v in new.items()}
        self.loc_surface_mm = offs
        self.scale = {'head': round(float(k_head), 3), 'arm': round(float(k_arm), 3),
                      'shoulders': round(float(k_sh), 3), 'hand': round(float(self.k_hand), 3)}
        # body sizes for the audit tool's torso / head volumes (it scales both by shoulder width; this body's
        # shoulders are much wider than its head / chest relative to the Original)
        def width(V, J, y, bones, rig, mesh):
            main = np.array([rig.names[mesh.joint_nodes[j]] in bones for j in
                             mesh.joints[np.arange(len(mesh.joints)), np.argmax(mesh.weights, 1)]])
            sel = main[:len(V)] & (np.abs(V[:, 1] - y) < 0.015)
            return float(V[sel, 0].max() - V[sel, 0].min())
        eyes_o, eyes_n = (Jo['LeftEye'][1] + Jo['RightEye'][1]) / 2, (Jn['LeftEye'][1] + Jn['RightEye'][1]) / 2
        k0 = float(np.linalg.norm(Jo['RightArm'] - Jo['LeftArm'])) / 0.262
        self.audit_k = {
            'torso': k0 * width(Vn, Jn, new['chest'][1], {'Spine1', 'Spine2'}, self.rig, self.mesh)
            / width(Vo, Jo, LOC['chest'][1], {'Spine1', 'Spine2'}, self.rig_o, self.mesh_o),
            'head': k0 * width(Vn, Jn, eyes_n, {'Head'}, self.rig, self.mesh)
            / width(Vo, Jo, eyes_o, {'Head'}, self.rig_o, self.mesh_o),
            'shoulder': float(np.linalg.norm(Jn['RightArm'] - Jn['LeftArm'])) / 0.262}
        self.audit_k = {k: round(v, 3) for k, v in self.audit_k.items()}
        fit = self.warp(np.array([LOC[k] for k in new])) - np.array([new[k] for k in new])
        self.warp_fit_mm = round(float(np.abs(fit).max() * 1000), 2)

    def P(self, x):
        return self.warp(np.asarray(x, float))[0]

    # ------------------------------------------------------------ toolkit hooks
    def warp_sign(self, sgn):
        """Every key position through the body warp. Hands that touch each other at a key (< 8 cm apart) move as a
        pair: their midpoint is warped and their offset kept (scaled by hand size), so a contact stays a contact on
        a wider body."""
        keys = []
        for (t, Rk, Lk, ease, head) in sgn.keys:
            hs = [copy.copy(h) if h is not None else None for h in (Rk, Lk)]
            if hs[0] is not None and hs[1] is not None and                     np.linalg.norm(np.asarray(Rk.at) - np.asarray(Lk.at)) < 0.08:
                mid = (np.asarray(Rk.at) + np.asarray(Lk.at)) / 2
                m2 = self.P(mid)
                hs[0].at = m2 + (np.asarray(Rk.at) - mid) * PAIR_SCALE
                hs[1].at = m2 + (np.asarray(Lk.at) - mid) * PAIR_SCALE
            else:
                for h, h0 in zip(hs, (Rk, Lk)):
                    if h is not None:
                        h.at = self.P(h0.at)
            keys.append((t, hs[0], hs[1], ease, head))
        out = copy.copy(sgn)
        out.keys = keys
        return out

    def adjust(self, word, sgn):
        o = OVERRIDES.get(self.name, {}).get(word)
        if not o:
            return sgn
        keys = []
        for (t, Rk, Lk, ease, head) in sgn.keys:
            hs = []
            for h, sx in ((Rk, -1.0), (Lk, 1.0)):
                if h is not None and ('shift' in o or 'spread' in o):
                    h = copy.copy(h)
                    h.at = np.asarray(h.at) + np.asarray(o.get('shift', (0, 0, 0))) +                         np.array([sx * o.get('spread', 0.0), 0, 0])
                hs.append(h)
            keys.append((t, hs[0], hs[1], ease, head))
        out = copy.copy(sgn)
        out.keys = keys
        return out

    def apply(self):
        """Point the toolkit at this signer (this process only)."""
        import vocab_v4 as V
        import wordsigns as WS
        os.makedirs(os.path.join(self.work, 'cache'), exist_ok=True)
        os.makedirs(os.path.join(self.work, 'frozen'), exist_ok=True)
        V.CACHE = os.path.join(self.work, 'cache')
        V.FROZEN = os.path.join(self.work, 'frozen')      # no Original clip is ever reused as frozen
        for w, (anim, fn) in list(WS.SIGNS.items()):
            WS.SIGNS[w] = (anim, (lambda f, w: (lambda: self.adjust(w, self.warp_sign(f()))))(fn, w))
        lim = V.GATE['wrist_low_m']
        V.GATE['wrist_low_m'] = round(float(self.P([-0.10, lim, 0.30])[1]), 3)
        return V

    def builder(self):
        V = self.apply()
        prof = self

        class ScaledKit(__import__('signkit').Kit):
            def shape(self, name, side):
                import signkit as K
                import letters as LT
                if (name, side) not in self.cache:
                    spec, thumb = K._SH[name] if name in K._SH else (LT.LETTERS[name]['f'], LT.LETTERS[name]['thumb'])
                    k = prof.k_hand
                    if thumb is None:
                        th = None
                    elif callable(thumb):
                        th = (lambda t: (lambda p: k * np.asarray(t({n: v / k for n, v in p.items()}))))(thumb)
                    else:
                        th = np.asarray(thumb, float) * k
                    self.cache[(name, side)] = self.author.handshape(spec, th, side=side, key=f'{name}')
                return self.cache[(name, side)]

        class SignerBuilder(V.V4Builder):
            def __init__(self):  # noqa: Words.__init__ loads the Original
                import words as WV
                import wordsigns as WS
                self.gltf, self.binary = prof.g, prof.b
                self.rig, self.mesh = prof.rig, prof.mesh
                self.kit = ScaledKit(self.rig)
                self.by_anim = {a: w for w, (a, _) in WS.SIGNS.items()}
                self.base_version = f'{prof.name}-{prof.glb_sha}-{WV.code_version()}-{_own_version()}'

            @property
            def version(self):
                return f'{self.base_version}-pair{int(prof.pair)}'

            @version.setter
            def version(self, v):
                pass

            def cached(self, word, cache=None):
                return super().cached(word, V.CACHE)

        return SignerBuilder()

    def summary(self):
        return {'signer': self.name, 'glbSha': self.glb_sha, 'scale': self.scale, 'warpFitMm': self.warp_fit_mm,
                'auditK': self.audit_k, 'densePoints': self.dense_points,
                'locSurfaceOffsetMm': self.loc_surface_mm, 'landmarks': self.landmarks}


def _own_version():
    h = hashlib.sha256()
    for f in ('signer_profile.py', 'sigmesh.py'):   # the files that change a solve (not reports / packaging)
        h.update(open(os.path.join(HERE, f), 'rb').read())
    return h.hexdigest()[:10]

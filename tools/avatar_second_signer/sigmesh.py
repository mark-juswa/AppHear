"""render.Mesh for signers whose mesh has several primitives / materials (render.Mesh reads exactly one).

Same attributes and skin() as render.Mesh (pos, joints, weights, tris, joint_nodes, ibm, targets, target_names,
colour), so the toolkit (cleanup body model, torso outline, sheets) runs unchanged on it. Triangles of an
alpha-blended / alpha-masked material whose texture is mostly transparent at the triangle are dropped from the
render (hair cards, lashes), never from the body model.
"""
import cv2
import numpy as np

from render import Mesh
from rig import read_accessor


class MultiMesh(Mesh):
    def __init__(self, gltf, binary):  # noqa: super().__init__ reads one primitive only
        mesh = gltf['meshes'][0]
        pos, joints, weights, tris, colour, keep, solid = [], [], [], [], [], [], []
        names = mesh.get('extras', {}).get('targetNames', [])
        targets = {n: [] for n in names}
        base = 0
        for prim in mesh['primitives']:
            a = prim['attributes']
            p = read_accessor(gltf, binary, a['POSITION'])
            pos.append(p)
            joints.append(read_accessor(gltf, binary, a['JOINTS_0']).astype(int))
            w = read_accessor(gltf, binary, a['WEIGHTS_0'])
            weights.append(w / w.sum(1, keepdims=True))
            uv = read_accessor(gltf, binary, a['TEXCOORD_0'])
            t = read_accessor(gltf, binary, prim['indices']).astype(int).reshape(-1, 3)
            for n, tg in zip(names, prim.get('targets', [])):
                targets[n].append(read_accessor(gltf, binary, tg['POSITION']))
            mat = gltf['materials'][prim.get('material', 0)]
            tex = self._texture(gltf, binary, mat)
            c = uv[t].mean(1)
            if tex is None:
                col = np.full((len(t), 3), 150.0, np.float32)
                ok = np.ones(len(t), bool)
            else:
                h, wd = tex.shape[:2]
                px = np.clip((c[:, 0] % 1) * wd, 0, wd - 1).astype(int)
                py = np.clip((c[:, 1] % 1) * h, 0, h - 1).astype(int)
                col = tex[py, px, :3].astype(np.float32)
                ok = np.ones(len(t), bool)
                if mat.get('alphaMode') in ('BLEND', 'MASK') and tex.shape[2] == 4:
                    ok = tex[py, px, 3] > 127
            tris.append(t + base)
            solid.append(np.full(len(t), mat.get('alphaMode', 'OPAQUE') == 'OPAQUE'))
            colour.append(col)
            keep.append(ok)
            base += len(p)
        self.pos = np.concatenate(pos)
        self.joints = np.concatenate(joints)
        self.weights = np.concatenate(weights)
        keep = np.concatenate(keep)
        self.all_tris = np.concatenate(tris)
        self.tris = self.all_tris[keep]
        self.opaque_tris = self.all_tris[np.concatenate(solid)]   # skin and clothes only (landmark rays)
        self.colour = np.concatenate(colour)[keep]
        self.targets = {n: np.concatenate(v) for n, v in targets.items()}
        self.target_names = names
        skin = gltf['skins'][0]
        self.joint_nodes = skin['joints']
        self.ibm = read_accessor(gltf, binary, skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)

    @staticmethod
    def _texture(gltf, binary, mat):
        ref = mat.get('pbrMetallicRoughness', {}).get('baseColorTexture')
        if ref is None:
            return None
        img = gltf['images'][gltf['textures'][ref['index']]['source']]
        view = gltf['bufferViews'][img['bufferView']]
        raw = np.frombuffer(binary, np.uint8, view['byteLength'], view.get('byteOffset', 0))
        tex = cv2.imdecode(raw, cv2.IMREAD_UNCHANGED)
        if tex.ndim == 2:
            tex = cv2.cvtColor(tex, cv2.COLOR_GRAY2BGR)
        return tex

    def densify(self, joint_names, bones, spacing=0.008):
        """Extra surface points on the triangles of `bones` (all three corners mainly bound to one of them), so the
        toolkit's body model (1 cm torso slices, mesh-slice collision) sees a dense surface on a low-poly mesh.
        Points are appended after the real vertices (render triangles unchanged); weights / morphs interpolated."""
        main = np.array([joint_names[self.joint_nodes[j]] in bones for j in
                         self.joints[np.arange(len(self.joints)), np.argmax(self.weights, 1)]])
        T = self.all_tris[main[self.all_tris].all(1)]
        P = self.pos
        new_p, new_j, new_w, new_t, src = [], [], [], [], []
        for a, b, c in T:
            e = max(np.linalg.norm(P[a] - P[b]), np.linalg.norm(P[b] - P[c]), np.linalg.norm(P[c] - P[a]))
            n = int(np.ceil(e / spacing))
            if n < 2:
                continue
            for i in range(1, n):
                for j in range(0, n - i + 1):
                    k = n - i - j
                    if k < 0:
                        continue
                    src.append((a, b, c, i / n, j / n, k / n))
        if not src:
            return 0
        S = np.array(src)
        ia, ib, ic = S[:, 0].astype(int), S[:, 1].astype(int), S[:, 2].astype(int)
        u, v, w = S[:, 3:4], S[:, 4:5], S[:, 5:6]
        pos = u * P[ia] + v * P[ib] + w * P[ic]
        nj = self.weights.shape[0]
        # weights: accumulate the three corners' joint weights, keep the 4 largest
        J = np.concatenate([self.joints[ia], self.joints[ib], self.joints[ic]], 1)
        Wt = np.concatenate([self.weights[ia] * u, self.weights[ib] * v, self.weights[ic] * w], 1)
        jj = np.zeros((len(S), 4), int)
        ww = np.zeros((len(S), 4))
        for r in range(len(S)):
            acc = {}
            for q, x in zip(J[r], Wt[r]):
                acc[q] = acc.get(q, 0.0) + x
            top = sorted(acc.items(), key=lambda kv: -kv[1])[:4]
            for m, (q, x) in enumerate(top):
                jj[r, m], ww[r, m] = q, x
        ww /= ww.sum(1, keepdims=True)
        self.pos = np.concatenate([P, pos])
        self.joints = np.concatenate([self.joints, jj])
        self.weights = np.concatenate([self.weights, ww])
        self.targets = {n: np.concatenate([d, u * d[ia] + v * d[ib] + w * d[ic]]) for n, d in self.targets.items()}
        return len(S) + 0 * nj

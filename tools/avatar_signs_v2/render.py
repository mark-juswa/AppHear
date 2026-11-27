"""Headless preview renderer for the resident avatar: linear blend skinning (as three.js does) + painter's
algorithm rasterization with OpenCV, colours sampled from the diffuse texture per triangle.

Used for the contact sheets (front / side / hand close-ups) without a browser or Blender.
"""
import cv2
import numpy as np

from rig import qmat, read_accessor

VIEWS = {  # (eye, target, vertical fov degrees) in world metres; the avatar faces +Z, right side -X
    'upper': ((-0.05, 1.30, 2.05), (-0.05, 1.22, 0.0), 32),
    'front': ((-0.05, 1.32, 1.55), (-0.05, 1.22, 0.0), 30),
    'side': ((-1.45, 1.32, 0.55), (-0.05, 1.22, 0.05), 30),
    'close': ((-0.12, 1.36, 0.78), (-0.17, 1.32, 0.2), 30),
    'closeSide': ((-0.68, 1.36, 0.45), (-0.17, 1.32, 0.2), 30),
    'face': ((-0.05, 1.45, 0.95), (-0.08, 1.36, 0.1), 32),
    'hand': ((-0.18, 1.45, 0.62), (-0.19, 1.41, 0.26), 28),      # fingerspelling hand, viewer side
    'handSide': ((-0.53, 1.45, 0.40), (-0.19, 1.41, 0.26), 28),  # same, from the signer's right
}


class Mesh:
    def __init__(self, gltf, binary):
        prim = gltf['meshes'][0]['primitives'][0]
        a = prim['attributes']
        self.pos = read_accessor(gltf, binary, a['POSITION'])
        self.joints = read_accessor(gltf, binary, a['JOINTS_0']).astype(int)
        self.weights = read_accessor(gltf, binary, a['WEIGHTS_0'])
        self.weights /= self.weights.sum(1, keepdims=True)
        uv = read_accessor(gltf, binary, a['TEXCOORD_0'])
        self.tris = read_accessor(gltf, binary, prim['indices']).astype(int).reshape(-1, 3)
        skin = gltf['skins'][0]
        self.joint_nodes = skin['joints']
        self.ibm = read_accessor(gltf, binary, skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
        names = gltf['meshes'][0].get('extras', {}).get('targetNames', [])
        self.targets = {n: read_accessor(gltf, binary, t['POSITION']) for n, t in zip(names, prim['targets'])}
        self.target_names = names
        img = gltf['images'][gltf['textures'][gltf['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]
        view = gltf['bufferViews'][img['bufferView']]
        raw = np.frombuffer(binary, np.uint8, view['byteLength'], view.get('byteOffset', 0))
        tex = cv2.imdecode(raw, cv2.IMREAD_COLOR)
        h, w = tex.shape[:2]
        c = uv[self.tris].mean(1)
        px = np.clip((c[:, 0] % 1) * w, 0, w - 1).astype(int)
        py = np.clip((c[:, 1] % 1) * h, 0, h - 1).astype(int)
        self.colour = tex[py, px].astype(np.float32)  # BGR per triangle

    def skin(self, rig, pose, morph=None):
        wr, wp = rig.world(pose)
        mats = np.zeros((len(self.joint_nodes), 4, 4))
        for k, node in enumerate(self.joint_nodes):
            m = np.eye(4)
            m[:3, :3] = qmat(wr[node])
            m[:3, 3] = wp[node]
            mats[k] = m @ self.ibm[k]
        v = self.pos.copy()
        if morph:
            for name, w in morph.items():
                if w:
                    v += w * self.targets[name]
        vh = np.concatenate([v, np.ones((len(v), 1))], 1)
        out = np.zeros((len(v), 3))
        for i in range(4):
            m = mats[self.joints[:, i]]
            out += self.weights[:, i:i + 1] * np.einsum('nij,nj->ni', m, vh)[:, :3]
        return out


def look_at(eye, target):
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    f = target - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 1, 0])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return np.stack([r, u, -f]), eye


def render(mesh, verts, view='front', size=(360, 440), ss=2, bg=(32, 32, 13)):
    eye, target, fov = VIEWS[view] if isinstance(view, str) else view
    R, e = look_at(eye, target)
    cam = (verts - e) @ R.T  # camera space, looking down -Z
    W, H = size[0] * ss, size[1] * ss
    f = (H / 2) / np.tan(np.radians(fov) / 2)
    z = -cam[:, 2]
    px = np.stack([W / 2 + f * cam[:, 0] / z, H / 2 - f * cam[:, 1] / z], 1)
    tri = mesh.tris
    a, b, c = cam[tri[:, 0]], cam[tri[:, 1]], cam[tri[:, 2]]
    n = np.cross(b - a, c - a)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    centre = (a + b + c) / 3
    light = np.abs((n * (-centre / np.linalg.norm(centre, axis=1, keepdims=True))).sum(1))
    shade = 0.35 + 0.75 * light
    depth = z[tri].mean(1)
    order = np.argsort(-depth)
    img = np.zeros((H, W, 3), np.uint8)
    img[:] = bg
    pts = (px[tri] * 16).astype(np.int32)  # 4 fractional bits
    col = np.clip(mesh.colour * shade[:, None], 0, 255)
    for i in order:
        if depth[i] <= 0.05:
            continue
        cv2.fillConvexPoly(img, pts[i], col[i].tolist(), cv2.LINE_AA, 4)
    return cv2.resize(img, size, interpolation=cv2.INTER_AREA)


def label(img, text):
    cv2.putText(img, text, (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (240, 240, 230), 2, cv2.LINE_AA)
    return img


def sheet(cells, cols):
    """cells: list of images of equal size -> grid."""
    h, w = cells[0].shape[:2]
    rows = (len(cells) + cols - 1) // cols
    out = np.zeros((rows * h, cols * w, 3), np.uint8)
    for i, c in enumerate(cells):
        out[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w] = c
    return out

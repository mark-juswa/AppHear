"""Rig math for the AppHear resident avatar (Ready Player Me `Wolf3D_Avatar`, 69 Mixamo-named nodes).

Quaternions are glTF order (x, y, z, w). A pose is {node name: local rotation}; translations and scales stay at
the neutral clip's values (the old clips never animate them either).
"""
import json
import struct

import numpy as np

WIDTH = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16, 'VEC2': 2}
ITEM = {5126: 4, 5122: 2, 5123: 2, 5125: 4, 5121: 1, 5120: 1}
DTYPE = {5126: np.float32, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8, 5120: np.int8}


# ---------------------------------------------------------------- GLB io
def load_glb(path):
    data = open(path, 'rb').read()
    magic, version, _ = struct.unpack('<III', data[:12])
    assert magic == 0x46546C67 and version == 2, path
    json_len = struct.unpack('<I', data[12:16])[0]
    gltf = json.loads(data[20:20 + json_len])
    bin_len = struct.unpack('<I', data[20 + json_len:24 + json_len])[0]
    start = 20 + json_len + 8
    return gltf, bytes(data[start:start + bin_len])


def read_accessor(gltf, binary, index):
    acc = gltf['accessors'][index]
    n = WIDTH[acc['type']]
    if 'bufferView' in acc:
        view = gltf['bufferViews'][acc['bufferView']]
        assert view.get('byteStride') in (None, n * ITEM[acc['componentType']]), 'strided accessor'
        start = view.get('byteOffset', 0) + acc.get('byteOffset', 0)
        out = np.frombuffer(binary, DTYPE[acc['componentType']], acc['count'] * n, start).reshape(acc['count'], n)
        if acc.get('normalized'):
            out = np.maximum(out.astype(np.float32) / np.iinfo(out.dtype).max, -1.0)
        out = out.astype(np.float64)
    else:
        out = np.zeros((acc['count'], n))
    if 'sparse' in acc:
        sp = acc['sparse']
        iv, vv = gltf['bufferViews'][sp['indices']['bufferView']], gltf['bufferViews'][sp['values']['bufferView']]
        idx = np.frombuffer(binary, DTYPE[sp['indices']['componentType']], sp['count'],
                            iv.get('byteOffset', 0) + sp['indices'].get('byteOffset', 0)).astype(int)
        val = np.frombuffer(binary, DTYPE[acc['componentType']], sp['count'] * n,
                            vv.get('byteOffset', 0) + sp['values'].get('byteOffset', 0)).reshape(-1, n)
        out = out.copy()
        out[idx] = val
    return out


# ---------------------------------------------------------------- quaternions
def qnorm(q):
    q = np.asarray(q, float)
    return q / np.linalg.norm(q)


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return np.array([aw * bx + ax * bw + ay * bz - az * by,
                     aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw,
                     aw * bw - ax * bx - ay * by - az * bz])


def qinv(q):
    return np.array([-q[0], -q[1], -q[2], q[3]]) / np.dot(q, q)


def qaxis(axis, degrees):
    axis = np.asarray(axis, float)
    axis = axis / np.linalg.norm(axis)
    h = np.radians(degrees) / 2
    return np.array([*(axis * np.sin(h)), np.cos(h)])


def qrot(q, v):
    return qmat(q) @ np.asarray(v, float)


def qmat(q):
    x, y, z, w = qnorm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def mat_to_q(m):
    t = np.trace(m)
    if t > 0:
        s = np.sqrt(t + 1.0) * 2
        q = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, 0.25 * s]
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = np.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2
        q = [0.25 * s, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s, (m[2, 1] - m[1, 2]) / s]
    elif m[1, 1] > m[2, 2]:
        s = np.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2
        q = [(m[0, 1] + m[1, 0]) / s, 0.25 * s, (m[1, 2] + m[2, 1]) / s, (m[0, 2] - m[2, 0]) / s]
    else:
        s = np.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2
        q = [(m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, 0.25 * s, (m[1, 0] - m[0, 1]) / s]
    return qnorm(q)


def qslerp(a, b, t):
    a, b = qnorm(a), qnorm(b)
    d = np.dot(a, b)
    if d < 0:
        b, d = -b, -d
    if d > 0.9995:
        return qnorm(a + t * (b - a))
    th = np.arccos(d)
    return (np.sin((1 - t) * th) * a + np.sin(t * th) * b) / np.sin(th)


def q_between(u, v):
    """Shortest rotation taking direction u to direction v."""
    u = np.asarray(u, float) / np.linalg.norm(u)
    v = np.asarray(v, float) / np.linalg.norm(v)
    c = np.cross(u, v)
    d = np.dot(u, v)
    if d < -0.999999:
        perp = np.cross(u, [1, 0, 0])
        if np.linalg.norm(perp) < 1e-6:
            perp = np.cross(u, [0, 1, 0])
        return qaxis(perp, 180)
    return qnorm([*c, 1 + d])


def frame_q(primary_from, secondary_from, primary_to, secondary_to):
    """Rotation mapping a (primary, secondary) direction pair onto another pair (primary exact)."""
    def basis(p, s):
        p = np.asarray(p, float) / np.linalg.norm(p)
        s = np.asarray(s, float) - np.dot(s, p) * p
        s /= np.linalg.norm(s)
        return np.column_stack([p, s, np.cross(p, s)])
    return mat_to_q(basis(primary_to, secondary_to) @ basis(primary_from, secondary_from).T)


# ---------------------------------------------------------------- rig
class Rig:
    def __init__(self, gltf, binary, base_clip='SIGN_RELAXED_NEUTRAL'):
        self.gltf, self.binary = gltf, binary
        self.nodes = gltf['nodes']
        self.names = [n.get('name') for n in self.nodes]
        self.index = {n: i for i, n in enumerate(self.names)}
        self.parent = {}
        for i, n in enumerate(self.nodes):
            for c in n.get('children', []):
                self.parent[c] = i
        self.order = []  # parents before children
        seen = set()

        def visit(i):
            if i in seen:
                return
            if i in self.parent:
                visit(self.parent[i])
            seen.add(i)
            self.order.append(i)
        for i in range(len(self.nodes)):
            visit(i)
        self.rest_t = [np.array(n.get('translation', [0, 0, 0]), float) for n in self.nodes]
        self.rest_r = [np.array(n.get('rotation', [0, 0, 0, 1]), float) for n in self.nodes]
        self.rest_s = [np.array(n.get('scale', [1, 1, 1]), float) for n in self.nodes]
        self.base_t, self.base_r, self.base_s = list(self.rest_t), list(self.rest_r), list(self.rest_s)
        if base_clip:
            anim = next(a for a in gltf['animations'] if a['name'] == base_clip)
            for ch in anim['channels']:
                s = anim['samplers'][ch['sampler']]
                v = read_accessor(gltf, binary, s['output'])[0]
                node, path = ch['target']['node'], ch['target']['path']
                {'rotation': self.base_r, 'translation': self.base_t, 'scale': self.base_s}[path][node] = v

    def clip_pose(self, name, time):
        """Local rotations of an existing clip at `time` (linear/step sampled)."""
        anim = next(a for a in self.gltf['animations'] if a['name'] == name)
        pose = {}
        for ch in anim['channels']:
            if ch['target']['path'] != 'rotation':
                continue
            s = anim['samplers'][ch['sampler']]
            t = read_accessor(self.gltf, self.binary, s['input'])[:, 0]
            v = read_accessor(self.gltf, self.binary, s['output'])
            k = int(np.clip(np.searchsorted(t, time, 'right') - 1, 0, len(t) - 1))
            if s.get('interpolation') == 'STEP' or k == len(t) - 1:
                q = v[k]
            else:
                f = (time - t[k]) / max(t[k + 1] - t[k], 1e-9)
                q = qslerp(v[k], v[k + 1], np.clip(f, 0, 1))
            pose[self.names[ch['target']['node']]] = qnorm(q)
        return pose

    def world(self, pose=None):
        """World (rotation quaternion, position) of every node for {name: local rotation}."""
        pose = pose or {}
        wr, wp, ws = [None] * len(self.nodes), [None] * len(self.nodes), [None] * len(self.nodes)
        for i in self.order:
            r = pose.get(self.names[i], self.base_r[i])
            t, s = self.base_t[i], self.base_s[i]
            if i in self.parent:
                p = self.parent[i]
                wp[i] = wp[p] + qrot(wr[p], ws[p] * t)
                wr[i] = qnorm(qmul(wr[p], r))
                ws[i] = ws[p] * s
            else:
                wp[i], wr[i], ws[i] = t.copy(), qnorm(r), s.copy()
        return wr, wp

    def pos(self, pose, name):
        return self.world(pose)[1][self.index[name]]

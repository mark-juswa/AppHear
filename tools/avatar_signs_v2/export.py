"""Appends authored clips to a copy of the resident GLB (existing actions stay untouched as the fallback)."""
import json
import struct

import numpy as np

from rig import qnorm


def _pad(buf, n=4, byte=b'\0'):
    while len(buf) % n:
        buf += byte
    return buf


class Appender:
    def __init__(self, gltf, binary):
        self.gltf = json.loads(json.dumps(gltf))
        self.bin = bytearray(binary)
        self.time_cache = {}

    def accessor(self, array, kind, minmax=False):
        array = np.ascontiguousarray(array, np.float32)
        _pad(self.bin)
        view = {'buffer': 0, 'byteOffset': len(self.bin), 'byteLength': array.nbytes}
        self.bin += array.tobytes()
        self.gltf['bufferViews'].append(view)
        acc = {'bufferView': len(self.gltf['bufferViews']) - 1, 'componentType': 5126,
               'count': int(array.shape[0]), 'type': kind}
        if minmax:
            acc['min'] = [float(v) for v in array.min(axis=0)]
            acc['max'] = [float(v) for v in array.max(axis=0)]
        self.gltf['accessors'].append(acc)
        return len(self.gltf['accessors']) - 1

    def times(self, t):
        key = tuple(np.round(t, 6))
        if key not in self.time_cache:
            self.time_cache[key] = self.accessor(np.asarray(t).reshape(-1, 1), 'SCALAR', minmax=True)
        return self.time_cache[key]

    def add_clip(self, rig, name, frames, weights=None, mesh_node=None):
        """frames: [(time, {node name: local rotation})]; weights: [(time, np.array(n_targets))] or None."""
        assert name not in {a['name'] for a in self.gltf['animations']}, name
        times = np.array([t for t, _ in frames])
        end = float(times[-1])
        channels, samplers = [], []

        def add(node, path, t, values, kind):
            samplers.append({'input': self.times(t), 'output': self.accessor(values, kind), 'interpolation': 'LINEAR'})
            channels.append({'sampler': len(samplers) - 1, 'target': {'node': node, 'path': path}})

        for i, node_name in enumerate(rig.names):
            if node_name in ('Armature', 'Wolf3D_Avatar'):
                continue
            q = np.array([qnorm(p.get(node_name, rig.base_r[i])) for _, p in frames])
            for k in range(1, len(q)):  # keep the shortest path between keys
                if np.dot(q[k], q[k - 1]) < 0:
                    q[k] = -q[k]
            if np.allclose(q, q[0], atol=1e-6):
                add(i, 'rotation', [0.0, end], np.stack([q[0], q[0]]), 'VEC4')
            else:
                add(i, 'rotation', times, q, 'VEC4')
            add(i, 'translation', [0.0, end], np.stack([rig.base_t[i]] * 2), 'VEC3')
            add(i, 'scale', [0.0, end], np.stack([rig.base_s[i]] * 2), 'VEC3')
        if weights is not None:
            wt = np.array([t for t, _ in weights])
            wv = np.concatenate([w for _, w in weights]).reshape(-1, 1)
            add(mesh_node, 'weights', wt, wv, 'SCALAR')
        self.gltf['animations'].append({'name': name, 'channels': channels, 'samplers': samplers})
        return end

    def glb(self):
        self.gltf['buffers'] = [{'byteLength': len(_pad(self.bin))}]
        text = json.dumps(self.gltf, separators=(',', ':')).encode()
        text = _pad(bytearray(text), 4, b' ')
        binary = bytes(_pad(self.bin))
        total = 12 + 8 + len(text) + 8 + len(binary)
        return (struct.pack('<III', 0x46546C67, 2, total) + struct.pack('<II', len(text), 0x4E4F534A) + bytes(text)
                + struct.pack('<II', len(binary), 0x004E4942) + binary)

"""Patched copy of the Original's approved GLB: re-solved clips for words whose sign keys were fixed after approval.

    set AVATAR_V4_CACHE=<isolated cache>  set AVATAR_V4_FROZEN=<empty dir>
    python -I tools/avatar_second_signer/original_patch.py <out dir> <word:ANIMATION ...>

The approved file (vocab_v4.BASE_GLB) is only read. Each listed action gets new rotation / morph-weight channels
(Appender.replace_channels; the word is finished exactly as the vocabulary build finishes it: keys, finishing
passes, non-manual markers); every other action is checked byte-identical. The manifest copy gets the new sha256,
the clip's duration and a `patches` entry. The vocabulary session adopts the copy as its next base.

2026-11-29: how:SIGN_HOW_V3 (the user's review: "the arm rotates": the forearm spun 360 deg; signs_b3.how).
"""
import hashlib
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'avatar_signs_v2'))


def main(out_dir, items):
    import vocab_v4 as V
    from export import Appender
    from rig import Rig, load_glb, read_accessor
    raw = open(V.BASE_GLB, 'rb').read()
    assert hashlib.sha256(raw).hexdigest().startswith(V.BASE_SHA), 'unexpected base GLB'
    gltf, binary = load_glb(V.BASE_GLB)
    manifest = json.load(open(V.BASE_GLB[:-4] + '.json', encoding='utf-8'))
    rig = Rig(gltf, binary)
    app = Appender(gltf, binary)
    mesh_node = rig.index['Wolf3D_Avatar']
    b = V.V4Builder()
    patches = []
    for item in items:
        word, anim = item.split(':')
        t, Q, W, info = b.finished(word)
        Q = {bn: q for bn, q in Q.items() if bn in rig.index and bn not in ('Armature', 'Wolf3D_Avatar')}
        app.replace_channels(rig, anim, t, Q, W, mesh_node if W is not None else None)
        dur = int(round(float(t[-1]) * 1000))
        for f in manifest.get('fixesV3', []):
            if f['animationName'] == anim:
                f['durationMs'] = dur
        patches.append({'word': word, 'animationName': anim, 'durationMs': dur, 'date': '2026-11-29',
                        'reason': 'user review: the forearm spun 360 deg (HOW rolled backward); keys fixed in signs_b3.how'})
        print(anim, f'{t[-1]:.2f}s', flush=True)
    data = app.glb()
    # every other action unchanged (sampled output of every channel)
    g1, b1 = load_glb_bytes(data)
    names = {a for a in (i.split(':')[1] for i in items)}
    same = 0
    for a0, a1 in zip(gltf['animations'], g1['animations']):
        assert a0['name'] == a1['name']
        if a0['name'] in names:
            continue
        for c0, c1 in zip(a0['channels'], a1['channels']):
            s0, s1 = a0['samplers'][c0['sampler']], a1['samplers'][c1['sampler']]
            for k in ('input', 'output'):
                assert np.array_equal(read_accessor(gltf, binary, s0[k]), read_accessor(g1, b1, s1[k])), a0['name']
        same += 1
    os.makedirs(out_dir, exist_ok=True)
    open(os.path.join(out_dir, 'fingerspelling-avatar-v2.glb'), 'wb').write(data)
    manifest['sha256'] = hashlib.sha256(data).hexdigest()
    manifest['patchedFromSha256'] = hashlib.sha256(raw).hexdigest()
    manifest['patches'] = manifest.get('patches', []) + patches
    json.dump(manifest, open(os.path.join(out_dir, 'fingerspelling-avatar-v2.json'), 'w', encoding='utf-8'), indent=1)
    print(f'{same} other actions identical; {out_dir}: sha {manifest["sha256"][:12]}, {len(data) / 2 ** 20:.1f} MB')


def load_glb_bytes(data):
    import struct
    jl = struct.unpack('<I', data[12:16])[0]
    g = json.loads(data[20:20 + jl])
    bl = struct.unpack('<I', data[20 + jl:24 + jl])[0]
    return g, bytes(data[28 + jl:28 + jl + bl])


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])

"""Contact sheets of the built clips (headless). Reads the built GLB, so it also checks the export.

  python -I tools/avatar_signs_v2/sheets.py <build dir> letters|questions|compare|trace [names...]
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import Rig, load_glb, read_accessor  # noqa: E402
from render import Mesh, render, label, sheet  # noqa: E402


def clip_duration(gltf, binary, name):
    a = next(a for a in gltf['animations'] if a['name'] == name)
    return max(float(read_accessor(gltf, binary, s['input'])[-1, 0]) for s in a['samplers'])


def clip_morph(gltf, binary, mesh, name, t):
    a = next(a for a in gltf['animations'] if a['name'] == name)
    for ch in a['channels']:
        if ch['target']['path'] == 'weights':
            s = a['samplers'][ch['sampler']]
            times = read_accessor(gltf, binary, s['input'])[:, 0]
            vals = read_accessor(gltf, binary, s['output']).reshape(len(times), -1)
            k = np.interp(t, times, np.arange(len(times)))
            lo = int(np.floor(k)); hi = min(lo + 1, len(times) - 1)
            v = vals[lo] * (1 - (k - lo)) + vals[hi] * (k - lo)
            return dict(zip(mesh.target_names, v))
    return None


def frame(rig, mesh, gltf, binary, name, t, views, size):
    pose = rig.clip_pose(name, t)
    verts = mesh.skin(rig, pose, clip_morph(gltf, binary, mesh, name, t))
    if any(v in ('hand', 'handSide') for v in views):  # follow the right hand (palm centre)
        c = rig.world(pose)[1][rig.index['RightHandMiddle1']]
        auto = {'hand': (tuple(c + [0.01, 0.04, 0.36]), tuple(c), 28),
                'handSide': (tuple(c + [-0.34, 0.04, 0.14]), tuple(c), 28)}
        views = [auto.get(v, v) for v in views]
    return np.concatenate([render(mesh, verts, v, size) for v in views], 1)


def main(build, mode, names):
    path = os.path.join(build, 'preview.glb')
    gltf, binary = load_glb(path)
    rig, mesh = Rig(gltf, binary), Mesh(gltf, binary)
    out = os.path.join(build, 'renders')
    os.makedirs(out, exist_ok=True)
    have = {a['name'] for a in gltf['animations']}
    hold = {'J': 1.45, 'Z': 1.7}  # J / Z: end of the traced path
    if mode == 'letters':
        letters = names or list('ABCDEFGHIJKLMNOPQRSTUVWXYZ')
        cells = []
        for c in letters:
            img = frame(rig, mesh, gltf, binary, f'SIGN_LETTER_{c}_V2', hold.get(c, 0.6), ['hand', 'handSide'], (300, 300))
            cells.append(label(img, c + (' (end of path)' if c in hold else '')))
        cv2.imwrite(os.path.join(out, 'letters_' + ''.join(letters) + '.png'), sheet(cells, 4))
    elif mode == 'questions':  # five frames through each sign, front + side
        rows = []
        for w in names or ['WHAT', 'WHERE', 'WHEN', 'WHO', 'WHY', 'HOW']:
            name = f'SIGN_{w}_V2'
            d = clip_duration(gltf, binary, name)
            cells = [label(frame(rig, mesh, gltf, binary, name, d * f, ['front', 'side'], (200, 240)),
                           f'{w} {d * f:.2f}s') for f in (0.22, 0.36, 0.5, 0.64, 0.78)]
            rows.append(np.concatenate(cells, 1))
        cv2.imwrite(os.path.join(out, 'questions.png'), np.concatenate(rows, 0))
    elif mode == 'compare':  # old (left) vs new (right), front close-up
        cells = []
        for c in names or list('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            old = f'SIGN_LETTER_{c}_WOLF3D_PREVIEW'
            a = frame(rig, mesh, gltf, binary, old, clip_duration(gltf, binary, old) * 0.7, ['front'], (220, 260))
            b = frame(rig, mesh, gltf, binary, f'SIGN_LETTER_{c}_V2', hold.get(c, 0.6), ['front'], (220, 260))
            cells.append(label(np.concatenate([a, b], 1), f'{c} old | new'))
        cv2.imwrite(os.path.join(out, 'compare.png'), sheet(cells, 6))
    elif mode == 'strip':  # time strips: names = clip [n frames] [views]
        name = names[0]
        n = int(names[1]) if len(names) > 1 else 8
        views = names[2].split(',') if len(names) > 2 else ['front', 'side']
        d = clip_duration(gltf, binary, name)
        cells = [label(frame(rig, mesh, gltf, binary, name, d * k / (n - 1), views, (260, 300)), f'{d * k / (n - 1):.2f}s')
                 for k in range(n)]
        cv2.imwrite(os.path.join(out, f'strip_{name}.png'), sheet(cells, min(n, 4 if len(views) > 1 else 8)))
    print('ok', sorted(n for n in have if n.endswith('_V2'))[:3], '...')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3:])

"""Thumbnail strips (4 frames, hand-following close-up) for every Original-character clip in the inventory.

  python -I tools/avatar_audit/thumbs.py <data dir>   -> <data dir>/thumbs/original/<animation>.jpg
The New character's GLB is meshopt/KTX2 compressed, so it has no headless thumbnails (the viewer plays it live).
"""
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'avatar_signs_v2'))
from rig import Rig, load_glb  # noqa: E402
from render import Mesh, render  # noqa: E402
from sheets import clip_duration, clip_morph  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, '..', '..'))


def main(data):
    inv = json.load(open(os.path.join(data, 'inventory.json'), encoding='utf-8'))
    glb = os.path.join(REPO, inv['characters']['original']['glb'].lstrip('/'))
    gltf, binary = load_glb(glb)
    rig, mesh = Rig(gltf, binary), Mesh(gltf, binary)
    out = os.path.join(data, 'thumbs', 'original')
    os.makedirs(out, exist_ok=True)
    names = sorted({c['animation'] for c in inv['clips'] if c['character'] == 'original'})
    for k, name in enumerate(names):
        path = os.path.join(out, name + '.jpg')
        if os.path.exists(path):
            continue
        d = clip_duration(gltf, binary, name)
        cells = []
        for f in (0.25, 0.45, 0.65, 0.85):
            t = d * f
            pose = rig.clip_pose(name, t)
            v = mesh.skin(rig, pose, clip_morph(gltf, binary, mesh, name, t))
            wp = rig.world(pose)[1]
            hand = (wp[rig.index['RightHandMiddle1']] + wp[rig.index['LeftHandMiddle1']]) / 2 \
                if wp[rig.index['LeftHandMiddle1']][1] > 1.05 else wp[rig.index['RightHandMiddle1']]
            c = np.array([hand[0] * 0.6, max(hand[1], 1.15) * 0.6 + 1.35 * 0.4, 0.1])
            view = (tuple(c + [0.0, 0.05, 0.95]), tuple(c), 32)
            cells.append(render(mesh, v, view, (150, 170)))
        cv2.imwrite(path, np.concatenate(cells, 1), [cv2.IMWRITE_JPEG_QUALITY, 80])
        if k % 25 == 0:
            print(k, '/', len(names), flush=True)
    print('done', len(names))


if __name__ == '__main__':
    main(sys.argv[1])

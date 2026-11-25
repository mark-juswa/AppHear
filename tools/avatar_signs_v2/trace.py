"""Fingertip paths of J (little finger) and Z (index), as the VIEWER sees them (front, mirrored) and from above.

  python -I tools/avatar_signs_v2/trace.py <build dir>  -> <build>/renders/trace_JZ.png
"""
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import Rig, load_glb  # noqa: E402
from sheets import clip_duration  # noqa: E402


def path(rig, gltf, binary, clip, bone):
    d = clip_duration(gltf, binary, clip)
    ts = np.linspace(0, d, int(d * 60) + 1)
    return ts, np.array([rig.world(rig.clip_pose(clip, t))[1][rig.index[bone]] for t in ts])


def main(build):
    gltf, binary = load_glb(os.path.join(build, 'preview.glb'))
    rig = Rig(gltf, binary)
    fig, ax = plt.subplots(2, 4, figsize=(14, 7))
    for col, (clip, bone, title) in enumerate([('SIGN_LETTER_J_V2', 'RightHandPinky4', 'J new'),
                                               ('SIGN_LETTER_J_WOLF3D_PREVIEW', 'RightHandPinky4', 'J old'),
                                               ('SIGN_LETTER_Z_V2', 'RightHandIndex4', 'Z new'),
                                               ('SIGN_LETTER_Z_WOLF3D_PREVIEW', 'RightHandIndex4', 'Z old')]):
        ts, p = path(rig, gltf, binary, clip, bone)
        # viewer faces the avatar: viewer's right = avatar's left (+X)  -> plot x as seen by the viewer = +X
        a = ax[0, col]
        a.scatter(p[:, 0], p[:, 1], c=ts, cmap='viridis', s=8)
        a.plot(p[0, 0], p[0, 1], 'go'); a.plot(p[-1, 0], p[-1, 1], 'rs')
        a.set_title(f'{title}: front (viewer)'); a.set_aspect('equal'); a.grid(alpha=.3)
        a = ax[1, col]
        a.scatter(p[:, 0], p[:, 2], c=ts, cmap='viridis', s=8)
        a.set_title('top (z = toward viewer)'); a.set_aspect('equal'); a.grid(alpha=.3)
    fig.tight_layout()
    out = os.path.join(build, 'renders', 'trace_JZ.png')
    fig.savefig(out, dpi=80)
    print(out)


if __name__ == '__main__':
    main(sys.argv[1])

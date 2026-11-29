"""Side-by-side sheet of the same clips on the Original and on a second signer (each from its built GLB).

    python -I tools/avatar_second_signer/both_sheet.py <out.jpg> <signer glb> <anim ...> [--views=faceclose,side]
        [--cols=4] [--size=170x205]

Rows per clip and view: Original, then the signer, same moments (share of the clip), same shots (the signer's
cameras warped to its body, pilot.cams). Used for every new vocabulary clip (lessons: look at both signers).
Environment: ORIGINAL_REVIEW_GLB (the Original's build), SIGNER_* as pilot.py.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'avatar_signs_v2'))
sys.path.insert(0, HERE)
import pilot  # noqa: E402


def main(out, signer_glb, anims, views=('faceclose', 'side'), cols=4, size=(170, 205)):
    import cv2
    import cleanup as C
    from render import render, label, sheet as grid, Mesh
    from rig import load_glb, Rig
    prof = __import__('signer_profile').Profile(pilot.GLB, pilot.NAME, pilot.WORK)
    cam = pilot.cams(prof)
    g, b = load_glb(pilot.REVIEW)
    bodies = [(g, b, Rig(g, b), Mesh(g, b))]
    sb = prof.builder()   # the signer's body: every mesh (body, head, hair) as the pilot sheets render it
    g, b = load_glb(signer_glb)
    bodies.append((g, b, sb.rig, sb.mesh))
    rows = []
    for anim in anims:
        for view in views:
            for side, (g, b, rig, mesh) in enumerate(bodies):
                t, Q, W = C.sample(g, b, rig, anim)
                names = mesh.target_names
                cells = []
                for u in np.linspace(0.3, 0.7, cols):
                    k = int(u * (len(t) - 1))
                    morph = None if W is None else {n: float(W[k, i]) for i, n in enumerate(names) if W[k, i] > 0.01}
                    v = mesh.skin(rig, {bn: q[k] for bn, q in Q.items()}, morph)
                    tag = 'orig' if side == 0 else pilot.NAME
                    cells.append(label(render(mesh, v, cam[view][side], size=size), f'{tag} {anim[5:16]} {view} {t[k]:.1f}'))
                rows.append(grid(cells, cols))
    cv2.imwrite(out, np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 82])
    print('wrote', out)


if __name__ == '__main__':
    opts = {a[2:].split('=')[0]: a.split('=', 1)[1] for a in sys.argv if a.startswith('--')}
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    main(args[0], args[1], args[2:], tuple(opts.get('views', 'faceclose,side').split(',')), int(opts.get('cols', 4)),
         tuple(int(x) for x in opts.get('size', '170x205').split('x')))

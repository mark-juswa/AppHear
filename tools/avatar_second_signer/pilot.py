"""Second-signer retarget pilot: the vocabulary toolkit's signs re-solved on a new body, through the same gate.

Run from the repository root (signkit's Original kit loads the in-tree Original GLB by relative path):

    python -I tools/avatar_second_signer/pilot.py gate  [id ...]          gate values on the new signer (+ JSON)
    python -I tools/avatar_second_signer/pilot.py sheet <out.jpg> [id ...] [--views=front,q34,side,face,hand]
    python -I tools/avatar_second_signer/pilot.py rot   [ANIM ...]         rotation clips: copy + finishing + metrics
    python -I tools/avatar_second_signer/pilot.py glb   <out dir> [id ...] signer GLB + the pilot clips (audit tool)

Environment: SIGNER_GLB (convert.py output), SIGNER_NAME, SIGNER_WORK (cache folder on I:), ORIGINAL_REVIEW_GLB
(the Original build whose clips are shown beside the new ones; read only).
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'avatar_signs_v2'))
sys.path.insert(0, HERE)

GLB = os.environ.get('SIGNER_GLB', 'I:/AppHear-SecondSigner/rb_m/signer_rb_m.glb')
NAME = os.environ.get('SIGNER_NAME', 'rb_m')
WORK = os.environ.get('SIGNER_WORK', 'I:/AppHear-SecondSigner/rb_m/work')
REVIEW = os.environ.get('ORIGINAL_REVIEW_GLB', 'I:/AppHear-AvatarVocabV4/approved-p7/fingerspelling-avatar-v2.glb')
PILOT = ['answer', 'quiet', 'patient', 'help', 'share', 'full', 'three', 'seven', 'angry', 'hurt', 'nervous', 'what']
ROT = ['SIGN_DRINK_V3', 'SIGN_BOOK_V3']


def setup():
    import signer_profile as SP
    prof = SP.Profile(GLB, NAME, WORK)
    b = prof.builder()
    return prof, b


def gate_all(ids):
    prof, b = setup()
    import vocab_v4 as V
    rows = {}
    review = {}
    man = REVIEW[:-4] + '.json'
    if os.path.exists(man):
        review = {e['id']: e.get('gate', {}) for e in json.load(open(man, encoding='utf-8')).get('wordsV4', [])}
    for w in ids:
        try:
            fails, vals = V.gate(b, w)
        except Exception as e:  # report and go on
            print(f'{w:10s} ERROR {e!r}', flush=True)
            rows[w] = {'error': repr(e)}
            continue
        t, Q, W, info = b.finished(w)
        vals['audit_pen_body_mm'] = round(audit_pen_body(b.rig, Q, len(t), prof.audit_k['torso'],
                                                         prof.audit_k['head']) * 1000, 1)
        fails = [f for f in fails if f[0] != 'audit_pen_mm'] +             ([('audit_pen_body_mm', vals['audit_pen_body_mm'], 15)] if vals['audit_pen_body_mm'] > 15 else [])
        rows[w] = {'fails': [list(map(str, f)) for f in fails], 'values': vals, 'original': review.get(w)}
        print(f"{w:10s} {'PASS' if not fails else 'FAIL ' + str(fails)}  " +
              ' '.join(f'{k}={v:.3g}' if isinstance(v, float) else f'{k}={v}' for k, v in vals.items()), flush=True)
    out = {'profile': prof.summary(), 'gateLimits': {k: v for k, v in V.GATE.items()}, 'signs': rows}
    os.makedirs(WORK, exist_ok=True)
    json.dump(out, open(os.path.join(WORK, 'gate.json'), 'w'), indent=1, default=float)
    print('wrote', os.path.join(WORK, 'gate.json'))


def audit_pen_body(rig, Q, n, k_torso, k_head):
    """vocab_v4.audit_penetration with the torso and head volumes scaled by this body's measured chest / head width
    (the stock check scales both by shoulder width)."""
    import cleanup as C
    names = ['Hips', 'Neck', 'Head']
    pts = []
    for sd in ('Right', 'Left'):
        pts += [f'{sd}Hand', f'{sd}HandMiddle1'] + [f'{sd}Hand{f}4' for f in ('Index', 'Middle', 'Ring', 'Pinky')]
    _, wp = C.fk(rig, Q, n, names + pts)
    k, kh = k_torso, k_head
    Hh, Nn, Hd = wp['Hips'], wp['Neck'], wp['Head']
    worst = 0.0
    for pn in pts:
        P = wp[pn]
        band = (P[:, 1] > Hh[:, 1] + 0.05 * k) & (P[:, 1] < Nn[:, 1] - 0.03 * k)
        cx, cz = (Hh[:, 0] + Nn[:, 0]) / 2, (Hh[:, 2] + Nn[:, 2]) / 2 + 0.03 * k
        qv = ((P[:, 0] - cx) / (0.135 * k)) ** 2 + ((P[:, 2] - cz) / (0.105 * k)) ** 2
        d = np.where(band & (qv < 1), (1 - np.sqrt(np.minimum(qv, 1))) * 0.105 * k, 0)
        Cc = Hd + np.array([0, 0.075 * kh, 0.025 * kh])
        dh = 0.085 * kh - np.linalg.norm(P - Cc, axis=1)
        worst = max(worst, float(d.max()), float(dh.max()))
    return worst


def original_clip(og, ob, rig_o, anim):
    import cleanup as C
    t, Q, W = C.sample(og, ob, rig_o, anim)
    return t, Q, W


def cams(prof):
    """The Original's sheet cameras and the same shots on the new body (targets warped, distances by arm scale)."""
    import vocab_v4 as V
    k = prof.scale['arm']
    out = {}
    for name, (eye, tgt, fov) in V.VIEWS.items():
        t2 = prof.P(tgt)
        e2 = t2 + (np.asarray(eye) - np.asarray(tgt)) * k
        out[name] = ((tuple(eye), tuple(tgt), fov), (tuple(e2), tuple(t2), fov))
    return out


def sheet(out, ids, views=('front', 'q34', 'face', 'hand'), cols=6, size=(170, 205)):
    import cv2
    import cleanup as C
    import vocab_v4 as V
    import wordsigns as WS
    from render import render, label, sheet as grid, Mesh
    from rig import load_glb, Rig
    prof, b = setup()
    og, ob = load_glb(REVIEW)
    rig_o, mesh_o = Rig(og, ob), Mesh(og, ob)
    names_o = {a['name'] for a in og['animations']}
    cam = cams(prof)
    rows = []
    for w in ids:
        anim = WS.SIGNS[w][0]
        t, Q, W, info = b.finished(w)
        lead, tail = info['blendInS'], t[-1] - info['blendOutS']
        fr = np.linspace(lead * 0.8, tail, cols)
        o = original_clip(og, ob, rig_o, anim) if anim in names_o else None
        for view in views:
            for tag in ('orig', NAME):
                cells = []
                for tt in fr:
                    if tag == 'orig':
                        if o is None:
                            cells.append(label(np.zeros((size[1], size[0], 3), np.uint8), 'no Original clip'))
                            continue
                        to, Qo, Wo = o
                        kk = int(np.clip(np.searchsorted(to, tt * to[-1] / t[-1]), 0, len(to) - 1))
                        rig, mesh, QQ, WW, names = rig_o, mesh_o, Qo, Wo, mesh_o.target_names
                    else:
                        kk = int(np.clip(np.searchsorted(t, tt), 0, len(t) - 1))
                        rig, mesh, QQ, WW, names = b.rig, b.mesh, Q, W, b.mesh.target_names
                    pose = {bn: q[kk] for bn, q in QQ.items()}
                    morph = None if WW is None else {n: float(WW[kk, i]) for i, n in enumerate(names)
                                                     if i < WW.shape[1] and WW[kk, i] > 0.01}
                    v = mesh.skin(rig, pose, morph)
                    if view == 'hand':
                        _, wp = C.fk(rig, {bn: q[kk:kk + 1] for bn, q in QQ.items()}, 1, ['RightHandMiddle1'])
                        c = V.hand_view(wp['RightHandMiddle1'][0])
                        if tag != 'orig':
                            eye, tgt, fov = c
                            c = (tuple(np.asarray(tgt) + (np.asarray(eye) - np.asarray(tgt)) * prof.scale['hand'] * 1.15), tgt, fov)
                    else:
                        c = cam[view][0 if tag == 'orig' else 1]
                    cells.append(label(render(mesh, v, c, size=size), f'{tag} {w[:9]} {view} {tt:.1f}'))
                rows.append(grid(cells, cols))
        print(w, 'sheet rows done', flush=True)
    cv2.imwrite(out, np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 82])
    print('wrote', out)


def rotsheet(out, anims, views=('front', 'q34', 'face'), cols=6, size=(170, 205)):
    """Side-by-side sheet of rotation clips: the Original's shipped clip and the retargeted one (pilot.py rot)."""
    import cv2
    from render import render, label, sheet as grid, Mesh
    from rig import load_glb, Rig
    prof, b = setup()
    og, ob = load_glb(REVIEW)
    rig_o, mesh_o = Rig(og, ob), Mesh(og, ob)
    cam = cams(prof)
    rows = []
    for anim in anims:
        z = np.load(os.path.join(WORK, f'{anim}-rot.npz'))
        names = json.loads(str(z['names']))
        t, Q = z['t'], {n: z['Q'][:, i] for i, n in enumerate(names)}
        to, Qo, _ = original_clip(og, ob, rig_o, anim)
        for view in views:
            for tag in ('orig', NAME):
                cells = []
                for u in np.linspace(0.15, 0.85, cols):
                    if tag == 'orig':
                        kk = int(u * (len(to) - 1))
                        v = mesh_o.skin(rig_o, {bn: q[kk] for bn, q in Qo.items()})
                        c, mesh = cam[view][0], mesh_o
                    else:
                        kk = int(u * (len(t) - 1))
                        v = b.mesh.skin(b.rig, {bn: q[kk] for bn, q in Q.items()})
                        c, mesh = cam[view][1], b.mesh
                    cells.append(label(render(mesh, v, c, size=size), f'{tag} {anim[5:13]} {view}'))
                rows.append(grid(cells, cols))
    cv2.imwrite(out, np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 82])
    print('wrote', out)


def warp_paths(prof, rig_o, Qo, rig, Q):
    """Copied rotations put the hands where the Original's arm lengths put them (DRINK: the cup hand stops in front
    of the shoulder instead of at the mouth). Re-aim each arm: the Original's palm point (HandMiddle1) path goes
    through the body warp, the hand keeps its world orientation, the elbow follows the warped Original elbow."""
    import cleanup as C
    n = len(next(iter(Q.values())))
    Q = dict(Q)
    for side in ('Right', 'Left'):
        h, m, f = f'{side}Hand', f'{side}HandMiddle1', f'{side}ForeArm'
        wr_o, wp_o = C.fk(rig_o, Qo, n, [m, f])
        palm = prof.warp(wp_o[m])
        elbow = prof.warp(wp_o[f])
        off = wr_o[h].apply(rig.base_t[rig.index[m]])
        Q.update(C.arm_ik(rig, Q, side, palm - off, wr_o[h], elbow))
    return Q


def rot(anims, mode='warp'):
    """Rotation-only clips: local rotations copied as they are (same bone axes and rest rotations); mode 'warp'
    then re-aims the arms to the warped hand paths (warp_paths); then the captured-clip finishing
    (cleanup.clean_clip's passes) on the new body, then the metric part of the gate."""
    import cleanup as C
    import vocab_v4 as V
    from rig import load_glb, Rig
    prof, b = setup()
    og, ob = load_glb(REVIEW)
    rig_o = Rig(og, ob)
    res = {}
    for anim in anims:
        times, Q, W = C.sample(og, ob, rig_o, anim)
        Qo_full = dict(Q)
        Q = {k: v for k, v in Q.items() if k in b.rig.index}
        rig, mesh = b.rig, b.mesh
        if mode == 'warp':
            Q = warp_paths(prof, rig_o, Qo_full, rig, Q)
        C.use_torso(rig, mesh)
        Q2 = C.smooth_pose(rig, Q)
        t, Q3, W3, info = C.retime(rig, times, Q2, W)
        Q3, info['pushedOutMm'] = C.resolve_body(rig, Q3, mesh)
        Q3, info['handsApartMm'] = C.resolve_hands(rig, Q3)
        Q3, again = C.resolve_body(rig, Q3, mesh)
        info['pushedOutMm'] = {s: max(info['pushedOutMm'][s], again[s]) for s in again}
        Q3, info['armClearMm'] = C.clear_arms(rig, Q3)
        for side in ('Right', 'Left'):
            Q3[f'{side}Hand'], Q3[f'{side}ForeArm'] = C.wrist_limits(Q3[f'{side}Hand'], Q3[f'{side}ForeArm'], rig, side)
        Q3 = C.final_smooth(Q3)
        m = V.metrics(rig, t, Q3)
        eh, low = V.elbow_height(rig, t, Q3)
        ce, cf = V.arm_gate(b, t, Q3)
        body_in = max(float(np.linalg.norm(C.body_penetration(rig, Q3, len(t), s, mesh), axis=1).max())
                      for s in ('Right', 'Left')) * 1000
        vals = dict(m, elbow_high_m=eh, arm_elbow_m=round(ce, 3), arm_forearm_m=round(cf, 3),
                    push_mm=max(info['pushedOutMm'].values()), body_in_mm=round(body_in, 1),
                    audit_pen_mm=round(V.audit_penetration(rig, Q3, len(t)) * 1000, 1), duration_s=float(t[-1]))
        # the same metrics on the Original's shipped clip, for comparison
        to, Qo, _ = C.sample(og, ob, rig_o, anim)
        mo = V.metrics(rig_o, to, Qo)
        res[anim] = {'mode': mode, 'new': vals, 'originalShipped': mo}
        print(anim, 'new', vals, '| original', mo, flush=True)
        np.savez_compressed(os.path.join(WORK, f'{anim}-rot{"" if mode == "warp" else "-copy"}.npz'), t=t, Q=np.stack([Q3[k] for k in sorted(Q3)], 1),
                            names=json.dumps(sorted(Q3)))
    json.dump(res, open(os.path.join(WORK, f'rot-{mode}.json'), 'w'), indent=1, default=float)


def glb(out_dir, ids):
    """The signer GLB + the pilot clips (rest base kept), for the audit tool's model-viewer checks."""
    from export import Appender
    import wordsigns as WS
    prof, b = setup()
    app = Appender(prof.g, prof.b)
    mesh_node = b.rig.index['Wolf3D_Avatar']
    entries = []
    for w in ids:
        t, Q, W, info = b.finished(w)
        frames = [(float(t[k]), {bn: q[k] for bn, q in Q.items()}) for k in range(len(t))]
        weights = None if W is None else [(float(t[k]), W[k]) for k in range(len(t))]
        name = WS.SIGNS[w][0]
        app.add_clip(b.rig, name, frames, weights, mesh_node if weights is not None else None)
        entries.append({'id': w, 'animationName': name, 'durationMs': int(round(float(t[-1]) * 1000))})
    os.makedirs(out_dir, exist_ok=True)
    data = app.glb()
    path = os.path.join(out_dir, f'signer-{NAME}-pilot.glb')
    open(path, 'wb').write(data)
    json.dump({'signer': NAME, 'clips': entries}, open(path[:-4] + '.json', 'w'), indent=1)
    print(path, f'{len(data) / 2 ** 20:.1f} MB', len(entries), 'clips')


if __name__ == '__main__':
    cmd = sys.argv[1]
    rest = [a for a in sys.argv[2:] if not a.startswith('--')]
    if cmd == 'gate':
        gate_all(rest or PILOT)
    elif cmd == 'sheet':
        views = next((a.split('=', 1)[1].split(',') for a in sys.argv if a.startswith('--views=')), None)
        sheet(rest[0], rest[1:] or PILOT, **({'views': views} if views else {}))
    elif cmd == 'rot':
        rot(rest or ROT, 'copy' if '--copy' in sys.argv else 'warp')
    elif cmd == 'rotsheet':
        rotsheet(rest[0], rest[1:] or ROT)
    elif cmd == 'glb':
        glb(rest[0], rest[1:] or PILOT)
    elif cmd == 'info':
        prof, _ = setup()
        print(json.dumps(prof.summary(), indent=1))

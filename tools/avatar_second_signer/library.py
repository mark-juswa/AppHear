"""Full transfer: every clip the Original plays, built for a second signer, through the same quality gate.

Run from the repository root:

    python -I tools/avatar_second_signer/library.py list                      live clips + how each is made
    python -I tools/avatar_second_signer/library.py build authored|rotation|derived   build + gate (resumable)
    python -I tools/avatar_second_signer/library.py glb <out dir>             signer GLB + manifest (gate passes only)

Live clips = the Original's catalog in the build under review (ORIGINAL_REVIEW_GLB + .json): A-Z and WH (v2),
v3 fixes, v4 words, the v1 clips no fix replaced, idle. Two ways to make them on the new body:
- authored (keys in signs_*.py, incl. every v3 'authored' fix): re-solved on the new body (signer_profile) and
  gated exactly like the vocabulary build (face_decision is required for v4 signs only, as on the Original);
- rotation (cleaned captures, older words, letters): the Original's shipped clip, local rotations copied, hand paths
  re-aimed through the body warp (pilot.warp_paths), the captured-clip finishing, the gate's metric checks. A check
  the Original's own approved clip already exceeds may reach the Original's value (+10 %), not more.
A clip that fails is left out of the signer's manifest: the app fingerspells it with the same signer.
The Original, its GLB and its sign files are only read.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'avatar_signs_v2'))
sys.path.insert(0, HERE)
import pilot  # noqa: E402  (GLB / NAME / WORK / REVIEW and the shared helpers)

OW = 'android/app/src/aslOriginalWords/assets/asl_animations/original_words_v1/'
APPROVED_JSON = os.environ.get('ORIGINAL_APPROVED_JSON',
                               'I:/AppHear-AvatarVocabV4/approved-p3/fingerspelling-avatar-v2.json')
LIB = os.path.join(pilot.WORK, 'lib')
ROT_CHECKS = ('bend_deg', 'flip_deg', 'twist_deg', 'shake_mm', 'elbow_high_m', 'push_mm', 'body_in_mm',
              'audit_pen_body_mm', 'arm_elbow_m', 'arm_forearm_m', 'wrist_low_m')
LOWER_IS_BAD = ('arm_elbow_m', 'arm_forearm_m', 'wrist_low_m')
# Accepted misses, each with its reason (like vocab_v4.GATE_EXCEPTIONS). The alphabet must be complete for a signer.
EXCEPTIONS = {
    'rb_m': {
        'SIGN_LETTER_P_V2': {'bend_deg': 'P points down; 55.4 deg on this body, 0.4 over the 55 deg limit (Original 49)'},
    },
}


def live_clips():
    import vocab_v4  # noqa: F401  registers every sign
    import wordsigns as WS
    by_anim = {a: w for w, (a, _) in WS.SIGNS.items()}
    man = json.load(open(pilot.REVIEW[:-4] + '.json', encoding='utf-8'))
    approved = json.load(open(APPROVED_JSON, encoding='utf-8'))
    approved_v4 = {w['animationName'] for w in approved['wordsV4']}
    res = json.load(open(OW + 'resident-avatar.json', encoding='utf-8'))
    sp = json.load(open(OW + 'fingerspelling-avatar.json', encoding='utf-8'))
    out = {}

    def put(anim, group, source=None, pending=False, pregate=False):
        src = source or anim
        word = by_anim.get(src)
        out[anim] = {'anim': anim, 'group': group, 'kind': 'authored' if word else 'rotation', 'word': word,
                     'pending': pending, 'pregate': pregate}
    for l in man['letters']:
        put(l['animationName'], 'letter')
    for w in man['words']:
        put(w['animationName'], 'wh')
    fixed = set()
    for f in man['fixesV3']:
        fixed.add(f['fallbackAnimationName'])
        put(f['animationName'], 'v3', f['fallbackAnimationName'] if f['method'] == 'authored' else f['animationName'])
    for w in man['wordsV4']:
        if 'questionOf' in w:   # phase 5b: the signer's own clip of the base sign + question brows (derived)
            out[w['animationName']] = {'anim': w['animationName'], 'group': 'v4q', 'kind': 'derived', 'word': None,
                                       'pending': w['animationName'] not in approved_v4, 'pregate': False,
                                       'base': w['derived']['derivedFrom']}
            continue
        # phase-1 signs approved before the gate existed carry no gate values: judged like the older signs
        put(w['animationName'], 'v4', pending=w['animationName'] not in approved_v4, pregate='gate' not in w)
    v2w = {w['fallbackAnimationName'] for w in man['words']}
    for m in res['animations']:
        if m['animationName'] not in fixed and m['animationName'] not in v2w:
            put(m['animationName'], 'v1')
    for w in sp.get('wordAdditions', []):
        if w['animationName'] not in fixed:
            put(w['animationName'], 'v1')
    return list(out.values())


def _read(name):
    path = os.path.join(LIB, name)
    if not os.path.exists(path):
        return []
    return [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]


def _done():
    """Authored results (results.jsonl) + rotation results (results-rotation.jsonl; rotation lines in
    results.jsonl are from a superseded run and are ignored)."""
    out = {r['anim']: r for r in _read('results.jsonl') if r['kind'] in ('authored', 'derived')}
    out.update({r['anim']: r for r in _read('results-rotation.jsonl')})
    return out


def _record(r):
    name = 'results.jsonl' if r['kind'] in ('authored', 'derived') else 'results-rotation.jsonl'
    with open(os.path.join(LIB, name), 'a', encoding='utf-8') as f:
        f.write(json.dumps(r, default=float) + '\n')


def _save(anim, t, Q, W):
    names = sorted(Q)
    np.savez_compressed(os.path.join(LIB, f'{anim}.npz'), t=t, Q=np.stack([Q[k] for k in names], 1),
                        names=json.dumps(names), W=W if W is not None else np.zeros(0))


def _gate_once(prof, b, c):
    import vocab_v4 as V
    fails, vals = V.gate(b, c['word'])
    t, Q, W, info = b.finished(c['word'])
    vals['audit_pen_body_mm'] = round(pilot.audit_pen_body(b.rig, Q, len(t), prof.audit_k['torso'],
                                                           prof.audit_k['head']) * 1000, 1)
    fails = [f for f in fails if f[0] != 'audit_pen_mm' and (f[0] != 'face_decision' or c['group'] == 'v4')]
    if vals['audit_pen_body_mm'] > V.GATE['audit_pen_mm']:
        fails.append(('audit_pen_body_mm', vals['audit_pen_body_mm'], V.GATE['audit_pen_mm']))
    return fails, vals, (t, Q, W)


def _touching(word):
    import wordsigns as WS
    S = WS.SIGNS[word][1]()
    return any(k[1] is not None and k[2] is not None and
               np.linalg.norm(np.asarray(k[1].at) - np.asarray(k[2].at)) < 0.08 for k in S.keys)


def build_authored(prof, b, clips):
    """Gate per sign. Signs whose hands touch are built twice (touching hands warped as a pair / each hand on its
    own) and the better clip is kept: the one that passes, else fewer failed checks, else the smaller hand-contact
    miss."""
    done = _done()
    for c in clips:
        if c['anim'] in done:
            continue
        t0 = time.time()
        try:
            modes = (True, False) if _touching(c['word']) else (True,)
            tries = []
            for mode in modes:
                prof.pair = mode
                fails, vals, clip = _gate_once(prof, b, c)
                tries.append((len(fails), vals.get('hand_contact_mm', 0), mode, fails, vals, clip))
            tries.sort(key=lambda x: (x[0], x[1]))
            _, _, mode, fails, vals, (t, Q, W) = tries[0]
            prof.pair = True
        except Exception as e:  # noqa: BLE001  report and go on
            prof.pair = True
            _record(dict(c, ok=False, fails=[['error', repr(e)]]))
            print(c['anim'], 'ERROR', repr(e), flush=True)
            continue
        _save(c['anim'], t, Q, W)
        _record(dict(c, ok=not fails, fails=[list(map(str, f)) for f in fails], values=vals, pairWarp=mode,
                     durationMs=int(round(float(t[-1]) * 1000)), sec=round(time.time() - t0, 1)))
        print(c['anim'], 'PASS' if not fails else f'FAIL {fails}', f'pair={mode}', f'{time.time() - t0:.0f}s', flush=True)


class _Body:
    def __init__(self, rig, mesh):
        self.rig, self.mesh = rig, mesh


def rot_values(V, C, body, t, Q, k_torso, k_head, window=None):
    rig, mesh = body.rig, body.mesh
    m = V.metrics(rig, t, Q)
    eh, _ = V.elbow_height(rig, t, Q)
    ce, cf = V.arm_gate(body, t, Q)
    body_in = max(float(np.linalg.norm(C.body_penetration(rig, Q, len(t), s, mesh), axis=1).max())
                  for s in ('Right', 'Left')) * 1000
    _, wp = C.fk(rig, Q, len(t), ['RightHand', 'LeftHand'])
    _, rest = C.fk(rig, {bn: np.tile(rig.base_r[rig.index[bn]], (1, 1)) for bn in rig.names}, 1,
                   ['RightHand', 'LeftHand'])
    mid = np.ones(len(t), bool) if window is None else (t >= window[0]) & (t <= window[1])
    near = 0.08 if window is not None else 0.15   # no window (the Original's shipped clip): leave the rest rise out
    moving = [h for h in ('RightHand', 'LeftHand') if np.linalg.norm(wp[h][mid] - rest[h][0], axis=1).max() > near]
    low = min([float(wp[h][mid, 1][np.linalg.norm(wp[h][mid] - rest[h][0], axis=1) > near].min()) for h in moving],
              default=9.0)
    return {'bend_deg': m['bend'], 'flip_deg': m['flip'], 'twist_deg': m['twist'], 'shake_mm': m['shake'],
            'elbow_high_m': eh, 'arm_elbow_m': round(ce, 3), 'arm_forearm_m': round(cf, 3),
            'body_in_mm': round(body_in, 1), 'wrist_low_m': round(low, 3),
            'audit_pen_body_mm': round(pilot.audit_pen_body(rig, Q, len(t), k_torso, k_head) * 1000, 1)}


def build_rotation(prof, b, clips):
    import cleanup as C
    import vocab_v4 as V
    from render import Mesh
    from rig import load_glb, Rig
    og, ob = load_glb(pilot.REVIEW)
    rig_o, mesh_o = Rig(og, ob), Mesh(og, ob)
    body_o = _Body(rig_o, mesh_o)
    names_o, names_n = mesh_o.target_names, b.mesh.target_names
    k0 = float(np.linalg.norm(np.asarray(rig_o.world({})[1][rig_o.index['RightArm']]) -
                              np.asarray(rig_o.world({})[1][rig_o.index['LeftArm']]))) / 0.262
    done = _done()
    for c in clips:
        if c['anim'] in done:
            continue
        t0 = time.time()
        try:
            times, Qo, Wo = C.sample(og, ob, rig_o, c['anim'])
            Q = {k: v for k, v in Qo.items() if k in b.rig.index}
            rig, mesh = b.rig, b.mesh
            C.use_torso(rig, mesh)
            Q = pilot.warp_paths(prof, rig_o, Qo, rig, Q)
            Q2 = C.smooth_pose(rig, Q)
            t, Q3, W3, info = C.retime(rig, times, Q2, Wo)
            Q3, push = C.resolve_body(rig, Q3, mesh)
            Q3, _ = C.resolve_hands(rig, Q3)
            Q3, again = C.resolve_body(rig, Q3, mesh)
            Q3, _ = C.clear_arms(rig, Q3)
            for side in ('Right', 'Left'):
                Q3[f'{side}Hand'], Q3[f'{side}ForeArm'] = C.wrist_limits(Q3[f'{side}Hand'], Q3[f'{side}ForeArm'], rig, side)
            Q3 = C.final_smooth(Q3)
            W = None
            if W3 is not None:
                W = np.zeros((len(t), len(names_n)))
                for j, n in enumerate(names_o):
                    if n in names_n and j < W3.shape[1]:
                        W[:, names_n.index(n)] = W3[:, j]
            win = (info.get('blendInS', 0.0), float(t[-1]) - info.get('blendOutS', 0.0))
            vals = rot_values(V, C, b, t, Q3, prof.audit_k['torso'], prof.audit_k['head'], win)
            vals['push_mm'] = max(max(push.values()), max(again.values()))
            C.use_torso(rig_o, mesh_o)
            orig = rot_values(V, C, body_o, times, Qo, k0, k0)
            C.use_torso(rig, mesh)
        except Exception as e:  # noqa: BLE001
            _record(dict(c, ok=False, fails=[['error', repr(e)]]))
            print(c['anim'], 'ERROR', repr(e), flush=True)
            continue
        fails = []
        for k in ROT_CHECKS:
            lim = V.GATE.get(k, V.GATE.get('audit_pen_mm') if k == 'audit_pen_body_mm' else None)
            if lim is None:
                continue
            v, o = vals[k], orig.get(k)
            if k in LOWER_IS_BAD:
                allowed = min(lim, o * 0.9) if o is not None and o < lim else lim
                if v < allowed:
                    fails.append((k, v, round(allowed, 3)))
            else:
                allowed = max(lim, o * 1.1) if o is not None and o > lim else lim
                if v > allowed:
                    fails.append((k, v, round(allowed, 3)))
        _save(c['anim'], t, Q3, W)
        _record(dict(c, ok=not fails, fails=[list(map(str, f)) for f in fails], values=vals, original=orig,
                     durationMs=int(round(float(t[-1]) * 1000)), sec=round(time.time() - t0, 1)))
        print(c['anim'], 'PASS' if not fails else f'FAIL {fails}', f'{time.time() - t0:.0f}s', flush=True)


def face_gain(b, names):
    """{morph: Original movement / this signer's movement} for the given face shapes, measured on the rest pose (largest
    vertex displacement at weight 1). Rocketbox M's brows move 5-10 mm where the Original's move 13-15 mm: the same
    weights gave a weaker question face (2026-11-29). Gains are clamped to 1-3."""
    from render import Mesh
    from rig import Rig, load_glb
    og, ob = load_glb(pilot.REVIEW)
    rig_o, mesh_o = Rig(og, ob), Mesh(og, ob)
    out = {}
    for n in names:
        if n not in mesh_o.target_names or n not in b.mesh.target_names:
            continue
        mo = float(np.linalg.norm(mesh_o.skin(rig_o, {}, {n: 1.0}) - mesh_o.skin(rig_o, {}, None), axis=1).max())
        ms = float(np.linalg.norm(b.mesh.skin(b.rig, {}, {n: 1.0}) - b.mesh.skin(b.rig, {}, None), axis=1).max())
        out[n] = float(np.clip(mo / max(ms, 1e-6), 1.0, 3.0))
    return out


def build_derived(prof, b, clips):
    """Phase 5b question copies: this signer's own clip of the base sign (as shipped in its GLB, so it must have
    passed) + the yes/no-question head lean and brows (signs_v4_q.question_pose, the Original's code). Refused when
    the base is not shipped for this signer or the lean takes a hand deeper into the body than the base clip."""
    import cleanup as C
    import vocab_v4 as V
    import signs_v4_q as VQ
    done = _done()
    orig = {r['anim']: r['values'] for r in _read('original-gate.jsonl')}
    rig, mesh = b.rig, b.mesh
    import nmm
    gain = face_gain(b, list(nmm.MARKERS[VQ.YN]['face']))
    print('face gain', {k: round(v, 2) for k, v in gain.items()}, flush=True)
    C.use_torso(rig, mesh)

    def depth(Q, n):
        mesh_in = max(float(np.linalg.norm(C.body_penetration(rig, Q, n, s, mesh), axis=1).max()) for s in ('Right', 'Left'))
        return max(mesh_in, pilot.audit_pen_body(rig, Q, n, prof.audit_k['torso'], prof.audit_k['head'])) * 1000
    for c in clips:
        if c['anim'] in done:
            continue
        r = done.get(c['base'])
        ok, fails = verdict(r, orig) if r else (False, [['missing', 'base not built']])
        if not ok:
            _record(dict(c, ok=False, fails=[['base', c['base'], 'not shipped for this signer']]))
            print(c['anim'], 'REFUSED: base not shipped', flush=True)
            continue
        z = np.load(os.path.join(LIB, f"{c['base']}.npz"))
        names = json.loads(str(z['names']))
        t = z['t']
        Q = {n: z['Q'][:, i] for i, n in enumerate(names)}
        W = z['W'] if z['W'].size else None
        Q2, W2, span = VQ.question_pose(rig, t, Q, W, mesh.target_names, gain)
        before, after = round(depth(Q, len(t)), 1), round(depth(Q2, len(t)), 1)
        fails = [] if after <= max(before + 3, V.GATE['body_in_mm']) else [['body_in_mm', after, f'base {before} + 3']]
        _save(c['anim'], t, Q2, W2)
        _record(dict(c, ok=not fails, fails=fails, values={'bodyInMm': [before, after]}, faceGain=gain,
                     durationMs=int(round(float(t[-1]) * 1000))))
        print(c['anim'], 'PASS' if not fails else f'FAIL {fails}', flush=True)


def build(kind):
    os.makedirs(LIB, exist_ok=True)
    prof, b = pilot.setup()
    clips = [c for c in live_clips() if c['kind'] == kind and c['anim'] != 'SIGN_RELAXED_NEUTRAL']
    print(kind, len(clips), 'clips', flush=True)
    {'authored': build_authored, 'rotation': build_rotation, 'derived': build_derived}[kind](prof, b, clips)


def original_gate():
    """The Original's own gate values for the authored pre-gate signs (v3 / wh), in an isolated cache (the vocabulary
    session's folders are never written). Run in its own process: no signer profile."""
    import vocab_v4 as V
    os.makedirs(LIB, exist_ok=True)
    have = {r['anim'] for r in _read('original-gate.jsonl')}
    b = V.V4Builder()
    for c in live_clips():
        if c['kind'] != 'authored' or (c['group'] == 'v4' and not c['pregate']) or c['anim'] in have:
            continue
        try:
            fails, vals = V.gate(b, c['word'])
        except Exception as e:  # noqa: BLE001
            vals = {'error': repr(e)}
        with open(os.path.join(LIB, 'original-gate.jsonl'), 'a', encoding='utf-8') as f:
            f.write(json.dumps({'anim': c['anim'], 'values': vals}, default=float) + '\n')
        print(c['anim'], 'done', flush=True)


def verdict(r, orig, warp_y=lambda y: y):
    """(ok, fails) of a built clip. v4: the gate as built. Older approved signs: a check the Original's own clip
    already misses may reach the Original's value (+10 %), not more (the vocabulary build froze them the same way)."""
    exc = EXCEPTIONS.get(pilot.NAME, {}).get(r['anim'], {})
    if (r['group'] == 'v4' and not r.get('pregate')) or not r.get('values'):
        out = [f for f in r['fails'] if f[0] not in exc]
        return not out, out
    o = r.get('original') or orig.get(r['anim'], {})
    out = []
    for k, v, lim in r['fails']:
        if k in exc:
            continue
        if k in ('error', 'missing'):
            out.append([k, v, lim])
            continue
        ov = o.get(k) if k != 'audit_pen_body_mm' else o.get('audit_pen_mm')
        if k == 'wrist_low_m' and isinstance(ov, (int, float)):
            ov = warp_y(ov)   # a height on her body -> the same place on this body
        try:
            v = float(v)
        except (TypeError, ValueError):
            out.append([k, v, lim])
            continue
        if ov is None or isinstance(ov, str):
            out.append([k, v, lim])
        elif k == 'wrist_low_m' and v >= ov - 0.03:      # heights: 3 cm, not 10 %
            continue
        elif k in LOWER_IS_BAD and k != 'wrist_low_m' and v >= ov - 0.1 * abs(ov) - 0.005:
            continue
        elif k not in LOWER_IS_BAD and v <= ov * 1.1 + 0.5:
            continue
        else:
            out.append([k, v, f'Original {ov}'])
    return not out, out


def reduce_keys(t, q, tol_deg=0.25):
    """Indices of the keys to keep so that slerp between kept keys stays within tol_deg of every frame
    (Douglas-Peucker on the rotation track)."""
    from rig import qslerp
    q = np.array(q, float)
    for k in range(1, len(q)):
        if np.dot(q[k], q[k - 1]) < 0:
            q[k] = -q[k]
    keep = {0, len(q) - 1}
    stack = [(0, len(q) - 1)]
    tol = np.radians(tol_deg)
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        worst, wi = 0.0, None
        for i in range(a + 1, b):
            u = (t[i] - t[a]) / max(t[b] - t[a], 1e-9)
            p = qslerp(q[a], q[b], u)
            ang = 2 * np.arccos(min(1.0, abs(float(np.dot(p / np.linalg.norm(p), q[i])))))
            if ang > worst:
                worst, wi = ang, i
        if worst > tol:
            keep.add(wi)
            stack += [(a, wi), (wi, b)]
    return sorted(keep), q


def add_compact(app, rig, name, t, Q, W=None, mesh_node=None):
    """Appender.add_clip without the constant translation / scale channels (no signer clip animates them) and with
    rotation keys thinned per bone (reduce_keys). Every bone keeps a rotation channel, so switching clips never lets
    model-viewer fall back to the node rest pose."""
    from rig import qnorm
    t = np.asarray(t, float)
    end = float(t[-1])
    channels, samplers = [], []

    def add(node, path, tt, values, kind):
        samplers.append({'input': app.times(tt), 'output': app.accessor(values, kind), 'interpolation': 'LINEAR'})
        channels.append({'sampler': len(samplers) - 1, 'target': {'node': node, 'path': path}})
    for i, bn in enumerate(rig.names):
        if bn in ('Armature', 'Wolf3D_Avatar'):
            continue
        q = Q[bn] if bn in Q else np.tile(rig.base_r[i], (len(t), 1))
        q = np.array([qnorm(x) for x in q])
        if np.allclose(q, q[0], atol=1e-6):
            add(i, 'rotation', [0.0, end], np.stack([q[0], q[0]]), 'VEC4')
            continue
        idx, q2 = reduce_keys(t, q)
        add(i, 'rotation', t[idx], q2[idx], 'VEC4')
    if W is not None:
        add(mesh_node, 'weights', t, np.asarray(W).reshape(-1, 1), 'SCALAR')
    app.gltf['animations'].append({'name': name, 'channels': channels, 'samplers': samplers})


def glb(out_dir):
    """Signer GLB (convert.py output + every passing clip) and its manifest for the app."""
    import hashlib
    from export import Appender
    from rig import Rig, load_glb
    g, bn = load_glb(pilot.GLB)
    rig = Rig(g, bn)
    app = Appender(g, bn)
    mesh_node = rig.index['Wolf3D_Avatar']
    res = _done()
    orig = {r['anim']: r['values'] for r in _read('original-gate.jsonl')}
    import signer_profile as SP
    prof = SP.Profile(pilot.GLB, pilot.NAME, pilot.WORK)
    warp_y = lambda y: float(prof.P([-0.10, y, 0.30])[1])  # noqa: E731
    clips, refused = [], []
    for c in live_clips():
        r = res.get(c['anim'])
        if c['anim'] == 'SIGN_RELAXED_NEUTRAL':
            clips.append({'animationName': c['anim'], 'durationMs': 1000, 'method': 'neutral', 'group': 'idle'})
            continue
        ok, fails = verdict(r, orig, warp_y) if r else (False, [['missing', 'not built']])
        if not ok:
            refused.append({'animationName': c['anim'], 'group': c['group'], 'fails': fails})
            continue
        exc = EXCEPTIONS.get(pilot.NAME, {}).get(c['anim'])
        z = np.load(os.path.join(LIB, f"{c['anim']}.npz"))
        names = json.loads(str(z['names']))
        t = z['t']
        Q = {n: z['Q'][:, i] for i, n in enumerate(names)}
        W = z['W'] if z['W'].size else None
        add_compact(app, rig, c['anim'], t, Q, W, mesh_node if W is not None else None)
        clips.append({'animationName': c['anim'], 'durationMs': int(round(float(t[-1]) * 1000)),
                      'method': c['kind'], 'group': c['group'], 'pendingReview': c['pending'],
                      **({'gateExceptions': exc} if exc else {})})
    clips.append({'animationName': 'SIGN_RELAXED_NEUTRAL', 'durationMs': 1000, 'method': 'neutral', 'group': 'idle'})
    data = app.glb()
    os.makedirs(out_dir, exist_ok=True)
    name = f'signer-{pilot.NAME}.glb'
    open(os.path.join(out_dir, name), 'wb').write(data)
    man = {'schemaVersion': 1, 'signer': pilot.NAME, 'asset': f'asl_animations/signers/{pilot.NAME}/{name}',
           'sha256': hashlib.sha256(data).hexdigest(),
           'originalBuildSha256': hashlib.sha256(open(pilot.REVIEW, 'rb').read()).hexdigest(),
           'status': 'UNREVIEWED_SECOND_SIGNER', 'clips': clips, 'refused': refused}
    json.dump(man, open(os.path.join(out_dir, f'signer-{pilot.NAME}.json'), 'w', encoding='utf-8'), indent=1)
    print(f'{out_dir}/{name}: {len(data) / 2 ** 20:.1f} MB, {len(clips)} clips, {len(refused)} refused')


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'list':
        import collections
        L = live_clips()
        print(len(L), collections.Counter((c['group'], c['kind']) for c in L))
    elif cmd == 'build':
        build(sys.argv[2])
    elif cmd == 'origgate':
        original_gate()
    elif cmd == 'glb':
        glb(sys.argv[2])

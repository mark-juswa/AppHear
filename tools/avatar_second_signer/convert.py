"""Rocketbox raw GLB (rb_export.py) -> signer GLB on the Original's skeleton conventions.

    python -I tools/avatar_second_signer/convert.py <rb_raw.glb> <out.glb> [--original=<approved base glb>]

Why: the toolkit (signkit, pose, cleanup, gate) reads hand and finger directions from bone axes (local +Y along the
bone, hand +Z out of the palm, fingers flex about local X) and limits wrists / fingers relative to the rest
rotations. So the new skeleton is built to mean the same thing on the new body:

1. Same 67 joint names and hierarchy as the Original (Mixamo names, 4 joints per finger, eyes, end joints).
   Positions come from the Rocketbox biped joints; fingertip / head-top / toe-end joints, which the biped lacks,
   are placed from the mesh the way they sit on the Original's mesh.
2. Every bone's axes are tied to anatomy the same way as on the Original: an anatomical frame A (Y = toward the
   child joint, X = a reference direction: body side, forward, the knuckle line or the palm normal) is measured on
   both bodies, D = A_orig^-1 * W_orig is the Original bone's offset from its anatomy, and the new bind rotation is
   A_new * D. Trunk, neck and head use the world frame (both stand upright in the rest pose).
3. Node rest rotations are copied from the Original (the bind pose stays in the inverse bind matrices). Rest-relative
   rules (wrist limits, finger fan, thumb limits) then behave exactly as on the Original, and the Original's neutral
   clip (SIGN_RELAXED_NEUTRAL) is copied unchanged: same local rotations = same posture on the new body.
4. Skin weights: biped bones -> their Mixamo joint; facial bones -> Head (the face moves by morph targets);
   eye bones -> the eye joints. Morph targets in the Original's order (extras: ARKit / visemes the Original lacks).

The output keeps the Original's node names 'Armature' (root) and 'Wolf3D_Avatar' (mesh) so the toolkit treats it
like the Original. Model data stays on I: (never in git).
"""
import json
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'avatar_signs_v2'))
from rig import Rig, load_glb, mat_to_q, qmat, read_accessor  # noqa: E402

ORIGINAL = 'I:/AppHear-AvatarVocabV4/approved-p3/fingerspelling-avatar-v2.glb'   # read only
NEUTRAL = 'SIGN_RELAXED_NEUTRAL'
FINGERS = ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')
# trunk, neck and head: joint-to-joint directions differ between a 3ds Max biped and Mixamo (spine joints sit at
# other depths), which tilted the whole upper body ~6 cm back; their rest orientation is copied in world space
TRUNK = ('Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'HeadTop_End', 'LeftEye', 'RightEye')

BIPED = {'Hips': 'Bip01 Pelvis', 'Spine': 'Bip01 Spine', 'Spine1': 'Bip01 Spine1', 'Spine2': 'Bip01 Spine2',
         'Neck': 'Bip01 Neck', 'Head': 'Bip01 Head', 'LeftEye': 'Bip01 LEye', 'RightEye': 'Bip01 REye'}
for _s, _b in (('Left', 'L'), ('Right', 'R')):
    BIPED.update({f'{_s}Shoulder': f'Bip01 {_b} Clavicle', f'{_s}Arm': f'Bip01 {_b} UpperArm',
                  f'{_s}ForeArm': f'Bip01 {_b} Forearm', f'{_s}Hand': f'Bip01 {_b} Hand',
                  f'{_s}UpLeg': f'Bip01 {_b} Thigh', f'{_s}Leg': f'Bip01 {_b} Calf', f'{_s}Foot': f'Bip01 {_b} Foot',
                  f'{_s}ToeBase': f'Bip01 {_b} Toe0'})
    for _i, _f in enumerate(FINGERS):
        for _j, _suf in ((1, ''), (2, '1'), (3, '2')):
            BIPED[f'{_s}Hand{_f}{_j}'] = f'Bip01 {_b} Finger{_i}{_suf}'


# ---------------------------------------------------------------- small helpers
def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def frame(primary, secondary):
    """Rotation matrix with Y = primary and X = secondary made orthogonal to it."""
    y = unit(primary)
    x = np.asarray(secondary, float) - np.dot(secondary, y) * y
    x = unit(x)
    return np.stack([x, y, np.cross(x, y)], 1)


def node_mats(gltf):
    nodes = gltf['nodes']
    parent = {c: i for i, n in enumerate(nodes) for c in n.get('children', [])}
    out = {}

    def m(i):
        if i in out:
            return out[i]
        n = nodes[i]
        t = np.eye(4)
        t[:3, :3] = qmat(n.get('rotation', [0, 0, 0, 1])) * np.asarray(n.get('scale', [1, 1, 1]))
        t[:3, 3] = n.get('translation', [0, 0, 0])
        out[i] = (m(parent[i]) if i in parent else np.eye(4)) @ t
        return out[i]
    for i in range(len(nodes)):
        m(i)
    return out


def children_of(names):
    """Anatomical primary direction: joint -> this child joint (None: keep the parent's direction)."""
    ch = {'Hips': 'Spine', 'Spine': 'Spine1', 'Spine1': 'Spine2', 'Spine2': 'Neck', 'Neck': 'Head',
          'Head': 'HeadTop_End'}
    for s in ('Left', 'Right'):
        ch.update({f'{s}Shoulder': f'{s}Arm', f'{s}Arm': f'{s}ForeArm', f'{s}ForeArm': f'{s}Hand',
                   f'{s}Hand': f'{s}HandMiddle1', f'{s}UpLeg': f'{s}Leg', f'{s}Leg': f'{s}Foot',
                   f'{s}Foot': f'{s}ToeBase', f'{s}ToeBase': f'{s}Toe_End'})
        for f in FINGERS:
            for j in (1, 2, 3):
                ch[f'{s}Hand{f}{j}'] = f'{s}Hand{f}{j + 1}'
    return ch


def anatomy(P, names, parent):
    """Anatomical frame (3x3, world) of every joint from joint positions P {name: (3,)}."""
    ch = children_of(names)
    side = unit(P['LeftArm'] - P['RightArm'])          # toward the signer's left (+X)
    fwd = unit(np.cross(side, [0, 1.0, 0]))             # facing (+Z)
    out = {}
    for n in names:
        s = 'Left' if n.startswith('Left') else 'Right' if n.startswith('Right') else None
        if n in TRUNK:   # both bodies stand upright in their rest pose: the world frame is the anatomy
            out[n] = np.eye(3)
            continue
        if n.endswith('Eye'):
            out[n] = frame(fwd, side)
            continue
        c = ch.get(n)
        if c is not None and c in P:
            prim = P[c] - P[n]
        else:   # end joint: continue the parent's direction
            prim = P[n] - P[parent[n]]
        if s and ('Hand' in n or n.endswith('ForeArm')):
            knuckles = P[f'{s}HandPinky1'] - P[f'{s}HandIndex1']
            if 'Thumb' in n:   # thumb: palm normal (the knuckle line runs along the thumb's own direction)
                hand_dir = P[f'{s}HandMiddle1'] - P[f'{s}Hand']
                sec = np.cross(hand_dir, knuckles) * (1 if s == 'Right' else -1)
            else:
                sec = knuckles
        elif s and (n.endswith('Shoulder') or n.endswith('Arm') or n.endswith('UpLeg') or n.endswith('Leg')):
            sec = fwd
        else:
            sec = side
        out[n] = frame(prim, sec)
    return out


# ---------------------------------------------------------------- the Original
def original_model(path):
    g, b = load_glb(path)
    rig = Rig(g, b, base_clip=None)
    joints = [g['nodes'][j]['name'] for j in g['skins'][0]['joints']]
    wr, wp = rig.world({})
    P = {n: np.asarray(wp[rig.index[n]]) for n in joints}
    W = {n: qmat(wr[rig.index[n]]) for n in joints}
    parent = {n: rig.names[rig.parent[rig.index[n]]] for n in joints if rig.index[n] in rig.parent}
    return g, b, rig, joints, P, W, parent


def mesh_world(g, b):
    """World-space bind vertices / skin of every primitive: v = sum_i w_i (JointWorld_i * IBM_i) v."""
    M = node_mats(g)
    skin = g['skins'][0]
    ibm = read_accessor(g, b, skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
    G = [M[j] @ ibm[k] for k, j in enumerate(skin['joints'])]
    spread = max(np.abs(x - G[0]).max() for x in G)
    assert spread < 1e-4, f'bind pose is not one rigid transform ({spread})'
    prims = []
    for p in g['meshes'][0]['primitives']:
        a = p['attributes']
        pos = read_accessor(g, b, a['POSITION'])
        prims.append(dict(prim=p, pos=(G[0][:3, :3] @ pos.T).T + G[0][:3, 3],
                          nrm=read_accessor(g, b, a['NORMAL']) @ G[0][:3, :3].T,
                          uv=read_accessor(g, b, a['TEXCOORD_0']),
                          joints=read_accessor(g, b, a['JOINTS_0']).astype(int),
                          weights=read_accessor(g, b, a['WEIGHTS_0']),
                          idx=read_accessor(g, b, p['indices']).astype(np.uint32)[:, 0],
                          targets=[{k: read_accessor(g, b, v) @ G[0][:3, :3].T for k, v in t.items()}
                                   for t in p.get('targets', [])]))
    return prims, M


def dominant_points(prims, joint_ids):
    """Vertices whose strongest weight is one of joint_ids (skin joint indices)."""
    pts = []
    for p in prims:
        top = p['joints'][np.arange(len(p['joints'])), np.argmax(p['weights'], 1)]
        pts.append(p['pos'][np.isin(top, joint_ids)])
    return np.concatenate(pts)


# ---------------------------------------------------------------- conversion
def convert(raw_path, out_path, original_path=ORIGINAL):
    og, ob, orig_rig, joints, Po, Wo, parent = original_model(original_path)
    g, b = load_glb(raw_path)
    prims, M = mesh_world(g, b)
    rb_joint_names = [g['nodes'][j]['name'] for j in g['skins'][0]['joints']]
    rb_index = {n: k for k, n in enumerate(rb_joint_names)}
    rbP = {n: M[j][:3, 3] for n, j in zip(rb_joint_names, g['skins'][0]['joints'])}

    # 1. joint positions on the new body
    Pn = {n: np.array(rbP[BIPED[n]]) for n in joints if n in BIPED}
    o_mesh_g, o_mesh_b = og, ob
    o_prims, _ = mesh_world(o_mesh_g, o_mesh_b)
    o_index = {n: k for k, n in enumerate(joints)}
    report = {}
    for s in ('Left', 'Right'):
        for f in FINGERS:   # fingertip: past the last joint by the Original's tip-to-skin offset, scaled
            j3o, j4o = Po[f'{s}Hand{f}3'], Po[f'{s}Hand{f}4']
            d_o = unit(j4o - j3o)
            pts_o = dominant_points(o_prims, [o_index[f'{s}Hand{f}3']])
            reach_o = float(((pts_o - j3o) @ d_o).max())
            frac = float(np.linalg.norm(j4o - j3o)) / reach_o
            j2n, j3n = Pn[f'{s}Hand{f}2'], Pn[f'{s}Hand{f}3']
            d_n = unit(j3n - j2n)
            pts_n = dominant_points(prims, [rb_index[BIPED[f'{s}Hand{f}3']]])
            reach_n = float(((pts_n - j3n) @ d_n).max())
            Pn[f'{s}Hand{f}4'] = j3n + d_n * reach_n * frac
            report[f'{s}{f}4'] = (round(reach_o * 1000, 1), round(reach_n * 1000, 1), round(frac, 3))
        # toe end: same share of the toe's reach along the foot's forward direction
        to, eo = Po[f'{s}ToeBase'], Po[f'{s}Toe_End']
        d_o = unit(eo - to)
        reach_o = float(((dominant_points(o_prims, [o_index[f'{s}ToeBase']]) - to) @ d_o).max())
        tn = Pn[f'{s}ToeBase']
        d_n = unit(np.array([0, 0, 1.0]) * 0.9 + unit(tn - Pn[f'{s}Foot']) * 0.1)
        reach_n = float(((dominant_points(prims, [rb_index[BIPED[f'{s}ToeBase']]]) - tn) @ d_n).max())
        Pn[f'{s}Toe_End'] = tn + d_n * reach_n * float(np.linalg.norm(eo - to)) / reach_o
    # head top: the Original's Head -> HeadTop_End vector, turned by how the eyes sit relative to the Head joint on
    # each body (eyes are anatomical; a straight-up head top tilted the whole head frame ~11 deg) and scaled by the
    # Head-joint-to-eye distance
    eo = (Po['LeftEye'] + Po['RightEye']) / 2 - Po['Head']
    en = (Pn['LeftEye'] + Pn['RightEye']) / 2 - Pn['Head']
    ax = np.cross(unit(eo), unit(en))
    ang = np.arctan2(np.linalg.norm(ax), np.dot(unit(eo), unit(en)))
    if np.linalg.norm(ax) > 1e-9:
        ax = unit(ax)
        Kx = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
        Rot = np.eye(3) + np.sin(ang) * Kx + (1 - np.cos(ang)) * Kx @ Kx
    else:
        Rot = np.eye(3)
    Pn['HeadTop_End'] = Pn['Head'] + Rot @ (Po['HeadTop_End'] - Po['Head']) * (np.linalg.norm(en) / np.linalg.norm(eo))
    report['headTurnDeg'] = round(float(np.degrees(ang)), 1)
    # the body is mirrored for the left hand (signkit mirrors X): make left / right joints exact mirrors
    asym = 0.0
    for n in joints:
        if n.startswith('Right'):
            m = 'Left' + n[5:]
            a, c = Pn[n], Pn[m]
            asym = max(asym, float(np.linalg.norm(a * [-1, 1, 1] - c)))
            avg = (a * [-1, 1, 1] + c) / 2
            Pn[m], Pn[n] = avg, avg * [-1, 1, 1]
        elif not n.startswith('Left'):
            Pn[n] = Pn[n] * [0, 1, 1]
    report['mirrorMaxMm'] = round(asym * 1000, 1)

    # 2. bind rotations from the Original's offset to anatomy
    Ao, An = anatomy(Po, joints, parent), anatomy(Pn, joints, parent)
    Wn = {n: An[n] @ (Ao[n].T @ Wo[n]) for n in joints}

    # 3. nodes: Original rest rotations, translations from the new joints in the new bind frames
    rest_r = {n: np.asarray(orig_rig.rest_r[orig_rig.index[n]]) for n in joints}
    nodes = []
    index = {n: i for i, n in enumerate(joints)}
    for n in joints:
        node = {'name': n, 'rotation': [float(x) for x in rest_r[n]]}
        if n in parent and parent[n] in index:
            p = parent[n]
            node['translation'] = [float(x) for x in Wn[p].T @ (Pn[n] - Pn[p])]
        else:
            node['translation'] = [float(x) for x in Pn[n]]
        kids = [index[c] for c in joints if parent.get(c) == n]
        if kids:
            node['children'] = kids
        nodes.append(node)
    mesh_node, root = len(nodes), len(nodes) + 1
    nodes.append({'name': 'Wolf3D_Avatar', 'mesh': 0, 'skin': 0})
    nodes.append({'name': 'Armature', 'children': [mesh_node, index['Hips']]})
    ibm = []
    for n in joints:
        m = np.eye(4)
        m[:3, :3], m[:3, 3] = Wn[n], Pn[n]
        ibm.append(np.linalg.inv(m))

    # 4. skin weights: biped joint -> new joint
    to_new = {}
    for k, rn in enumerate(rb_joint_names):
        new = next((n for n, bn in BIPED.items() if bn == rn), None)
        if new is None:
            new = 'Hips' if rn in ('Bip01', 'Bip01 Footsteps') else 'Head'   # facial bones, root
        to_new[k] = index[new]
    out = Writer()
    orig_names = og['meshes'][0].get('extras', {}).get('targetNames', [])
    rb_names = g['meshes'][0].get('extras', {}).get('targetNames', [])
    order = [rb_names.index(n) for n in orig_names if n in rb_names] + \
            [i for i, n in enumerate(rb_names) if n not in orig_names]
    target_names = [rb_names[i] for i in order]
    missing = [n for n in orig_names if n not in rb_names]
    new_prims = []
    for p in prims:
        jn = np.vectorize(to_new.get)(p['joints'])
        nv = len(jn)
        acc = np.zeros((nv, len(joints)))
        np.add.at(acc, (np.repeat(np.arange(nv), 4), jn.ravel()), p['weights'].ravel())
        top = np.argsort(-acc, 1)[:, :4]
        w = np.take_along_axis(acc, top, 1)
        w /= w.sum(1, keepdims=True)
        attrs = {'POSITION': out.acc(p['pos'], 'VEC3', minmax=True), 'NORMAL': out.acc(p['nrm'], 'VEC3'),
                 'TEXCOORD_0': out.acc(p['uv'], 'VEC2'),
                 'JOINTS_0': out.acc(top.astype(np.uint16), 'VEC4', ctype=5123),
                 'WEIGHTS_0': out.acc(w, 'VEC4')}
        targets = [{'POSITION': out.acc(p['targets'][i]['POSITION'], 'VEC3', minmax=True)} for i in order]
        new_prims.append({'attributes': attrs, 'indices': out.acc(p['idx'].reshape(-1, 1), 'SCALAR', ctype=5125),
                          'material': p['prim']['material'], 'targets': targets})
    materials, textures, images = compact_textures(g, b, out) if COMPACT else plain_textures(g, b, out)
    used = sorted({t['source'] for t in textures})
    gltf = {'asset': {'version': '2.0', 'generator': 'AppHear second signer convert.py'},
            'scene': 0, 'scenes': [{'name': 'Scene', 'nodes': [root]}], 'nodes': nodes,
            'meshes': [{'name': 'Wolf3D_Avatar', 'primitives': new_prims, 'weights': [0.0] * len(order),
                        'extras': {'targetNames': target_names}}],
            'skins': [{'joints': list(range(len(joints))),
                       'inverseBindMatrices': out.acc(np.array([m.T.ravel() for m in ibm]), 'MAT4')}],
            'materials': materials, 'textures': textures, 'samplers': g.get('samplers', []),
            'images': images, 'animations': []}
    for k in ('extensionsUsed', 'extensionsRequired'):
        if k in g and not COMPACT:
            gltf[k] = g[k]
    # 5. the Original's neutral clip, unchanged rotations (translations: this body's)
    na = next(a for a in og['animations'] if a['name'] == NEUTRAL)
    chans, samps = [], []
    for ch in na['channels']:
        node_name = og['nodes'][ch['target']['node']]['name']
        if node_name not in index or ch['target']['path'] != 'rotation':
            continue
        s = na['samplers'][ch['sampler']]
        t_in = read_accessor(og, ob, s['input'])
        v = read_accessor(og, ob, s['output'])
        samps.append({'input': out.acc(t_in, 'SCALAR', minmax=True), 'output': out.acc(v, 'VEC4'),
                      'interpolation': s.get('interpolation', 'LINEAR')})
        chans.append({'sampler': len(samps) - 1, 'target': {'node': index[node_name], 'path': 'rotation'}})
    gltf['animations'].append({'name': NEUTRAL, 'channels': chans, 'samplers': samps})
    data = out.glb(gltf)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    open(out_path, 'wb').write(data)
    info = {'joints': len(joints), 'targets': len(target_names), 'missingTargets': missing,
            'images': len(images), 'imagesUsed': used, 'sizeMB': round(len(data) / 2 ** 20, 1),
            'heightM': round(float(max(p['pos'][:, 1].max() for p in prims)), 3), **report}
    json.dump(info, open(out_path[:-4] + '.convert.json', 'w'), indent=1)
    print(json.dumps(info))
    return info


# T1 (phone budget): face base colour 2K JPEG, body base colour and normal maps 1K JPEG, specular maps dropped (the
# glTF specular extension with them; model-viewer's default specular), hair / lashes alpha-tested (MASK) 1K PNG
COMPACT = True
SIZES = {'head': 2048, 'body': 1024, 'opacity': 1024, 'normal': 1024}


def _image(g, b, idx):
    import cv2
    im = g['images'][idx]
    view = g['bufferViews'][im['bufferView']]
    raw = np.frombuffer(b, np.uint8, view['byteLength'], view.get('byteOffset', 0))
    return cv2.imdecode(raw, cv2.IMREAD_UNCHANGED)


def _encode(img, size, fmt):
    import cv2
    if img.shape[0] > size:
        img = cv2.resize(img, (size, size), interpolation=cv2.INTER_AREA)
    if fmt == 'jpeg':
        if img.ndim == 3 and img.shape[2] == 4:
            img = img[:, :, :3]
        ok, data = cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 90])
        return data.tobytes(), 'image/jpeg'
    ok, data = cv2.imencode('.png', img, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    return data.tobytes(), 'image/png'


def plain_textures(g, b, out):
    images = []
    for i, im in enumerate(g['images']):
        view = g['bufferViews'][im['bufferView']]
        data = b[view.get('byteOffset', 0):view.get('byteOffset', 0) + view['byteLength']]
        images.append({'name': im.get('name', f'image{i}'), 'mimeType': im['mimeType'], 'bufferView': out.view(data)})
    return g['materials'], g.get('textures', []), images


def compact_textures(g, b, out):
    import copy
    mats = copy.deepcopy(g['materials'])
    textures, images = [], []

    def add(src_tex, role, fmt):
        img = _image(g, b, g['textures'][src_tex]['source'])
        data, mime = _encode(img, SIZES[role], fmt)
        images.append({'name': f'{role}{len(images)}', 'mimeType': mime, 'bufferView': out.view(data)})
        textures.append({'sampler': g['textures'][src_tex].get('sampler', 0), 'source': len(images) - 1})
        return len(textures) - 1
    for m in mats:
        name = m.get('name', '').lower()
        role = 'head' if 'head' in name else 'opacity' if 'opacity' in name else 'body'
        m.pop('extensions', None)
        pbr = m.setdefault('pbrMetallicRoughness', {})
        if 'baseColorTexture' in pbr:
            pbr['baseColorTexture'] = {'index': add(pbr['baseColorTexture']['index'], role,
                                                    'png' if role == 'opacity' else 'jpeg')}
        if 'normalTexture' in m:
            m['normalTexture'] = {'index': add(m['normalTexture']['index'], 'normal', 'jpeg')}
        pbr['metallicFactor'] = 0.0
        if role == 'opacity':
            m['alphaMode'], m['alphaCutoff'] = 'MASK', 0.5
    return mats, textures, images


class Writer:
    def __init__(self):
        self.bin = bytearray()
        self.views, self.accs = [], []

    def view(self, data):
        while len(self.bin) % 4:
            self.bin += b'\0'
        self.views.append({'buffer': 0, 'byteOffset': len(self.bin), 'byteLength': len(data)})
        self.bin += data
        return len(self.views) - 1

    def acc(self, a, kind, ctype=5126, minmax=False):
        dt = {5126: np.float32, 5123: np.uint16, 5125: np.uint32}[ctype]
        a = np.ascontiguousarray(a, dt)
        a2 = a.reshape(len(a), -1)
        acc = {'bufferView': self.view(a.tobytes()), 'componentType': ctype, 'count': int(len(a)), 'type': kind}
        if minmax:
            acc['min'] = [float(x) for x in a2.min(0)]
            acc['max'] = [float(x) for x in a2.max(0)]
        self.accs.append(acc)
        return len(self.accs) - 1

    def glb(self, gltf):
        while len(self.bin) % 4:
            self.bin += b'\0'
        gltf = dict(gltf, buffers=[{'byteLength': len(self.bin)}], bufferViews=self.views, accessors=self.accs)
        text = json.dumps(gltf, separators=(',', ':')).encode()
        text += b' ' * ((4 - len(text) % 4) % 4)
        total = 12 + 8 + len(text) + 8 + len(self.bin)
        return (struct.pack('<III', 0x46546C67, 2, total) + struct.pack('<II', len(text), 0x4E4F534A) + text
                + struct.pack('<II', len(self.bin), 0x004E4942) + bytes(self.bin))


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    orig = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--original=')), ORIGINAL)
    convert(args[0], args[1], orig)

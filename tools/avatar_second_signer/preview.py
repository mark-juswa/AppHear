"""Preview renders of a candidate signer (runs inside Blender, headless).

    blender -b --factory-startup --python preview.py -- <model.blend|.glb|.fbx> <out_dir> [--face=ARKitName:w,...]

Same cameras for every candidate, placed from the model's own bones (no fixed numbers), so the Original and the
candidates are compared like for like: front, three-quarter (A pose), face neutral + face with an expression, a
signing pose (front, three-quarter) and a hand close-up. Works on Mixamo-named rigs (with or without "mixamorig:")
and 3ds Max biped rigs ("Bip01 R Hand").  The model file is only read; nothing is saved.
"""
import math
import os
import re
import sys

import bpy
from mathutils import Matrix, Vector

ARGS = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = ARGS[0], ARGS[1]
OPTS = dict(a[2:].split('=', 1) for a in ARGS[2:] if a.startswith('--') and '=' in a)

BIPED = {  # canonical (Mixamo) -> 3ds Max biped
    'Hips': 'Bip01 Pelvis', 'Spine2': 'Bip01 Spine2', 'Neck': 'Bip01 Neck', 'Head': 'Bip01 Head',
    'RightArm': 'Bip01 R UpperArm', 'RightForeArm': 'Bip01 R Forearm', 'RightHand': 'Bip01 R Hand',
    'LeftArm': 'Bip01 L UpperArm', 'LeftForeArm': 'Bip01 L Forearm', 'LeftHand': 'Bip01 L Hand',
}
FINGERS = ['Thumb', 'Index', 'Middle', 'Ring', 'Pinky']


def load(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == '.blend':
        bpy.ops.wm.open_mainfile(filepath=path)
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if ext in ('.glb', '.gltf'):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == '.fbx':
        bpy.ops.import_scene.fbx(filepath=path, automatic_bone_orientation=False)
    else:
        raise SystemExit('unknown model type ' + ext)


def armature():
    arms = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    if not arms:
        raise SystemExit('no armature')
    return max(arms, key=lambda o: len(o.data.bones))


class Bones:
    """Canonical Mixamo names -> pose bones of whatever rig this is."""

    def __init__(self, arm):
        self.arm = arm
        names = {b.name: b for b in arm.pose.bones}
        self.biped = any(n.startswith('Bip01') for n in names)
        self.map = {}
        for b in arm.pose.bones:
            n = b.name.split(':')[-1]
            self.map[n] = b
        if self.biped:
            for k, v in BIPED.items():
                if v in names:
                    self.map[k] = names[v]
            for side, s in (('Right', 'R'), ('Left', 'L')):
                for i, f in enumerate(FINGERS):
                    for seg in (1, 2, 3):
                        key = 'Bip01 %s Finger%d%s' % (s, i, '' if seg == 1 else str(seg - 1))
                        if key in names:
                            self.map['%sHand%s%d' % (side, f, seg)] = names[key]

    def __getitem__(self, k):
        return self.map[k]

    def get(self, k):
        return self.map.get(k)

    def head(self, k):
        return self.arm.matrix_world @ self.map[k].head

    def hand_centre(self, side):
        h = self.head(side + 'Hand')
        m = self.get(side + 'HandMiddle1')
        return (h + self.head(side + 'HandMiddle1')) * 0.5 if m else (h + self.tail(side + 'Hand')) * 0.5

    def tail(self, k):
        return self.arm.matrix_world @ self.map[k].tail


CHILD = {'RightArm': 'RightForeArm', 'RightForeArm': 'RightHand', 'RightHand': 'RightHandMiddle1',
         'LeftArm': 'LeftForeArm', 'LeftForeArm': 'LeftHand', 'LeftHand': 'LeftHandMiddle1'}


def aim(bones, name, direction):
    """Turn a pose bone (world space) so that the limb (joint -> next joint) points along `direction`, smallest
    rotation. The next joint, not the bone's own axis: FBX bone tails need not follow the limb."""
    arm = bones.arm
    pb = bones[name]
    mw = arm.matrix_world @ pb.matrix
    child = CHILD.get(name)
    if child and bones.get(child):
        cur = (bones.head(child) - bones.head(name)).normalized()
    else:
        cur = (mw.to_3x3() @ Vector((0, 1, 0))).normalized()
    rot = cur.rotation_difference(direction.normalized()).to_matrix().to_4x4()
    pos = mw.translation.copy()
    new = Matrix.Translation(pos) @ rot @ Matrix.Translation(-pos) @ mw
    pb.matrix = arm.matrix_world.inverted() @ new
    bpy.context.view_layer.update()


def turn_about(bones, name, axis, degrees):
    arm = bones.arm
    pb = bones[name]
    mw = arm.matrix_world @ pb.matrix
    pos = mw.translation.copy()
    rot = Matrix.Rotation(math.radians(degrees), 4, axis.normalized())
    pb.matrix = arm.matrix_world.inverted() @ (Matrix.Translation(pos) @ rot @ Matrix.Translation(-pos) @ mw)
    bpy.context.view_layer.update()


def frame_of(bones):
    up = Vector((0, 0, 1))
    right = (bones.head('RightArm') - bones.head('LeftArm'))
    right.z = 0
    right.normalize()
    fwd = up.cross(right)   # character facing; right x up = back, so up x right = forward
    return fwd, right, up


def palm_local(bones, side):
    """Palm normal of a hand in the hand bone's own frame, measured in the rest (A / T) pose, where every rig
    has its palms toward the thighs or the floor: the normal points down and toward the body's midline."""
    fwd, right, up = frame_of(bones)
    hand = side + 'Hand'
    knuckles = bones.head(side + 'HandPinky1') - bones.head(side + 'HandIndex1')
    hand_dir = (bones.head(side + 'HandMiddle1') - bones.head(hand)).normalized()
    n = knuckles.cross(hand_dir).normalized()
    midline = right if side == 'Left' else -right
    if n.dot(midline - up) < 0:
        n = -n
    m = (bones.arm.matrix_world @ bones[hand].matrix).to_3x3()
    return m.inverted() @ n


def sign_pose(bones):
    fwd, right, up = frame_of(bones)
    left = -right
    palm_l = palm_local(bones, 'Left') if bones.get('LeftHandPinky1') else None
    aim(bones, 'RightArm', -0.80 * up + 0.42 * fwd + 0.22 * right)
    aim(bones, 'RightForeArm', 0.78 * up + 0.50 * fwd - 0.30 * right)
    aim(bones, 'RightHand', 0.92 * up + 0.20 * fwd - 0.12 * right)
    aim(bones, 'LeftArm', -0.86 * up + 0.38 * fwd + 0.18 * left)
    aim(bones, 'LeftForeArm', 0.15 * up + 0.85 * fwd - 0.45 * left)
    aim(bones, 'LeftHand', 0.10 * up + 0.85 * fwd - 0.40 * left)
    # left hand: fingers curled toward the palm (A-like), about the knuckle line
    if palm_l is not None:
        hand_dir = (bones.head('LeftHandMiddle1') - bones.head('LeftHand')).normalized()
        palm = ((bones.arm.matrix_world @ bones['LeftHand'].matrix).to_3x3() @ palm_l).normalized()
        axis = hand_dir.cross(palm)   # (d x p) x d = p: the tip moves toward the palm
        for f in FINGERS[1:]:
            for seg in (1, 2, 3):
                n = 'LeftHand%s%d' % (f, seg)
                if bones.get(n):
                    turn_about(bones, n, axis, 75 if seg == 1 else 80)


def arkit_name(key):
    """'browInnerUp', 'AK_03_BrowInnerUp' (Rocketbox) -> 'browInnerUp'."""
    m = re.match(r'AK_\d+_(\w+)$', key)
    if m:
        return m.group(1)[0].lower() + m.group(1)[1:]
    return key


def set_face(spec):
    want = {}
    for part in spec.split(','):
        if ':' in part:
            k, w = part.split(':')
            want[k] = float(w)
    hit = 0
    for o in bpy.data.objects:
        keys = o.data.shape_keys.key_blocks if o.type == 'MESH' and o.data.shape_keys else []
        for kb in keys:
            name = arkit_name(kb.name)
            if name in want:
                kb.value = want[name]
                hit += 1
    return hit


def rig_scene(bones):
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA'):
            bpy.data.objects.remove(o)
    fwd, right, up = frame_of(bones)
    head = bones.head('Head')
    height = head.z + 0.12
    world = bpy.data.worlds.new('w') if not scene.world else scene.world
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (0.42, 0.44, 0.47, 1)
    bg.inputs[1].default_value = 0.45

    def light(name, kind, energy, pos, size=1.0):
        d = bpy.data.lights.new(name, kind)
        d.energy = energy
        if kind == 'AREA':
            d.size = size
        o = bpy.data.objects.new(name, d)
        scene.collection.objects.link(o)
        o.location = pos
        o.rotation_euler = (head * 0.9 - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        return o

    light('key', 'AREA', 90, head + fwd * 1.8 - right * 1.2 + up * 0.6, 1.5)
    light('fill', 'AREA', 40, head + fwd * 1.8 + right * 1.4 - up * 0.1, 2.0)
    light('rim', 'AREA', 70, head - fwd * 1.5 + up * 0.8, 1.0)
    cam_data = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try:
            scene.render.engine = eng
            break
        except TypeError:
            continue
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'AgX'
    return cam, fwd, right, up, height


def shoot(cam, eye, target, fov, path, res):
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = res
    cam.location = eye
    cam.rotation_euler = (target - eye).to_track_quat('-Z', 'Y').to_euler()
    cam.data.angle = math.radians(fov)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    load(SRC)
    os.makedirs(OUT, exist_ok=True)
    arm = armature()
    for o in bpy.data.objects:  # rest pose, no clip
        if o.animation_data:
            o.animation_data.action = None
    bpy.context.view_layer.objects.active = arm
    bones = Bones(arm)
    cam, fwd, right, up, height = rig_scene(bones)
    head = bones.head('Head')
    body = Vector((head.x, head.y, height * 0.53))
    portrait, square = (720, 960), (720, 720)
    shoot(cam, body + fwd * 3.3 + up * 0.05, body, 34, os.path.join(OUT, '1_front.png'), portrait)
    q34 = (fwd * math.cos(math.radians(35)) - right * math.sin(math.radians(35))).normalized()
    shoot(cam, body + q34 * 3.3 + up * 0.05, body, 34, os.path.join(OUT, '2_q34.png'), portrait)
    face = head + up * 0.07 + fwd * 0.03
    shoot(cam, face + fwd * 0.62 - right * 0.12, face, 28, os.path.join(OUT, '3_face.png'), square)
    spec = OPTS.get('face', 'browInnerUp:1.0,mouthFrownLeft:1.0,mouthFrownRight:1.0,'
                            'eyeSquintLeft:0.5,eyeSquintRight:0.5,noseSneerLeft:0.4,noseSneerRight:0.4')
    n = set_face(spec)
    print('face keys set', n)
    if n:
        shoot(cam, face + fwd * 0.62 - right * 0.12, face, 28, os.path.join(OUT, '4_face_expr.png'), square)
        set_face(','.join(p.split(':')[0] + ':0' for p in spec.split(',')))
    bpy.ops.object.mode_set(mode='POSE')
    sign_pose(bones)
    chest = (bones.head('Neck') + bones.head('Spine2')) * 0.5
    shoot(cam, chest + fwd * 1.55 + up * 0.02, chest + up * 0.02, 34, os.path.join(OUT, '5_sign_front.png'), square)
    shoot(cam, chest + q34 * 1.55 + up * 0.02, chest + up * 0.02, 34, os.path.join(OUT, '6_sign_q34.png'), square)
    rh = bones.hand_centre('Right')
    lh = bones.hand_centre('Left')
    shoot(cam, rh + fwd * 0.62 - right * 0.26 + up * 0.04, rh + up * 0.03, 30, os.path.join(OUT, '7_hand_open.png'), square)
    shoot(cam, lh + fwd * 0.35 + right * 0.25 + up * 0.15, lh, 30, os.path.join(OUT, '8_hand_fist.png'), square)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects
               if o.type == 'MESH' and not o.hide_render)
    print('PREVIEW_DONE tris=%d bones=%d' % (tris, len(arm.data.bones)))


main()

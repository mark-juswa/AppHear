"""Rocketbox avatar (FBX with facial blendshapes) -> raw GLB: mesh, skin, materials and the face shapes the toolkit
uses, under the Original's morph names. Runs inside Blender, headless:

    blender -b --factory-startup --python rb_export.py -- <Avatar_facial.fbx> <out.glb>

The skeleton in this GLB is still the 3ds Max biped; convert.py replaces it with the Mixamo-named skeleton.
Shape keys: ARKit 52 ('AK_03_BrowInnerUp' -> 'browInnerUp'), visemes ('AA_VI_06_CH' -> 'viseme_CH'), plus the
Original's five extra names built from them (mouthOpen, mouthSmile, eyesClosed, eyesLookUp, eyesLookDown). All
other Rocketbox shapes (FACS units, Headbox) are dropped to keep the file small.
"""
import os
import re
import sys

import bpy

ARGS = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = ARGS[0], ARGS[1]
VISEME = {'Sil': 'sil', 'KK': 'kk'}
EXTRA = {'mouthOpen': ('jawOpen',), 'mouthSmile': ('mouthSmileLeft', 'mouthSmileRight'),
         'eyesClosed': ('eyeBlinkLeft', 'eyeBlinkRight'), 'eyesLookUp': ('eyeLookUpLeft', 'eyeLookUpRight'),
         'eyesLookDown': ('eyeLookDownLeft', 'eyeLookDownRight')}


def rename(name):
    m = re.match(r'AK_\d+_(\w+)$', name)
    if m:
        return m.group(1)[0].lower() + m.group(1)[1:]
    m = re.match(r'AA_VI_\d+_(\w+)$', name)
    if m:
        return 'viseme_' + VISEME.get(m.group(1), m.group(1))
    return None


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=SRC, automatic_bone_orientation=False)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    assert len(meshes) == 1, [o.name for o in meshes]
    me = meshes[0]
    # object transforms (cm armature scale, Z-up rotation) stay as imported: applying them to a parented skinned
    # mesh scales it twice. convert.py takes the world-space bind pose from the skin (joint world x IBM) instead.
    keys = me.data.shape_keys.key_blocks
    for kb in list(keys)[1:]:
        new = rename(kb.name)
        kb.name = new if new else '_drop_' + kb.name
    for name, parts in EXTRA.items():
        for kb in keys:
            kb.value = 1.0 if kb.name in parts else 0.0
        me.shape_key_add(name=name, from_mix=True)
    for kb in keys:
        kb.value = 0.0
    for kb in [k for k in keys if k.name.startswith('_drop_')]:
        me.shape_key_remove(kb)
    names = [k.name for k in me.data.shape_keys.key_blocks][1:]
    print('KEYS', len(names), names)
    # hair / lashes: alpha-tested (MASK) is cheaper and sorts correctly in model-viewer
    for slot in me.material_slots:
        m = slot.material
        if m and 'opacity' in m.name.lower():
            m.surface_render_method = 'DITHERED'
            bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            print('OPACITY material', m.name, 'alpha linked', bool(bsdf and bsdf.inputs['Alpha'].links))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_skins=True,
                              export_morph=True, export_morph_normal=False, export_animations=False,
                              export_image_format='AUTO', export_apply=False, use_selection=False)
    print('EXPORT_DONE', OUT)


main()

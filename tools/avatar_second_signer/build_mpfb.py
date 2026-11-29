"""Build an MPFB2 (MakeHuman) signer candidate in Blender, headless.

    set BLENDER_USER_RESOURCES=I:/AppHear-SecondSigner/blender_user   (isolated profile with MPFB + CC0 packs)
    blender -b --python build_mpfb.py -- <preset> <out.blend>

Presets are below. Every candidate: Mixamo rig (MPFB "mixamo"), 52 ARKit face units as shape keys on the body and
interpolated onto eyebrows / eyelashes / eyes / teeth / tongue, game-engine materials (what a GLB can carry), no
subdivision, solid dark long sleeves so the hands stand out. Model files stay on I: (never in git).
"""
import sys

import bpy

ARGS = sys.argv[sys.argv.index('--') + 1:]
PRESET, OUT = ARGS[0], ARGS[1]

PRESETS = {
    'mpfb_f1': dict(
        phenotype=dict(gender=0.0, age=0.5, muscle=0.5, weight=0.45, proportions=0.75, height=0.45, cupsize=0.5,
                       firmness=0.5, race=dict(asian=0.25, caucasian=0.35, african=0.40)),
        skin='young_caucasian_female/young_caucasian_female.mhmat',
        hair='ponytail01/ponytail01.mhclo', eyebrows='eyebrow010/eyebrow010.mhclo',
        eyelashes='eyelashes02/eyelashes02.mhclo', eyes_mat='brown',
        clothes=['female_elegantsuit01/female_elegantsuit01.mhclo', 'shoes06/shoes06.mhclo'],
        cloth_tint=(0.025, 0.035, 0.07)),
    'mpfb_m1': dict(
        phenotype=dict(gender=1.0, age=0.5, muscle=0.55, weight=0.5, proportions=0.75, height=0.5, cupsize=0.5,
                       firmness=0.5, race=dict(asian=0.1, caucasian=0.2, african=0.7)),
        skin='young_african_male/young_african_male.mhmat',
        hair='short04/short04.mhclo', eyebrows='eyebrow001/eyebrow001.mhclo',
        eyelashes='eyelashes01/eyelashes01.mhclo', eyes_mat='brown',
        clothes=['male_casualsuit03/male_casualsuit03.mhclo', 'shoes04/shoes04.mhclo'],
        cloth_tint=(0.03, 0.03, 0.035)),
}


def mpfb():
    import importlib
    for name in ('bl_ext.user_default.mpfb', 'mpfb'):
        try:
            return importlib.import_module(name)
        except ImportError:
            continue
    raise SystemExit('MPFB not installed in this Blender profile')


def tint_clothes(objs, rgb):
    """Clothes become one solid dark colour (cloth detail kept from the normal map): hands must contrast with the
    body. The MakeSkin node group is replaced by a plain Principled BSDF, which is also what a GLB can carry."""
    for o in objs:
        for slot in o.material_slots:
            old = slot.material
            normal = None
            if old and old.use_nodes:
                normal = next((n.image for n in old.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image
                               and 'normal' in n.image.name.lower()), None)
            m = bpy.data.materials.new(o.name + '.dark')
            m.use_nodes = True
            nt = m.node_tree
            bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
            bsdf.inputs['Base Color'].default_value = (*rgb, 1.0)
            bsdf.inputs['Roughness'].default_value = 0.8
            if normal is not None:
                tex = nt.nodes.new('ShaderNodeTexImage')
                tex.image = normal
                tex.image.colorspace_settings.name = 'Non-Color'
                nm = nt.nodes.new('ShaderNodeNormalMap')
                nt.links.new(tex.outputs['Color'], nm.inputs['Color'])
                nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
            slot.material = m


def set_eye_colour(objs, data_dir, colour):
    import os
    path = os.path.join(data_dir, 'eyes', 'materials', colour + '_eye.png')
    img = bpy.data.images.load(path)
    for o in objs:
        for slot in o.material_slots:
            m = slot.material
            if m and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == 'TEX_IMAGE' and n.image and 'normal' not in n.image.name.lower():
                        n.image = img


def main():
    p = PRESETS[PRESET]
    pkg = mpfb()
    hs = sys.modules[pkg.__name__ + '.services.humanservice'].HumanService
    fs = sys.modules[pkg.__name__ + '.services.faceservice'].FaceService
    ob = sys.modules[pkg.__name__ + '.services.objectservice'].ObjectService
    bpy.ops.wm.read_homefile(use_empty=True)
    info = hs._create_default_human_info_dict()
    info.update(name=PRESET, phenotype=p['phenotype'], rig='mixamo', eyes='high-poly/high-poly.mhclo',
                eyebrows=p['eyebrows'], eyelashes=p['eyelashes'], teeth='teeth_base/teeth_base.mhclo',
                tongue='tongue01/tongue01.mhclo', hair=p['hair'], clothes=p['clothes'], skin_mhmat=p['skin'],
                skin_material_type='GAMEENGINE', eyes_material_type='MAKESKIN',
                eyes_material_settings={}, clothes_material_type='MAKESKIN')
    settings = hs.get_default_deserialization_settings()
    settings.update(subdiv_levels=0, material_instances=False)
    basemesh = hs.deserialize_from_dict(info, settings)
    fs.load_targets(basemesh, load_microsoft_visemes=False, load_arkit_faceunits=True)
    fs.interpolate_targets(basemesh)
    kids = ob.get_list_of_children(basemesh.parent or basemesh)
    clothes = [o for o in kids if o.type == 'MESH' and any(c.split('/')[0] in o.name for c in p['clothes'])]
    tint_clothes(clothes, p['cloth_tint'])
    loc = sys.modules[pkg.__name__ + '.services.locationservice'].LocationService
    eyes = [o for o in kids if o.type == 'MESH' and 'high-poly' in o.name]
    set_eye_colour(eyes, loc.get_user_data(), p['eyes_mat'])
    keys = [k.name for k in basemesh.data.shape_keys.key_blocks] if basemesh.data.shape_keys else []
    print('BUILD', PRESET, 'objects', [o.name for o in kids], 'clothes', [o.name for o in clothes])
    print('BUILD keys', len(keys), [k for k in keys if not k.startswith('$')][:60])
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print('BUILD_DONE', OUT)


main()

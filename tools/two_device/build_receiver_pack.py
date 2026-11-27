"""Builds the avatar pack for the two-device web receiver: one GLB with the character once and only the clips
the Android catalog can play (resident-avatar.glb: every word; fingerspelling-avatar.glb: the clips its manifest
names: letters, word additions, corrections, the relaxed neutral pose).

The two source GLBs share one 69-node rig and rest pose (checked here). Per clip, channels that never leave the
rest pose are dropped (three.js restores the rest pose for them), rotations are stored as normalized int16
(allowed for animation outputs by glTF 2.0), times and translations stay float32, and identical time arrays are
shared. Clip durations are kept exactly. Writes:
  <out>/receiver-pack-<sha8>.glb
  <out>/pack-index.json   {"glb", "neutral", "clips": {"<source file>#<animationName>": "<pack clip name>"}}

Usage: python -I tools/two_device/build_receiver_pack.py <original_words_v1 dir> <out dir> [--signs-v2=<dir>]

--signs-v2: also pack avatar signs v2 (<dir>/fingerspelling-avatar-v2.glb + .json, tools/avatar_signs_v2/build.py),
            including the v3 word fixes when the GLB was built with --words.
The phone then names that file for every clip, so every v1 name is aliased under it too; the index gets
"entryFadeS" (the receiver blends the arm when a message moves between words and letters).
"""
import hashlib, json, os, struct, sys

import numpy as np

FLOAT, SHORT = 5126, 5122
WIDTH = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16, 'VEC2': 2}
ITEM = {5126: 4, 5122: 2, 5123: 2, 5125: 4, 5121: 1, 5120: 1}
DTYPE = {5126: np.float32, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8, 5120: np.int8}


def load(path):
    data = open(path, 'rb').read()
    magic, version, _ = struct.unpack('<III', data[:12])
    assert magic == 0x46546C67 and version == 2, path
    json_len = struct.unpack('<I', data[12:16])[0]
    gltf = json.loads(data[20:20 + json_len])
    bin_start = 20 + json_len + 8
    bin_len = struct.unpack('<I', data[20 + json_len:24 + json_len])[0]
    return gltf, memoryview(data)[bin_start:bin_start + bin_len]


def read(gltf, binary, index):
    acc = gltf['accessors'][index]
    view = gltf['bufferViews'][acc['bufferView']]
    n = WIDTH[acc['type']]
    assert view.get('byteStride') in (None, n * ITEM[acc['componentType']]), 'strided accessor'
    start = view.get('byteOffset', 0) + acc.get('byteOffset', 0)
    out = np.frombuffer(binary, DTYPE[acc['componentType']], acc['count'] * n, start).reshape(acc['count'], n)
    if acc.get('normalized'):
        out = np.maximum(out.astype(np.float32) / np.iinfo(out.dtype).max, -1.0)
    return out.astype(np.float32) if out.dtype != np.float32 else out


class Writer:
    def __init__(self):
        self.bin = bytearray()
        self.views, self.accessors = [], []
        self.shared = {}

    def view(self, raw, target=None):
        while len(self.bin) % 4:
            self.bin.append(0)
        view = {'buffer': 0, 'byteOffset': len(self.bin), 'byteLength': len(raw)}
        if target:
            view['target'] = target
        self.bin += raw
        self.views.append(view)
        return len(self.views) - 1

    def accessor(self, array, kind, component, normalized=False, minmax=False, share=False):
        raw = array.tobytes()
        key = (raw, kind, component) if share else None
        if key and key in self.shared:
            return self.shared[key]
        acc = {'bufferView': self.view(raw), 'componentType': component, 'count': len(array), 'type': kind}
        if normalized:
            acc['normalized'] = True
        if minmax:
            acc['min'] = [float(v) for v in array.min(axis=0)]
            acc['max'] = [float(v) for v in array.max(axis=0)]
        self.accessors.append(acc)
        index = len(self.accessors) - 1
        if key:
            self.shared[key] = index
        return index


def rest(node, path):
    return np.array(node.get(path, {'rotation': [0, 0, 0, 1], 'translation': [0, 0, 0], 'scale': [1, 1, 1]}[path]),
                    np.float32)


def add_clip(writer, gltf, binary, animation, name, nodes):
    channels, samplers, end = [], [], 0.0
    kept_end = 0.0
    for channel in animation['channels']:
        sampler = animation['samplers'][channel['sampler']]
        times = read(gltf, binary, sampler['input'])[:, 0]
        values = read(gltf, binary, sampler['output'])
        path = channel['target']['path']
        end = max(end, float(times[-1]))
        interpolation = sampler.get('interpolation', 'LINEAR')
        if path == 'weights':  # morph targets (v2 question face): keep as float scalars
            output = writer.accessor(values.astype(np.float32).reshape(-1, 1), 'SCALAR', FLOAT)
            times_index = writer.accessor(times.astype(np.float32).reshape(-1, 1), 'SCALAR', FLOAT, minmax=True,
                                          share=True)
            samplers.append({'input': times_index, 'output': output, 'interpolation': interpolation})
            channels.append({'sampler': len(samplers) - 1, 'target': dict(channel['target'])})
            kept_end = max(kept_end, float(times[-1]))
            continue
        if (interpolation != 'CUBICSPLINE' and np.allclose(values, values[0], atol=1e-4)
                and np.allclose(values[0], rest(nodes[channel['target']['node']], path), atol=1e-3)):
            continue
        if path == 'rotation':
            output = writer.accessor(np.round(np.clip(values, -1, 1) * 32767).astype(np.int16), 'VEC4', SHORT,
                                     normalized=True)
        else:
            output = writer.accessor(values.astype(np.float32), 'VEC3', FLOAT)
        times_index = writer.accessor(times.astype(np.float32).reshape(-1, 1), 'SCALAR', FLOAT, minmax=True,
                                      share=True)
        samplers.append({'input': times_index, 'output': output, 'interpolation': interpolation})
        channels.append({'sampler': len(samplers) - 1, 'target': dict(channel['target'])})
        kept_end = max(kept_end, float(times[-1]))
    if not channels or kept_end < end - 1e-4:
        # Keep the clip's full length: a two-key rest-pose track on the root bone ends where the clip ends.
        node = next(i for i, n in enumerate(nodes) if n.get('name') == 'Hips') if any(
            n.get('name') == 'Hips' for n in nodes) else 0
        times = writer.accessor(np.array([[0.0], [end]], np.float32), 'SCALAR', FLOAT, minmax=True, share=True)
        values = writer.accessor(np.tile(rest(nodes[node], 'rotation'), (2, 1)).astype(np.float32), 'VEC4', FLOAT)
        samplers.append({'input': times, 'output': values, 'interpolation': 'LINEAR'})
        channels.append({'sampler': len(samplers) - 1, 'target': {'node': node, 'path': 'rotation'}})
    return {'name': name, 'channels': channels, 'samplers': samplers}


def clip_hash(gltf, binary, animation):
    digest = hashlib.sha256()
    for channel in animation['channels']:
        sampler = animation['samplers'][channel['sampler']]
        digest.update(json.dumps(channel['target'], sort_keys=True).encode())
        digest.update(read(gltf, binary, sampler['input']).tobytes())
        digest.update(read(gltf, binary, sampler['output']).tobytes())
    return digest.hexdigest()


def manifest_names(value, found):
    if isinstance(value, dict):
        for key, item in value.items():
            if key == 'animationName' and isinstance(item, str):
                found.add(item)
            manifest_names(item, found)
    elif isinstance(value, list):
        for item in value:
            manifest_names(item, found)
    return found


def main(source_dir, out_dir, signs_v2=None):
    resident, resident_bin = load(os.path.join(source_dir, 'resident-avatar.glb'))
    spelling, spelling_bin = load(os.path.join(source_dir, 'fingerspelling-avatar.glb'))
    names = lambda g: [n.get('name') for n in g['nodes']]
    poses = lambda g: [(n.get('rotation'), n.get('translation'), n.get('scale')) for n in g['nodes']]
    assert names(resident) == names(spelling) and poses(resident) == poses(spelling), 'rigs differ'

    manifest = json.load(open(os.path.join(source_dir, 'fingerspelling-avatar.json'), encoding='utf-8'))
    wanted = manifest_names(manifest, set(manifest.get('durationOverridesMs', {})))
    wanted.add('SIGN_RELAXED_NEUTRAL')  # the player's rest pose between messages
    sources = [('resident-avatar.glb', 'r', resident, resident_bin, a) for a in resident['animations']]
    sources += [('fingerspelling-avatar.glb', 'f', spelling, spelling_bin, a) for a in spelling['animations']
                if a['name'] in wanted]
    missing = wanted - {a['name'] for a in spelling['animations']}
    assert not missing, f'manifest names missing from the GLB: {sorted(missing)[:5]}'
    v2_names = []
    if signs_v2:
        v2, v2_bin = load(os.path.join(signs_v2, 'fingerspelling-avatar-v2.glb'))
        assert names(v2) == names(spelling) and poses(v2) == poses(spelling), 'v2 rig differs'
        v2_manifest = json.load(open(os.path.join(signs_v2, 'fingerspelling-avatar-v2.json'), encoding='utf-8'))
        v2_names = [c['animationName'] for c in v2_manifest['letters'] + v2_manifest['words'] + v2_manifest.get('fixesV3', [])]
        sources += [('fingerspelling-avatar-v2.glb', 'v', v2, v2_bin, a) for a in v2['animations']
                    if a['name'] in set(v2_names)]
        assert sum(1 for src in sources if src[1] == 'v') == len(v2_names), 'v2 clips missing'

    # The character: everything of resident-avatar.glb except its animations.
    writer = Writer()
    base = json.loads(json.dumps(resident))
    base.pop('animations', None)
    animation_accessors = {s[k] for a in resident.get('animations', []) for s in a['samplers'] for k in ('input', 'output')}
    remap = {}
    for index, acc in enumerate(resident['accessors']):
        if index in animation_accessors:
            continue
        copy = json.loads(json.dumps(acc))

        def copy_view(old):
            view = resident['bufferViews'][old]
            raw = bytes(resident_bin[view.get('byteOffset', 0):view.get('byteOffset', 0) + view['byteLength']])
            new = writer.view(raw, view.get('target'))
            if 'byteStride' in view:
                writer.views[-1]['byteStride'] = view['byteStride']
            return new

        if 'bufferView' in acc:  # without one the accessor starts as zeros (morph targets use sparse values)
            copy['bufferView'] = copy_view(acc['bufferView'])
        if 'sparse' in acc:
            copy['sparse']['indices']['bufferView'] = copy_view(acc['sparse']['indices']['bufferView'])
            copy['sparse']['values']['bufferView'] = copy_view(acc['sparse']['values']['bufferView'])
        writer.accessors.append(copy)
        remap[index] = len(writer.accessors) - 1
    for mesh in base.get('meshes', []):
        for primitive in mesh['primitives']:
            primitive['attributes'] = {k: remap[v] for k, v in primitive['attributes'].items()}
            if 'indices' in primitive:
                primitive['indices'] = remap[primitive['indices']]
            for target in primitive.get('targets', []):
                for key in target:
                    target[key] = remap[target[key]]
    for skin in base.get('skins', []):
        if 'inverseBindMatrices' in skin:
            skin['inverseBindMatrices'] = remap[skin['inverseBindMatrices']]
    for image in base.get('images', []):
        if 'bufferView' in image:
            view = resident['bufferViews'][image['bufferView']]
            image['bufferView'] = writer.view(bytes(resident_bin[view.get('byteOffset', 0):
                                                                  view.get('byteOffset', 0) + view['byteLength']]))

    clips, animations, by_hash = {}, [], {}
    for file, prefix, gltf, binary, animation in sources:
        digest = clip_hash(gltf, binary, animation)
        if digest not in by_hash:
            name = f"{prefix}/{animation['name']}"
            animations.append(add_clip(writer, gltf, binary, animation, name, base['nodes']))
            by_hash[digest] = name
        clips[f"{file}#{animation['name']}"] = by_hash[digest]

    if signs_v2:  # the phone names the v2 file for every clip once v2 is on; v1 actions live there unchanged
        for key in [k for k in clips if k.startswith('fingerspelling-avatar.glb#')]:
            clips.setdefault('fingerspelling-avatar-v2.glb#' + key.split('#', 1)[1], clips[key])
    base['animations'] = animations
    base['accessors'] = writer.accessors
    base['bufferViews'] = writer.views
    base['buffers'] = [{'byteLength': len(writer.bin)}]
    base.setdefault('asset', {})['generator'] = 'AppHear build_receiver_pack.py'
    text = json.dumps(base, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    binary = bytes(writer.bin) + b'\0' * (-len(writer.bin) % 4)
    glb = (struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(text) + 8 + len(binary))
           + struct.pack('<II', len(text), 0x4E4F534A) + text + struct.pack('<II', len(binary), 0x004E4942) + binary)
    sha = hashlib.sha256(glb).hexdigest()
    os.makedirs(out_dir, exist_ok=True)
    for old in os.listdir(out_dir):
        if old.startswith('receiver-pack-') and old.endswith('.glb'):
            os.remove(os.path.join(out_dir, old))
    glb_name = f'receiver-pack-{sha[:8]}.glb'
    open(os.path.join(out_dir, glb_name), 'wb').write(glb)
    neutral = clips.get('fingerspelling-avatar.glb#SIGN_RELAXED_NEUTRAL')
    index = {'glb': glb_name, 'sha256': sha, 'neutral': neutral, 'clips': clips}
    if signs_v2:
        index['entryFadeS'] = 0.3
    json.dump(index,
              open(os.path.join(out_dir, 'pack-index.json'), 'w', encoding='utf-8'), indent=1)
    print(f'{glb_name}: {len(glb) / 2**20:.2f} MB (json {len(text) / 2**20:.2f} MB), '
          f'{len(animations)} clips for {len(clips)} names, neutral={neutral}')


if __name__ == '__main__':
    flags = [a for a in sys.argv[1:] if a.startswith('--signs-v2=')]
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    main(args[0], args[1], flags[0].split('=', 1)[1] if flags else None)

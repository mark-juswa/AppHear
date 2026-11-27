"""Bakes the v2 A-Z and question clips into a copy of the resident fingerspelling GLB.

Usage (repository root):
  python -I tools/avatar_signs_v2/build.py <out dir> [--preview]

Writes <out>/fingerspelling-avatar-v2.glb (the source GLB + the new actions; every existing action is kept as the
fallback) and <out>/fingerspelling-avatar-v2.json (letter / word -> action, clocks, hashes). --preview also writes
<out>/preview.glb: the same model with only the new clips, their old counterparts and the neutral pose (fast to
load in the review page).
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from rig import Rig, load_glb  # noqa: E402
from clips import Author, VERSION_SUFFIX  # noqa: E402
from export import Appender  # noqa: E402
import questions  # noqa: E402

SOURCE = 'android/app/src/aslOriginalWords/assets/asl_animations/original_words_v1/fingerspelling-avatar.glb'
SOURCE_SHA256 = '3601797dc5324851cf10d79290b4499f8d14fd8b200d8144c5f338530d52773c'
QUESTIONS = ('what', 'where', 'when', 'who', 'why', 'how')


def sha(data):
    return hashlib.sha256(data).hexdigest()


TARGETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v3_targets.json')
CACHE = os.environ.get('AVATAR_V3_CACHE', 'I:/AppHear-AvatarSignsV2/v3-cache')  # outside the repo
FROZEN = os.environ.get('AVATAR_V3_FROZEN', 'I:/AppHear-AvatarSignsV2/v3-frozen')  # approved clips, reused as built


def add_v3(app, rig, mesh_node, only=None):
    """Appends the v3 word / letter fixes (words.py) and returns their manifest entries."""
    import words as WV
    targets = json.load(open(TARGETS, encoding='utf-8'))['clips']
    builder = WV.Words()
    fixes = []
    for entry in targets:
        old = entry['animation']
        if only and old not in only:
            continue
        if entry.get('keep'):  # rated OK in the v3 review: the approved clip, unchanged
            t, Q, W, info = builder.load_npz(os.path.join(FROZEN, f'{old}.npz'))
        else:
            t, Q, W, info = builder.build_cached(old, CACHE)
        frames = [(float(t[k]), {b: q[k] for b, q in Q.items()}) for k in range(len(t))]
        weights = None if W is None else [(float(t[k]), W[k]) for k in range(len(t))]
        name = old.replace('_V2', '') + WV.V3
        app.add_clip(rig, name, frames, weights, mesh_node if weights is not None else None)
        fixes.append({'animationName': name, 'durationMs': int(round(float(t[-1]) * 1000)),
                      'fallbackAnimationName': old, 'method': info['method'], 'kept': bool(entry.get('keep'))})
        print(f'{name}: {info["method"]} {t[-1]:.2f}s', flush=True)
    return fixes


def main(out_dir, preview=False, only=None, words_v3=False):
    raw = open(SOURCE, 'rb').read()
    assert sha(raw) == SOURCE_SHA256, 'unexpected source GLB'
    gltf, binary = load_glb(SOURCE)
    rig = Rig(gltf, binary)
    author = Author(rig)
    app = Appender(gltf, binary)
    mesh_node = rig.index['Wolf3D_Avatar']
    letters, words = [], []
    for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
        if only and c not in only:
            continue
        frames, dur = author.letter_frames(c)
        name = f'SIGN_LETTER_{c}{VERSION_SUFFIX}'
        app.add_clip(rig, name, frames)
        letters.append({'letter': c.lower(), 'animationName': name, 'durationMs': int(round(dur * 1000)),
                        'fallbackAnimationName': f'SIGN_LETTER_{c}_WOLF3D_PREVIEW'})
    for w in QUESTIONS:
        if only and w.upper() not in only:
            continue
        frames, weights, dur = questions.build(author, w)
        name = f'SIGN_{w.upper()}{VERSION_SUFFIX}'
        app.add_clip(rig, name, frames, weights, mesh_node)
        words.append({'id': w, 'animationName': name, 'durationMs': int(round(dur * 1000)),
                      'fallbackAnimationName': f'SIGN_{w.upper()}'})
    fixes = []
    if words_v3:
        fixes = add_v3(app, rig, mesh_node, only)
    os.makedirs(out_dir, exist_ok=True)
    glb = app.glb()
    path = os.path.join(out_dir, 'fingerspelling-avatar-v2.glb')
    open(path, 'wb').write(glb)
    manifest = {
        'schemaVersion': 1, 'language': 'ASL', 'avatarProfile': 'ORIGINAL_HUMAN',
        'asset': 'asl_animations/original_words_v1/fingerspelling-avatar-v2.glb', 'sha256': sha(glb),
        'sourceAsset': 'asl_animations/original_words_v1/fingerspelling-avatar.glb', 'sourceSha256': SOURCE_SHA256,
        'status': 'UNREVIEWED_AUTHORED_V2',
        'source': 'Authored 2026-11-25 from explicit per-letter joint specs (tools/avatar_signs_v2); rig and mesh of '
                  'the resident avatar unchanged; every v1 action kept',
        'references': ['https://www.lifeprint.com/asl101/fingerspelling/abc.htm',
                       'https://www.lifeprint.com/asl101/pages-signs/w/what.htm',
                       'https://www.lifeprint.com/asl101/pages-signs/w/where.htm',
                       'https://www.lifeprint.com/asl101/pages-signs/w/when.htm',
                       'https://www.lifeprint.com/asl101/pages-signs/w/who.htm',
                       'https://www.lifeprint.com/asl101/pages-signs/w/why.htm',
                       'https://www.lifeprint.com/asl101/pages-signs/h/how.htm'],
        'letters': letters, 'words': words,
        'thumbMissMm': author.report,
    }
    if words_v3:
        manifest['fixesV3'] = fixes
    json.dump(manifest, open(os.path.join(out_dir, 'fingerspelling-avatar-v2.json'), 'w', encoding='utf-8'), indent=1)
    print(f'{path}: {len(glb) / 2**20:.1f} MB, {len(letters)} letters, {len(words)} words, sha {sha(glb)[:12]}')
    print('thumb miss (mm):', author.report)
    if preview:
        keep = {l['animationName'] for l in letters} | {l['fallbackAnimationName'] for l in letters}
        keep |= {w['animationName'] for w in words} | {w['fallbackAnimationName'] for w in words}
        keep.add('SIGN_RELAXED_NEUTRAL')
        small = Appender(app.gltf, bytes(app.bin))
        small.gltf['animations'] = [a for a in small.gltf['animations'] if a['name'] in keep]
        open(os.path.join(out_dir, 'preview.glb'), 'wb').write(small.glb())
    return manifest


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    only = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--only=')), None)
    main(args[0], '--preview' in sys.argv, only.split(',') if only else None, '--words' in sys.argv)

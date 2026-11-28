"""Inventory of every avatar clip the app can play, per character, for the audit viewer.

  python -I tools/avatar_audit/inventory.py <data dir>     -> <data dir>/inventory.json

Original character (default; Text-to-ASL, SIGN IT replies, two-device receiver): one GLB holds every clip
(fingerspelling-avatar-v2.glb when avatarSignsV2 is built, else fingerspelling-avatar.glb). Letters and the six
WH-question words are v2 when the flag is on; the v1 clips they replace are listed as "replaced" for comparison.
New character (Settings option): asl_animations/vnext/shared-alphabet.glb (meshopt + KTX2, its own rig).
"""
import json
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.path.join(REPO, 'android', 'app', 'src')
OW = os.path.join(SRC, 'aslOriginalWords', 'assets', 'asl_animations', 'original_words_v1')
V2 = os.path.join(SRC, 'avatarSignsV2', 'assets', 'asl_animations', 'original_words_v1')
VNEXT = os.path.join(SRC, 'aslAlphabet', 'assets', 'asl_animations', 'vnext')
LIFEPRINT = 'https://www.lifeprint.com/asl101/pages-signs/{0}/{1}.htm'


def load(path):
    return json.load(open(path, encoding='utf-8'))


def ref(word):
    w = word.split()[0].lower().strip("'")
    return LIFEPRINT.format(w[0], w) if w and w[0].isalpha() else ''


def main(out_dir):
    main_manifest = load(os.path.join(SRC, 'main', 'assets', 'asl_animations', 'manifest.json'))
    aliases = {c['id']: c['aliases'] for c in main_manifest['clips']}
    batch = load(os.path.join(OW, 'manifest.json'))
    for c in batch['newClips']:
        aliases.setdefault(c['id'], c.get('aliases', []))
    resident = load(os.path.join(OW, 'resident-avatar.json'))
    spelling = load(os.path.join(OW, 'fingerspelling-avatar.json'))
    durations = spelling.get('durationOverridesMs', {})
    has_v2 = os.path.exists(os.path.join(V2, 'fingerspelling-avatar-v2.json'))
    v2 = load(os.path.join(V2, 'fingerspelling-avatar-v2.json')) if has_v2 else {'letters': [], 'words': []}
    v2_words = {w['id']: w for w in v2['words']}
    glb = ('/android/app/src/avatarSignsV2/assets/asl_animations/original_words_v1/fingerspelling-avatar-v2.glb'
           if has_v2 else '/android/app/src/aslOriginalWords/assets/asl_animations/original_words_v1/fingerspelling-avatar.glb')
    clips = []

    def add(character, kind, key, words, animation, duration, status, note=''):
        clips.append({'key': f'{character}:{animation}', 'character': character, 'type': kind, 'id': key,
                      'words': words, 'animation': animation, 'durationMs': duration, 'status': status,
                      'note': note, 'ref': ref(words[0]) if kind == 'word' and words else ''})

    # ---------------------------------------------------------------- Original
    for m in resident['animations']:
        words = aliases.get(m['id']) or [m['id'].replace('_', ' ')]
        dur = durations.get(m['animationName'], m['durationMs'])
        if m['id'] in v2_words:
            w = v2_words[m['id']]
            add('original', 'word', m['id'], words, w['animationName'], w['durationMs'], 'active-v2')
            add('original', 'word', m['id'], words, m['animationName'], dur, 'replaced-v1', 'v1 clip; v2 replaces it')
        else:
            add('original', 'word', m['id'], words, m['animationName'], dur, 'active')
    for w in spelling.get('wordAdditions', []):
        add('original', 'word', w['id'], w['english'], w['animationName'], durations.get(w['animationName'], w['durationMs']),
            'active', w.get('meaning', ''))
    v2_letters = {l['letter']: l for l in v2['letters']}
    for l in spelling['letters']:
        c = l['letter']
        if c in v2_letters:
            add('original', 'letter', c, [c.upper()], v2_letters[c]['animationName'], v2_letters[c]['durationMs'], 'active-v2')
            add('original', 'letter', c, [c.upper()], l['animationName'], l['durationMs'], 'replaced-v1', 'v1 clip; v2 replaces it')
        else:
            add('original', 'letter', c, [c.upper()], l['animationName'], l['durationMs'], 'active')
    add('original', 'pose', 'idle', ['(neutral)'], 'SIGN_RELAXED_NEUTRAL', 1000, 'active', 'rest pose between messages')

    # v3 fixes (build.py --words): the fixed clip becomes the live one, the clip it replaces stays for comparison
    fixes = {f['fallbackAnimationName']: f for f in v2.get('fixesV3', [])}
    for c in list(clips):
        f = fixes.get(c['animation'])
        if c['character'] == 'original' and f and c['status'] in ('active', 'active-v2'):
            clips.append(dict(c, key=f"original:{f['animationName']}", animation=f['animationName'],
                              durationMs=f['durationMs'], status='active-v3',
                              note=f"v3 {f['method']}; replaces {c['animation']}"))
            c['status'] = 'replaced-v3'
            c['note'] = 'before v3 (audit 2026-11-27); ' + c['note']

    # v4b (vocab_v4.py build, 2026-11-28 review fixes): existing clips with an elbow-only arm repair and / or non-manual
    # markers keep their names; they are tagged so the review can find them
    for u in v2.get('upgradesV4', []):
        for c in clips:
            if c['character'] == 'original' and c['animation'] == u['animationName']:
                parts = (['arms clear of the body'] if u['armRepairMm'] else []) + (['face: ' + ', '.join(u['nmm'])] if u['nmm'] else [])
                c['upgrade'] = '; '.join(parts)
                c['note'] = (c['note'] + '; ' if c['note'] else '') + 'v4b: ' + c['upgrade']
    REWORKED = {'after', 'agree', 'also', 'last', 'careful', 'ix'}  # rebuilt after the v4 review

    # vocabulary v4 (vocab_v4.py build): new authored signs, added to the same GLB
    for w in v2.get('wordsV4', []):
        add('original', 'word', w['id'], w['english'], w['animationName'], w['durationMs'], 'active-v4',
            f"new v4 ({' '.join(w['gloss'])}): {w['meaning']}")
        clips[-1]['ref'] = w['reference']
        clips[-1]['phase'] = w.get('phase', 1)
        parts = (['reworked after your review'] if w['id'] in REWORKED else []) +             (['arms clear of the body'] if w.get('armRepairMm') else []) + (['face: ' + ', '.join(w['nmm'])] if w.get('nmm') else [])
        if parts:
            clips[-1]['upgrade'] = '; '.join(parts)
            clips[-1]['note'] += '; v4b: ' + clips[-1]['upgrade']

    # ---------------------------------------------------------------- New
    vnext = load(os.path.join(VNEXT, 'manifest.json'))
    for c in vnext['clips'] + vnext['newClips']:
        words = c.get('aliases') or aliases.get(c['id']) or [c['id']]
        kind = 'letter' if len(c['id']) == 1 else 'word'
        add('new', kind, c['id'], [w.upper() for w in words] if kind == 'letter' else words,
            c['animationName'], c['durationMs'], 'active')
    for c in vnext['letters']:
        add('new', 'letter', c['id'][-1], [c['displayText']], c['animationName'], c['durationMs'], 'active')
    idle = vnext.get('idle')
    if idle:
        add('new', 'pose', 'idle', ['(neutral)'], idle['animationName'], idle['durationMs'], 'active', 'idle loop')

    inventory = {
        'characters': {
            'original': {'label': 'Original (default)', 'glb': glb, 'rig': 'mixamo', 'decoders': False,
                         'neutral': 'SIGN_RELAXED_NEUTRAL', 'v2': has_v2},
            'new': {'label': 'New (Settings option)', 'glb': '/android/app/src/aslAlphabet/assets/asl_animations/vnext/shared-alphabet.glb',
                    'rig': 'ue', 'decoders': True, 'neutral': idle['animationName'] if idle else None},
        },
        'clips': clips,
    }
    os.makedirs(out_dir, exist_ok=True)
    json.dump(inventory, open(os.path.join(out_dir, 'inventory.json'), 'w', encoding='utf-8'), indent=1)
    by = {}
    for c in clips:
        k = (c['character'], c['type'], c['status'])
        by[k] = by.get(k, 0) + 1
    print(len(clips), 'clips;', ', '.join(f'{a}/{b}/{s}: {n}' for (a, b, s), n in sorted(by.items())))


if __name__ == '__main__':
    main(sys.argv[1])

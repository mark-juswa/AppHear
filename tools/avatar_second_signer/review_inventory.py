"""Review inventory for the audit tool: the Original and a second signer side by side (character menu).

    python -I tools/avatar_audit/inventory.py <data dir>                      (the Original's inventory first)
    python -I tools/avatar_second_signer/review_inventory.py <data dir> [signer]

Keeps the Original's live clips (replaced versions dropped) and puts the signer in the 'new' slot (the rejected
MetaHuman character is not reviewed): one entry per clip the signer has, with the Original's English words and
reference, plus the signs still in review for the Original (phase-5a build manifest). Reviews and check results go
to this data dir only.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
REVIEW_JSON = os.environ.get('ORIGINAL_REVIEW_GLB', 'I:/AppHear-AvatarVocabV4/approved-p7/fingerspelling-avatar-v2.glb')[:-4] + '.json'  # read only
LABELS = {'rb_m': 'Rocketbox M (second signer)'}


def main(data, signer='rb_m'):
    path = os.path.join(data, 'inventory.json')
    inv = json.load(open(path, encoding='utf-8'))
    base = f'android/app/src/avatarSigners/assets/asl_animations/signers/{signer}/signer-{signer}'
    man = json.load(open(os.path.join(REPO, base + '.json'), encoding='utf-8'))
    have = {c['animationName']: c for c in man['clips']}
    gate = json.load(open('I:/AppHear-SecondSigner/rb_m/work/gate.json', encoding='utf-8'))['profile']['auditK']
    orig = [c for c in inv['clips'] if c['character'] == 'original' and not c['status'].startswith('replaced')]
    seen = {c['animation'] for c in orig}
    for w in json.load(open(REVIEW_JSON, encoding='utf-8'))['wordsV4']:   # phase 4 / 5a: in review for the Original
        if w['animationName'] not in seen:
            orig.append({'key': f"original:{w['animationName']}", 'character': 'original', 'type': 'word',
                         'id': w['id'], 'words': w['english'], 'animation': w['animationName'],
                         'durationMs': w['durationMs'], 'status': 'in-review-v4',
                         'note': f"phase {w.get('phase')} (your review is pending): {w['meaning']}",
                         'ref': w['reference']})
    for c in orig:
        c['status'] = c['status'] if c['status'] != 'active' else 'active-v1'
    new = []
    for c in orig:
        s = have.get(c['animation'])
        if not s:
            continue
        e = dict(c, key=f"new:{c['animation']}", character='new', durationMs=s['durationMs'],
                 status=f"{signer}-{s['method']}",
                 note=f"{LABELS.get(signer, signer)}: {s['method']} ({'keys re-solved' if s['method'] == 'authored' else 'rotation clip, hand paths re-aimed'})"
                      + (f"; exception: {s['gateExceptions']}" if s.get('gateExceptions') else ''))
        new.append(e)
    inv['characters'] = {
        'original': inv['characters']['original'],
        'new': {'label': LABELS.get(signer, signer), 'glb': '/' + base + '.glb', 'rig': 'mixamo', 'decoders': False,
                'neutral': 'SIGN_RELAXED_NEUTRAL', 'bodyScale': {'torso': gate['torso'], 'head': gate['head']}},
    }
    inv['characters']['original']['label'] = 'Original (default)'
    inv['clips'] = orig + new
    inv['refused'] = man['refused']
    json.dump(inv, open(path, 'w', encoding='utf-8'), indent=1)
    print(len(orig), 'Original clips,', len(new), f'{signer} clips,', len(man['refused']), 'refused (fingerspelled)')


if __name__ == '__main__':
    main(sys.argv[1], *(sys.argv[2:3]))

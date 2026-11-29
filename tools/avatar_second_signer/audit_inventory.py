"""Audit-tool inventory for a pilot signer GLB (tools/avatar_audit runs its model-viewer checks on it).

    python -I tools/avatar_second_signer/audit_inventory.py <pilot.glb> <audit data dir> [<pilot gate.json>]

Copies the GLB into the data dir (served as /data/...) and writes inventory.json with one character (key
'original', so the tool's metrics_original.json in THIS data dir holds the results; the vocabulary session's audit
data is never touched).
"""
import json
import os
import shutil
import sys


def main(glb, data, gate_json=None):
    os.makedirs(data, exist_ok=True)
    name = os.path.basename(glb)
    shutil.copyfile(glb, os.path.join(data, name))
    man = json.load(open(glb[:-4] + '.json', encoding='utf-8'))
    clips = [{'key': f"original:{c['animationName']}", 'character': 'original', 'type': 'word', 'id': c['id'],
              'words': [c['id'].replace('_', ' ')], 'animation': c['animationName'], 'durationMs': c['durationMs'],
              'status': 'pilot', 'note': f"second signer pilot ({man['signer']})", 'ref': ''} for c in man['clips']]
    clips.append({'key': 'original:SIGN_RELAXED_NEUTRAL', 'character': 'original', 'type': 'pose', 'id': 'idle',
                  'words': ['(neutral)'], 'animation': 'SIGN_RELAXED_NEUTRAL', 'durationMs': 1000, 'status': 'pilot',
                  'note': 'rest pose', 'ref': ''})
    inv = {'characters': {'original': {'label': f"Pilot signer {man['signer']}", 'glb': f'/data/{name}',
                                       'rig': 'mixamo', 'decoders': False, 'neutral': 'SIGN_RELAXED_NEUTRAL', 'v2': True}},
           'clips': clips}
    if gate_json:   # the signer's measured torso / head scale (signer_profile auditK) for the audit volumes
        k = json.load(open(gate_json, encoding='utf-8'))['profile']['auditK']
        inv['characters']['original']['bodyScale'] = {'torso': k['torso'], 'head': k['head']}
    json.dump(inv, open(os.path.join(data, 'inventory.json'), 'w', encoding='utf-8'), indent=1)
    print(len(clips), 'clips ->', os.path.join(data, 'inventory.json'))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)

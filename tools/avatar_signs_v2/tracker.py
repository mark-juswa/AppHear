"""Audit resolution tracker for the v3 word fixes: before / after metrics per clip + the issues each one had.

  python -I tools/avatar_signs_v2/tracker.py <built v2 GLB> <built v2 manifest> <reviews.json> <out.md> [<out.csv>]

Metrics (both hands, worst of the two), measured on the clip as the app plays it:
  shake   = mean wrist jitter above 7 Hz (mm): what is left after removing the signing motion (< 5 Hz)
  bend    = largest hand-to-forearm angle (deg); the bind pose is 18, anything past ~90 looks broken
  twist   = largest sideways rotation of a finger PIP/DIP hinge (deg); real fingers have ~0
  flip    = largest hand rotation between two frames at 30 fps (deg)
"""
import csv
import json
import os
import sys

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import load_glb, Rig  # noqa: E402
import cleanup as C  # noqa: E402

SOURCE = 'android/app/src/aslOriginalWords/assets/asl_animations/original_words_v1/fingerspelling-avatar.glb'


def metrics(gltf, binary, rig, name):
    t, Q, _ = C.sample(gltf, binary, rig, name)
    n = len(t)
    out = {'shake': 0.0, 'bend': 0.0, 'twist': 0.0, 'flip': 0.0}
    for side in ('Right', 'Left'):
        h = f'{side}Hand'
        wr, wp = C.fk(rig, Q, n, [h])
        W = wp[h]
        sm = C.lowpass(W, 7.0)  # signing motion lives below ~5 Hz; what is left above 7 Hz is jitter
        out['shake'] = max(out['shake'], float(np.linalg.norm(W - sm, axis=1).mean() * 1000))
        a = np.sum(wr[f'{side}ForeArm'].apply([0, 1, 0]) * wr[h].apply([0, 1, 0]), 1)
        out['bend'] = max(out['bend'], float(np.degrees(np.arccos(np.clip(a, -1, 1))).max()))
        if n > 1:
            out['flip'] = max(out['flip'], float(np.degrees((wr[h][1:] * wr[h][:-1].inv()).magnitude()).max()))
        for f in C.FINGERS:
            for j in (2, 3):
                b = f'{side}Hand{f}{j}'
                if b not in Q:
                    continue
                rel = (R.from_quat(np.tile(rig.rest_r[rig.index[b]], (n, 1))).inv() * R.from_quat(Q[b])).as_quat()
                _, sw = C._twist(rel, 0)
                out['twist'] = max(out['twist'], float(np.degrees(R.from_quat(sw).magnitude()).max()))
    return {k: round(v, 1) for k, v in out.items()}


def main(glb, manifest_path, reviews_path, out_md, out_csv=None):
    src_g, src_b = load_glb(SOURCE)
    src_rig = Rig(src_g, src_b)
    new_g, new_b = load_glb(glb)
    new_rig = Rig(new_g, new_b)
    v2_g, v2_b = new_g, new_b  # the v2 GLB also holds the *_V2 actions the v3 ones replace
    manifest = json.load(open(manifest_path, encoding='utf-8'))
    reviews = {v['animation']: v for v in json.load(open(reviews_path, encoding='utf-8')).values()}
    rows = []
    for f in manifest['fixesV3']:
        old, new = f['fallbackAnimationName'], f['animationName']
        g, b, rg = (v2_g, v2_b, new_rig) if old.endswith('_V2') else (src_g, src_b, src_rig)
        before = metrics(g, b, rg, old)
        after = metrics(new_g, new_b, new_rig, new)
        rv = reviews.get(old, {})
        r3 = reviews.get(new, {})  # the user's review of the first v3 build
        n3 = (r3.get('notes') or '').strip().replace('\n', ' ')
        rows.append({'clip': old, 'v3': new, 'method': f['method'], 'verdict': rv.get('verdict', ''),
                     'v3verdict': r3.get('verdict') or ('(tags only)' if r3 else 'not reviewed'),
                     'v3notes': '; '.join(r3.get('tags', [])) + (' -- ' + n3 if n3 else ''),
                     'kept': bool(f.get('kept')),
                     'tags': '; '.join(rv.get('tags', [])), 'notes': (rv.get('notes') or '').strip().replace('\n', ' '),
                     'before': before, 'after': after, 'durationMs': f['durationMs']})
    # status: what the fix covers and what still needs your eyes
    for r in rows:
        a = r['after']
        ok_metrics = a['shake'] < 1.5 and a['bend'] < 95 and a['twist'] < 5 and a['flip'] < 30
        recog = any(k in r['notes'].lower() for k in ('cannot say', "can't", 'can say', 'limited', 'not this', 'redo',
                                                        'major', 'restart', 'wrong'))
        if r['kept']:
            r['status'] = 'approved in the v3 review (unchanged)'
        elif not ok_metrics:
            r['status'] = 'partial: metric still high'
        elif r['v3verdict'] != 'not reviewed':
            r['status'] = f"reworked after the v3 review ({r['method']}) - review again"
        elif r['method'] == 'authored':
            r['status'] = 'resolved (re-authored) - review'
        elif recog:
            r['status'] = 'partial: motion fixed, sign shape is the capture - review'
        else:
            r['status'] = 'resolved (cleaned) - review'
    hdr = ('| Clip | Your verdict | v3 review | Fix | Shake mm | Wrist bend deg | Finger twist deg | Hand flip deg | Status |\n'
           '|---|---|---|---|---|---|---|---|---|\n')
    lines = []
    for r in sorted(rows, key=lambda r: r['clip']):
        b, a = r['before'], r['after']
        lines.append(f"| {r['clip'][5:]} | {r['verdict']} | {r['v3verdict']} | {r['method']} | {b['shake']:.1f} -> {a['shake']:.1f} | "
                     f"{b['bend']:.0f} -> {a['bend']:.0f} | {b['twist']:.0f} -> {a['twist']:.0f} | "
                     f"{b['flip']:.0f} -> {a['flip']:.0f} | {r['status']} |")
    med = lambda key, when: float(np.median([r[when][key] for r in rows]))
    mx = lambda key, when: float(np.max([r[when][key] for r in rows]))
    summary = (f"{len(rows)} clips: {sum(r['method'] == 'authored' for r in rows)} re-authored, "
               f"{sum(r['method'] == 'cleaned' for r in rows)} cleaned.\n\n"
               '| Metric | Before (median / worst) | After (median / worst) |\n|---|---|---|\n' +
               '\n'.join(f"| {k} | {med(k, 'before'):.1f} / {mx(k, 'before'):.0f} | {med(k, 'after'):.1f} / {mx(k, 'after'):.0f} |"
                         for k in ('shake', 'bend', 'twist', 'flip')) + '\n\n' +
               '| Status | Clips |\n|---|---|\n' +
               '\n'.join(f'| {s} | {sum(r["status"] == s for r in rows)} |' for s in sorted({r['status'] for r in rows})))
    open(out_md, 'w', encoding='utf-8').write(
        '# Avatar words v3: audit resolution tracker\n\nGenerated by `tools/avatar_signs_v2/tracker.py` from the built GLB '
        '(metrics measured on the clips as the app plays them; see the script header for definitions).\n\n'
        + summary + '\n\n## Per clip\n\n' + hdr + '\n'.join(lines) + '\n')
    if out_csv:
        with open(out_csv, 'w', newline='', encoding='utf-8') as fh:
            w = csv.writer(fh)
            w.writerow(['clip', 'v3', 'method', 'verdict', 'tags', 'notes', 'v3_review', 'v3_notes', 'status'] +
                       [f'{p}_{k}' for p in ('before', 'after') for k in ('shake', 'bend', 'twist', 'flip')])
            for r in rows:
                w.writerow([r['clip'], r['v3'], r['method'], r['verdict'], r['tags'], r['notes'], r['v3verdict'],
                            r['v3notes'], r['status']] +
                           [r[p][k] for p in ('before', 'after') for k in ('shake', 'bend', 'twist', 'flip')])
    print(summary)


if __name__ == '__main__':
    main(*sys.argv[1:])

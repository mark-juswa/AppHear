"""Builds the v2 letter and question clips as keyframe timelines on the resident rig."""
import numpy as np

from rig import qnorm, qslerp, qaxis, qmul, qrot
from pose import Arm, Hand, FINGERS
import letters as L

FPS = 30
VERSION_SUFFIX = '_V2'


def ease(x):
    x = float(np.clip(x, 0, 1))
    return x * x * (3 - 2 * x)


def blend(a, b, w):
    """Per-joint slerp between two pose dicts (missing joints taken from the other pose)."""
    out = {}
    for k in set(a) | set(b):
        if k in a and k in b:
            out[k] = qslerp(a[k], b[k], w)
        else:
            out[k] = a.get(k, b.get(k))
    return out


def hand_joints(side='Right'):
    names = [f'{side}Hand{f}{j}' for f in FINGERS for j in (1, 2, 3)]
    return names + [f'{side}HandThumb{j}' for j in (1, 2, 3)]


class Author:
    def __init__(self, rig):
        self.rig = rig
        self.hand = {'Right': Hand(rig, 'Right'), 'Left': Hand(rig, 'Left')}
        self.arm = {'Right': Arm(rig, 'Right'), 'Left': Arm(rig, 'Left')}
        self.neutral = {rig.names[i]: rig.base_r[i] for i in range(len(rig.nodes))}
        self._shape_cache = {}
        self.report = {}

    # ---------------------------------------------------------- handshapes
    def handshape(self, finger_spec, thumb, side='Right', key=None):
        """Finger + thumb local rotations. `thumb`: hand-frame tip target, callable(points) or None (relaxed)."""
        if key and (key, side) in self._shape_cache:
            return self._shape_cache[(key, side)]
        H = self.hand[side]
        pose = H.fingers(finger_spec)
        err = 0.0
        if thumb is not None:
            pts, _ = H.local_points(pose)
            if side == 'Left':  # targets are written for the right hand: rename joints, mirror X
                pts_r = {k.replace('Left', 'Right'): v * np.array([-1, 1, 1]) for k, v in pts.items()}
                tgt = thumb(pts_r) if callable(thumb) else np.asarray(thumb, float)
                tgt = np.asarray(tgt) * np.array([-1, 1, 1])
            else:
                tgt = thumb(pts) if callable(thumb) else np.asarray(thumb, float)
            pose, err = H.thumb_ik(pose, tgt)
        if key:
            self.report[f'{key}/{side}'] = round(err * 1000, 1)  # mm thumb miss
            self._shape_cache[(key, side)] = pose
        return pose

    def letter_shape(self, letter):
        spec = L.LETTERS[letter]
        return self.handshape(spec['f'], spec['thumb'], key=f'letter_{letter}')

    def place(self, pose, wrist, finger_dir, palm_dir, side='Right', pole=None):
        kw = {} if pole is None else {'pole': pole}
        return self.arm[side].solve(pose, wrist, finger_dir, palm_dir, **kw)

    # ---------------------------------------------------------- letters
    def letter_frames(self, letter):
        spec = L.LETTERS[letter]
        shape = self.letter_shape(letter)
        wrist = np.array(spec.get('wrist', L.WRIST), float)
        fdir = np.array(spec.get('dir', L.UP), float)
        pdir = np.array(spec.get('palm', L.PALM_FWD), float)
        relaxed = {k: self.neutral[k] for k in hand_joints()}
        loose = blend(relaxed, shape, 0.7)

        def frame(t_shape, wrist_pos, f=fdir, p=pdir):
            hand = blend(loose, shape, t_shape)
            base = dict(self.neutral)
            base.update(hand)
            return self.place(base, wrist_pos, f, p, pole=spec.get('pole'))

        frames = []
        if letter == 'J':
            # I-hand; the little finger draws a J: down, then hooks toward the signer's left while the palm
            # turns from the viewer toward the signer.
            dur = 1.5
            for k in range(int(dur * FPS) + 1):
                t = k / FPS
                s = ease((t - 0.25) / 0.85)
                down = 0.10 * ease(s / 0.62)
                hook = ease((s - 0.5) / 0.5)
                w = wrist + np.array([0.01 * hook, -down + 0.025 * hook, -0.015 * hook])
                ang = 95 * ease((s - 0.3) / 0.7)  # palm turns toward the signer as the hook is drawn
                p = qrot(qaxis([0, 1, 0], ang), pdir)
                f = np.array(fdir) + np.array([0.15 * hook, 0, 0])
                frames.append((t, frame(ease(t / 0.18), w, f, p)))
            return frames, dur
        if letter == 'Z':
            # index draws a Z as the signer sees it: top stroke to the signer's right (-X), diagonal back
            # down to the left, bottom stroke to the right.
            dur = 1.75
            W, Hh = 0.10, 0.09
            pts = [(+W / 2, +Hh / 2), (-W / 2, +Hh / 2), (+W / 2, -Hh / 2), (-W / 2, -Hh / 2)]
            seg = [(0.25, 0.55), (0.62, 0.98), (1.05, 1.35)]

            def path(t):
                if t <= seg[0][0]:
                    return pts[0]
                for i, (a, b) in enumerate(seg):
                    if t <= b:
                        e = ease((t - a) / (b - a)) if t >= a else 0.0
                        return tuple(np.add(pts[i], np.multiply(np.subtract(pts[i + 1], pts[i]), e)))
                    if i + 1 < len(seg) and t < seg[i + 1][0]:
                        return pts[i + 1]
                return pts[-1]
            for k in range(int(dur * FPS) + 1):
                t = k / FPS
                x, y = path(t)
                frames.append((t, frame(ease(t / 0.18), wrist + np.array([x, y, 0.0]))))
            return frames, dur
        dur = 0.9
        for k in range(int(dur * FPS) + 1):
            t = k / FPS
            settle = 0.004 * ease((t - 0.2) / 0.7)  # a tiny forward settle keeps the hold alive, not frozen
            frames.append((t, frame(ease(t / 0.18), wrist + np.array([0, 0.0, settle]))))
        return frames, dur

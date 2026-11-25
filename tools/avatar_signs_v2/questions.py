"""WH-question signs WHAT, WHERE, WHEN, WHO, WHY, HOW (right-handed signer) with the WH-question face.

References (Lifeprint / ASL University, read 2026-11-25):
  WHAT  two relaxed 5-hands, palms up, move slightly forward and to the sides; WH face, head forward a bit
  WHERE 1-hand, pivots side to side a couple of times from wrist and elbow (not the finger); brows down
  WHEN  left index up (palm right); right index circles clockwise around it and ends tip to tip
  WHO   L-hand, thumb tip on the chin, index bends twice
  WHY   fingers at the forehead, move forward and down changing to Y, palm facing the signer
  HOW   curved hands, palms down/back, backs of the fingers together; roll forward to palms-up cups
Every clip starts and ends in the relaxed neutral pose (word clips are hard-cut by the player).
"""
import numpy as np

from rig import qaxis, qinv, qmul, qnorm, qrot, frame_q
from clips import FPS, ease, blend, hand_joints

# ----------------------------------------------------------------- face
WH_FACE = {'browDownLeft': 0.75, 'browDownRight': 0.75, 'eyeSquintLeft': 0.25, 'eyeSquintRight': 0.25,
           'browInnerUp': 0.0, 'mouthPressLeft': 0.15, 'mouthPressRight': 0.15}

RELAXED5 = {'Index': (8, 12, 6, 10), 'Middle': (8, 14, 8, 2), 'Ring': (10, 16, 8, -8), 'Pinky': (12, 16, 8, -16)}
ONE = {'Index': (0, 2, 1), 'Middle': (80, 98, 58), 'Ring': (80, 98, 58), 'Pinky': (80, 98, 58)}
L_HAND = {'Index': (0, 2, 1, 2), 'Middle': (80, 98, 58), 'Ring': (80, 98, 58), 'Pinky': (80, 98, 58)}
FLAT = {'Index': (8, 8, 4, 0), 'Middle': (8, 8, 4, 0), 'Ring': (8, 8, 4, 0), 'Pinky': (8, 8, 4, 0)}
Y_HAND = {'Index': (80, 98, 58), 'Middle': (80, 98, 58), 'Ring': (80, 98, 58), 'Pinky': (0, 2, 1, -14)}
CURVED = {'Index': (48, 46, 24, 0), 'Middle': (48, 46, 24), 'Ring': (50, 46, 24), 'Pinky': (52, 46, 24)}
CUP = {'Index': (34, 38, 20, 2), 'Middle': (34, 40, 20), 'Ring': (36, 40, 20), 'Pinky': (38, 40, 20, -2)}


def thumb_on_middle(p):
    return p['RightHandMiddle3'] + np.array([0.010, 0.012, 0.018])


def thumb_out(p):
    return np.array([0.100, 0.066, 0.024])


def thumb_beside_index(p):
    return p['RightHandIndex2'] + np.array([0.022, -0.012, -0.004])


def thumb_on_ring(p):
    return p['RightHandRing3'] + np.array([0.006, 0.006, 0.020])


class Q:
    def __init__(self, author):
        self.a = author
        self.rig = author.rig
        self.mesh_points()

    def mesh_points(self):
        from render import Mesh
        mesh = Mesh(self.rig.gltf, self.rig.binary)
        v = mesh.skin(self.rig, {})
        front = v[(np.abs(v[:, 0]) < 0.02)]
        face = front[(front[:, 1] > 1.40) & (front[:, 1] < 1.80)]
        chin_zone = face[(face[:, 1] > 1.44) & (face[:, 1] < 1.53)]
        # chin: the most forward point of the lower face below the mouth
        lower = chin_zone[chin_zone[:, 1] < 1.505]
        self.chin = lower[np.argmax(lower[:, 2])].copy()
        brow = face[(face[:, 1] > 1.63) & (face[:, 1] < 1.70)]
        self.forehead = brow[np.argmax(brow[:, 2])].copy()

    # ------------------------------------------------------------- building blocks
    def shape(self, spec, thumb, side='Right', key=None):
        return self.a.handshape(spec, thumb, side, key)

    def hand_w(self, f, p, side='Right'):
        m = np.array([1, 1, 1.0]) if side == 'Right' else np.array([-1, 1, 1.0])
        return frame_q([0, 1, 0], [0, 0, 1], np.asarray(f) * m, np.asarray(p) * m)

    def wrist_for(self, shape, point, f, p, target, side='Right'):
        """Wrist position putting hand joint `point` (e.g. 'RightHandIndex4') at world `target` (right-side coords)."""
        H = self.a.hand[side]
        pts, _ = H.local_points(shape)
        name = point if side == 'Right' else point.replace('Right', 'Left')
        m = np.array([1, 1, 1.0]) if side == 'Right' else np.array([-1, 1, 1.0])
        off = qrot(self.hand_w(f, p, side), pts[name])
        return (np.asarray(target) * m - off) * m  # returned in right-side coordinates (solve mirrors it)

    def arm(self, pose, side, wrist, f, p, shape, pole=None):
        pose = dict(pose)
        pose.update(shape)
        return self.a.place(pose, wrist, f, p, side, pole)

    def world_rotate(self, pose, bone, axis, deg):
        rig = self.rig
        wr, _ = rig.world(pose)
        i = rig.index[bone]
        pw = wr[rig.parent[i]]
        r = qaxis(axis, deg)
        local = pose.get(bone, rig.base_r[i])
        pose[bone] = qnorm(qmul(qmul(qinv(pw), qmul(r, pw)), local))
        return pose

    def attitude(self, pose, k, head_fwd=6.0, shrug=0.0):
        """WH-question attitude: head slightly forward/down, optional shoulder raise; k in 0..1."""
        if k <= 0:
            return pose
        self.world_rotate(pose, 'Neck', [1, 0, 0], head_fwd * 0.5 * k)
        self.world_rotate(pose, 'Head', [1, 0, 0], head_fwd * 0.5 * k)
        if shrug:
            self.world_rotate(pose, 'RightShoulder', [0, 0, 1], -shrug * k)
            self.world_rotate(pose, 'LeftShoulder', [0, 0, 1], shrug * k)
        return pose

    def face(self, k):
        w = np.zeros(len(self.mesh_names()))
        for n, v in WH_FACE.items():
            w[self.mesh_names().index(n)] = v * k
        return w

    def mesh_names(self):
        return self.rig.gltf['meshes'][0]['extras']['targetNames']

    # ------------------------------------------------------------- timeline
    def run(self, sign_pose, dur, enter=0.42, leave=0.38, hold_face=True, head_fwd=6.0, shrug=0.0):
        """sign_pose(t_rel) -> pose during the sign (t_rel from 0 to dur). Adds a neutral approach and return."""
        neutral = self.a.neutral
        total = enter + dur + leave
        frames, weights = [], []
        first, last = sign_pose(0.0), sign_pose(dur)
        hands = set(hand_joints('Right')) | set(hand_joints('Left'))
        for k in range(int(round(total * FPS)) + 1):
            t = min(k / FPS, total)
            if t < enter:
                a_arm = ease(t / enter)  # arm first, hand shape forms during the second half
                a_hand = ease((t - enter * 0.35) / (enter * 0.65))
                pose = {n: (blend({n: neutral[n]}, {n: q}, a_hand if n in hands else a_arm)[n]) for n, q in first.items()}
                fk = a_arm
            elif t <= enter + dur:
                pose = dict(sign_pose(t - enter))
                fk = 1.0
            else:
                r = (t - enter - dur) / leave
                a_arm = 1 - ease(r)
                a_hand = 1 - ease(r / 0.6)
                pose = {n: (blend({n: neutral[n]}, {n: q}, a_hand if n in hands else a_arm)[n]) for n, q in last.items()}
                fk = 1 - ease(r / 0.8)
            pose = self.attitude(pose, fk, head_fwd, shrug)
            frames.append((t, pose))
            weights.append((t, self.face(fk)))
        return frames, weights, total

    # ------------------------------------------------------------- signs
    def what(self):
        sr = self.shape(RELAXED5, thumb_out, 'Right', 'q_relaxed5')
        sl = self.shape(RELAXED5, thumb_out, 'Left', 'q_relaxed5')
        palm = (0.18, 1.0, 0.05)
        fdir = (-0.3, 0.05, 1.0)

        def pose(t):
            out = ease(t / 0.45)  # forward and to the sides
            shake = 0.012 * np.sin(2 * np.pi * (t - 0.45) / 0.36) * ease((t - 0.45) / 0.1) if t > 0.45 else 0.0
            w = np.array([-0.09 - 0.05 * out + shake, 1.165 + 0.01 * out, 0.29 + 0.07 * out])
            p = dict(self.a.neutral)
            p = self.arm(p, 'Right', w, fdir, palm, sr, pole=(-0.5, -0.8, -0.1))
            p = self.arm(p, 'Left', w * [1, 1, 1], fdir, palm, sl, pole=(-0.5, -0.8, -0.1))
            return p
        return self.run(pose, 1.25, shrug=4.0, head_fwd=8.0)

    def where(self):
        s = self.shape(ONE, thumb_on_middle, 'Right', 'q_one')

        def pose(t):
            # two side-to-side pivots from wrist and elbow; the finger stays straight
            ph = np.sin(2 * np.pi * t / 0.5) * ease(t / 0.12) * (1 - ease((t - 0.88) / 0.12))
            f = qrot(qaxis([0, 0, 1], 16 * ph), (-0.08, 1.0, 0.12))
            w = np.array([-0.19 - 0.018 * ph, 1.31, 0.26])
            p = dict(self.a.neutral)
            return self.arm(p, 'Right', w, f, (0.15, 0.0, 1.0), s)
        return self.run(pose, 1.0)

    def when(self):
        sr = self.shape(ONE, thumb_on_middle, 'Right', 'q_one')
        sl = self.shape(ONE, thumb_on_middle, 'Left', 'q_one')
        # left: index up, palm facing right (toward -X)
        lf, lp = (0.05, 1.0, 0.1), (0.95, 0.0, 0.3)  # right-side coords; mirrored for the left hand
        lw = np.array([-0.05, 1.06, 0.30])           # left wrist at +0.045 (mirrored)
        pl = self.arm(dict(self.a.neutral), 'Left', lw, lf, lp, sl, pole=(-0.4, -0.85, -0.2))
        tip_l = self.rig.world(pl)[1][self.rig.index['LeftHandIndex4']]
        rf, rp = (0.5, -0.65, 0.5), (0.3, -0.45, -0.85)
        centre = tip_l + np.array([0.0, 0.04, 0.0])
        r = 0.03

        def pose(t):
            if t < 0.15:
                tip = centre + [0, r, 0]
            elif t < 0.80:  # clockwise as the signer sees it: top -> signer's right (-X) -> bottom -> left
                th = 2 * np.pi * ease((t - 0.15) / 0.65)
                tip = centre + np.array([-r * np.sin(th), r * np.cos(th), 0.0])
            else:  # down onto the left index tip
                d = ease((t - 0.80) / 0.25)
                tip = (centre + [0, r, 0]) * (1 - d) + (tip_l + [0, 0.012, 0.004]) * d
            w = self.wrist_for(sr, 'RightHandIndex4', rf, rp, tip)
            p = dict(pl)
            return self.arm(p, 'Right', w, rf, rp, sr, pole=(-0.5, -0.8, -0.2))
        return self.run(pose, 1.3)

    def who(self):
        base = self.shape(L_HAND, thumb_out, 'Right', 'q_L')
        f, palm = (-0.05, 0.75, 0.65), (1.0, 0.0, 0.1)  # index up, palm to the signer's left, thumb toward the chin
        target = self.chin + np.array([-0.004, 0.004, 0.010])
        w = self.wrist_for(base, 'RightHandThumb4', f, palm, target)

        def pose(t):
            bend = max(0.0, np.sin(2 * np.pi * (t - 0.1) / 0.36)) if 0.1 < t < 0.82 else 0.0
            spec = dict(L_HAND)
            spec['Index'] = (30 * bend, 60 * bend, 30 * bend, 2)
            shape = self.a.hand['Right'].fingers(spec)
            shape.update({k: v for k, v in base.items() if 'Thumb' in k})
            p = dict(self.a.neutral)
            return self.arm(p, 'Right', w, f, palm, shape, pole=(-0.6, -0.75, -0.2))
        return self.run(pose, 0.95)

    def why(self):
        flat = self.shape(FLAT, (-0.002, 0.075, 0.030), 'Right', 'q_flat')
        yh = self.shape(Y_HAND, thumb_out, 'Right', 'q_Y')
        f0, p0 = (0.3, 0.85, -0.45), (0.6, -0.1, -0.8)
        f1, p1 = (0.3, 1.0, 0.05), (0.1, 0.0, -1.0)
        touch = self.forehead + np.array([-0.03, 0.0, 0.012])
        w0 = self.wrist_for(flat, 'RightHandMiddle4', f0, p0, touch)
        w1 = np.array([-0.17, 1.27, 0.33])

        def pose(t):
            m = ease((t - 0.22) / 0.55)
            shape = blend(flat, yh, ease((t - 0.3) / 0.4))
            hw = blend({'h': self.hand_w(f0, p0)}, {'h': self.hand_w(f1, p1)}, m)['h']
            f, p = qrot(hw, [0, 1, 0]), qrot(hw, [0, 0, 1])
            arc = np.array([0, 0.03, 0.04]) * np.sin(np.pi * m)  # forward and down in an arc, not a straight line
            w = w0 * (1 - m) + w1 * m + arc
            return self.arm(dict(self.a.neutral), 'Right', w, f, p, shape, pole=(-0.35, -0.9, 0.0))
        return self.run(pose, 1.05)

    def how(self):
        cr = self.shape(CURVED, thumb_beside_index, 'Right', 'q_curved')
        cl = self.shape(CURVED, thumb_beside_index, 'Left', 'q_curved')
        ur = self.shape(CUP, thumb_beside_index, 'Right', 'q_cup')
        ul = self.shape(CUP, thumb_beside_index, 'Left', 'q_cup')
        f0, p0 = (0.55, -0.6, 0.55), (0.2, -0.75, -0.6)   # fingers down toward the midline, palm down/back
        f1, p1 = (0.15, 0.3, 0.95), (0.1, 0.95, -0.3)    # rolled forward: fingers forward, palm up
        a0 = np.array([-0.018, 1.20, 0.31])              # backs of the middle fingers meet at the midline
        a1 = np.array([-0.05, 1.21, 0.37])

        def pose(t):
            m = ease((t - 0.15) / 0.6)
            hw = blend({'h': self.hand_w(f0, p0)}, {'h': self.hand_w(f1, p1)}, m)['h']
            f, p = qrot(hw, [0, 1, 0]), qrot(hw, [0, 0, 1])
            anchor = a0 * (1 - m) + a1 * m + np.array([0, 0.035, 0.02]) * np.sin(np.pi * m)
            sr, sl = blend(cr, ur, m), blend(cl, ul, m)
            pr = self.arm(dict(self.a.neutral), 'Right', self.wrist_for(sr, 'RightHandMiddle2', f, p, anchor), f, p, sr,
                          pole=(-0.55, -0.8, -0.1))
            return self.arm(pr, 'Left', self.wrist_for(sl, 'RightHandMiddle2', f, p, anchor, 'Left'), f, p, sl,
                            pole=(-0.55, -0.8, -0.1))
        return self.run(pose, 1.05)


_Q = {}


def build(author, word):
    if id(author) not in _Q:
        _Q[id(author)] = Q(author)
    return getattr(_Q[id(author)], word)()

"""Pose authoring on the resident rig: finger joint specs, thumb tip IK, two-bone arm IK.

Hand-local frame (both hands): +Y along the fingers, +Z out of the palm, +X toward the thumb for the right hand
(toward the little finger for the left hand, which is mirrored). Finger angles are anatomical degrees from a
straight finger: flex > 0 bends toward the palm, spread > 0 moves toward the thumb side.
"""
import numpy as np

from rig import qaxis, qinv, qmul, qnorm, qrot, q_between, frame_q

FINGERS = ('Index', 'Middle', 'Ring', 'Pinky')
# The bind pose fans the fingers (index +7, ring -9, pinky -15 degrees); spread specs are relative to parallel.
PARALLEL = {'Index': -7.0, 'Middle': 0.5, 'Ring': 8.5, 'Pinky': 14.5}


def _strip_x(q):
    """Remove the rotation about local X (flex) from a rest rotation; keep its small splay/roll."""
    t = qnorm([q[0], 0, 0, q[3]])
    return qnorm(qmul(q, qinv(t)))


class Hand:
    def __init__(self, rig, side='Right'):
        self.rig, self.side = rig, side
        self.sign = 1 if side == 'Right' else -1
        self.zero = {}
        for f in FINGERS:
            for j in (1, 2, 3):
                n = f'{side}Hand{f}{j}'
                self.zero[n] = _strip_x(rig.rest_r[rig.index[n]])

    def finger(self, f, mcp, pip, dip=None, spread=0.0, roll=0.0):
        """Local rotations of one finger. dip defaults to 2/3 of pip (tendon coupling)."""
        if dip is None:
            dip = pip * 2 / 3
        s, n = self.sign, f'{self.side}Hand{f}'
        # spread about the palm normal (Z): toward the thumb is -Z rotation for the right hand
        q1 = qmul(qmul(self.zero[n + '1'], qaxis([0, 1, 0], roll * s)), qaxis([0, 0, 1], -(spread + PARALLEL[f]) * s))
        return {n + '1': qmul(q1, qaxis([1, 0, 0], mcp)),
                n + '2': qmul(self.zero[n + '2'], qaxis([1, 0, 0], pip)),
                n + '3': qmul(self.zero[n + '3'], qaxis([1, 0, 0], dip))}

    def fingers(self, spec):
        """spec: {finger: (mcp, pip[, dip[, spread[, roll]]])}."""
        pose = {}
        for f in FINGERS:
            pose.update(self.finger(f, *spec[f]))
        return pose

    # ---------------------------------------------------------- hand-frame FK
    def local_points(self, pose):
        """Positions of hand joints in the hand's own frame (hand node at the origin, identity rotation)."""
        rig = self.rig
        hand = rig.index[f'{self.side}Hand']
        out, rot = {hand: np.zeros(3)}, {hand: np.array([0, 0, 0, 1.0])}
        for i in rig.order:
            p = rig.parent.get(i)
            if p in out and i not in out:
                r = pose.get(rig.names[i], rig.base_r[i])
                out[i] = out[p] + qrot(rot[p], rig.base_t[i])
                rot[i] = qnorm(qmul(rot[p], r))
        return {rig.names[i]: v for i, v in out.items()}, {rig.names[i]: v for i, v in rot.items()}

    def thumb_ik(self, pose, target, rest_weight=0.02, iters=60):
        """Thumb1 (3 dof) + Thumb2/Thumb3 (flex about local X and Z) so the tip (Thumb4) reaches `target`.

        `target` is in the hand frame. Returns the thumb rotations merged into a copy of `pose`."""
        names = [f'{self.side}HandThumb{j}' for j in (1, 2, 3)]
        base = [self.rig.base_r[self.rig.index[n]] for n in names]
        x = np.zeros(7)

        def build(x):
            p = dict(pose)
            p[names[0]] = qmul(base[0], qnorm([x[0], x[1], x[2], 1.0]))
            p[names[1]] = qmul(base[1], qmul(qaxis([1, 0, 0], np.degrees(x[3])), qaxis([0, 0, 1], np.degrees(x[4]))))
            p[names[2]] = qmul(base[2], qmul(qaxis([1, 0, 0], np.degrees(x[5])), qaxis([0, 0, 1], np.degrees(x[6]))))
            return p

        def tip(x):
            return self.local_points(build(x))[0][f'{self.side}HandThumb4']

        target = np.asarray(target, float)
        for _ in range(iters):
            e = target - tip(x)
            if np.linalg.norm(e) < 5e-4:
                break
            J = np.zeros((3, 7))
            for k in range(7):
                d = np.zeros(7)
                d[k] = 1e-4
                J[:, k] = (tip(x + d) - tip(x)) / 1e-4
            A = J.T @ J + rest_weight * np.eye(7) * 0.01
            x = x + np.linalg.solve(A, J.T @ e - rest_weight * 0.01 * x)
            x[3:] = np.clip(x[3:], -1.3, 1.3)
        return build(x), float(np.linalg.norm(target - tip(x)))


class Arm:
    def __init__(self, rig, side='Right'):
        self.rig, self.side = rig, side
        self.mirror = np.array([1.0, 1, 1]) if side == 'Right' else np.array([-1.0, 1, 1])
        i = rig.index
        self.n_arm, self.n_fore, self.n_hand = f'{side}Arm', f'{side}ForeArm', f'{side}Hand'
        self.l1 = np.linalg.norm(rig.base_t[i[self.n_fore]])
        self.l2 = np.linalg.norm(rig.base_t[i[self.n_hand]])
        # hand-local palm normal / finger direction (right: +Z palm; left mirrored by the rig itself)
        self.finger_local = np.array([0, 1.0, 0])
        self.palm_local = np.array([0, 0, 1.0]) if side == 'Right' else np.array([0, 0, 1.0])

    def solve(self, base_pose, wrist, finger_dir, palm_dir, pole=(-0.35, -0.9, -0.15), twist_share=0.6):
        """Rotations of Arm / ForeArm / Hand so the wrist reaches `wrist` (world) with the hand's fingers along
        `finger_dir` and palm facing `palm_dir` (world). Vectors are given for the RIGHT side; the left side
        mirrors X automatically."""
        rig, m = self.rig, self.mirror
        wrist, finger_dir, palm_dir, pole = (np.asarray(v, float) * m for v in (wrist, finger_dir, palm_dir, pole))
        pose = dict(base_pose)
        wr, wp = rig.world(pose)
        i = rig.index
        S = wp[i[self.n_arm]]
        d = wrist - S
        L = np.linalg.norm(d)
        L = min(L, (self.l1 + self.l2) * 0.999)
        u = d / np.linalg.norm(d)
        # elbow on the circle, toward the pole
        a = (self.l1 ** 2 - self.l2 ** 2 + L ** 2) / (2 * L)
        h = np.sqrt(max(self.l1 ** 2 - a ** 2, 0))
        pv = pole - np.dot(pole, u) * u
        pv /= np.linalg.norm(pv)
        E = S + u * a + pv * h
        W = S + u * L
        # upper arm: swing its Y onto (E - S)
        parent_r = wr[rig.parent[i[self.n_arm]]]
        arm_w = wr[i[self.n_arm]]
        arm_w2 = qmul(q_between(qrot(arm_w, [0, 1, 0]), E - S), arm_w)
        pose[self.n_arm] = qmul(qinv(parent_r), arm_w2)
        # forearm: keep its local rotation, then swing onto (W - E)
        fore_w = qmul(arm_w2, pose.get(self.n_fore, rig.base_r[i[self.n_fore]]))
        fore_w2 = qmul(q_between(qrot(fore_w, [0, 1, 0]), W - E), fore_w)
        # hand world orientation from (finger, palm) directions
        hand_w = frame_q(self.finger_local, self.palm_local, finger_dir, palm_dir)
        hand_l = qmul(qinv(fore_w2), hand_w)
        # move part of the wrist twist (about the forearm axis, local Y) into the forearm
        t = qnorm([0, hand_l[1], 0, hand_l[3]]) if abs(hand_l[1]) + abs(hand_l[3]) > 1e-9 else np.array([0, 0, 0, 1.0])
        ang = 2 * np.arctan2(t[1], t[3])
        share = qaxis([0, 1, 0], np.degrees(ang * twist_share))
        fore_w3 = qmul(fore_w2, share)
        pose[self.n_fore] = qmul(qinv(arm_w2), fore_w3)
        pose[self.n_hand] = qmul(qinv(fore_w3), hand_w)
        return pose

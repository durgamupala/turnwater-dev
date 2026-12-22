"""Finger poses and the hand-axe grip. Rest pose is a T: right fingers along -X, palm down, thumb side forward (+Z)."""
import numpy as np
from scipy.spatial.transform import Rotation as Rot
FING = ('index', 'middle', 'ring', 'pinky')
POSES = {  # knuckle, middle joint, tip flex in degrees; thumb = fold toward the fingers per joint
  'relaxed': {'index': (20, 18, 8), 'middle': (26, 22, 10), 'ring': (30, 26, 11), 'pinky': (34, 28, 12), 'thumb': (14, 8, 10)},
  'loose_fist': {'index': (48, 58, 24), 'middle': (54, 62, 26), 'ring': (58, 64, 28), 'pinky': (60, 64, 28), 'thumb': (34, 22, 22)},
  # stone grip: butt of the biface in the palm, fingers laid along its upper face and hooked over it, thumb clamped underneath
  'stone': {'index': (38, 34, 24), 'middle': (42, 36, 24), 'ring': (44, 38, 24), 'pinky': (48, 40, 24), 'thumb': (30, 10, 6)}}
AXE_SCALE = 0.2 / 0.15018   # hand_axe.glb is 0.150 m long; the game shows it at 0.2 m


def finger_locals(sk, side, kind):
    s = 1 if side == 'r' else -1; out = {}; P = POSES[kind]; G, X = sk.G0, sk.P0
    def loc(b, axis, deg):
        i = sk.ix[b]; R = G[i].T @ Rot.from_rotvec(np.asarray(axis) / np.linalg.norm(axis) * np.radians(deg)).as_matrix() @ G[i]
        return (Rot.from_quat(sk.q[i]) * Rot.from_matrix(R)).as_quat()
    for f in FING:
        for k, a in zip('123', P[f]): out[f'{f}_0{k}_{side}'] = loc(f'{f}_0{k}_{side}', (0, 0, s), a)
    p = lambda b: X[sk.ix[b]]
    td = p(f'thumb_02_{side}') - p(f'thumb_01_{side}'); to = p(f'middle_02_{side}') + np.array([0, -.03, 0]) - p(f'thumb_01_{side}'); ax = np.cross(td, to)
    for k, a in zip('123', P['thumb']): out[f'thumb_0{k}_{side}'] = loc(f'thumb_0{k}_{side}', ax, a)
    return out


def axe_in_hand(sk, tilt=36, butt=(.050, .034, .004), side='r'):
    """local transform of the centred, scaled axe under hand_r: tip leaves the palm `tilt` degrees below the finger line"""
    i = sk.ix['hand_' + side]; f, n, a = np.array([-1., 0, 0]), np.array([0, -1., 0]), np.array([0, 0, 1.])
    t = np.radians(tilt); d = np.cos(t) * f + np.sin(t) * n; m = np.cross(-d, a)      # model: tip = -Z, faces = +-Y, width = X
    B = np.stack([a, np.cross(-d, a), -d], 1); B[:, 1] = np.cross(B[:, 2], B[:, 0])
    c = f * butt[0] + n * butt[1] + a * butt[2] + d * .1
    G = sk.G0[i]; return G.T @ c, Rot.from_matrix(G.T @ B).as_quat()


def aim_hand(ps, side, f, n, w=1., share=.6):
    """turn the hand so its fingers run along f with the palm facing n (world); the forearm takes `share` of the roll"""
    sk = ps.sk; h, l = 'hand_' + side, 'lowerarm_' + side; f = np.asarray(f, float); f = f / np.linalg.norm(f); n = np.asarray(n, float); n = n - f * (n @ f); n /= np.linalg.norm(n)
    f0 = np.array([-1. if side == 'r' else 1., 0, 0]); n0 = np.array([0, -1., 0])
    D = np.stack([f, n, np.cross(f, n)], 1) @ np.stack([f0, n0, np.cross(f0, n0)], 1).T; want = D @ sk.G0[sk.ix[h]]
    rel = Rot.from_quat(sk.q[sk.ix[h]]).as_matrix(); now = ps.g(l) @ rel
    if w < 1: want = Rot.from_rotvec(Rot.from_matrix(want @ ps.g(h).T).as_rotvec() * w).as_matrix() @ ps.g(h)
    ax = ps.p(h) - ps.p(l); ax /= np.linalg.norm(ax); q = Rot.from_matrix(want @ now.T).as_quat(); tw = np.degrees(2 * np.arctan2(q[:3] @ ax, q[3])); tw = (tw + 180) % 360 - 180
    ps.turn(l, ax, tw * share * w); return ps.set_g(h, want)


def set_fingers(ps, side, kind):
    for b, q in finger_locals(ps.sk, side, kind).items(): ps.q[ps.sk.ix[b]] = q
    return ps.up()

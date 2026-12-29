"""Reads recorded people (SOMA .npz: CMU and 100STYLE) and gives global turns and joint places. Y up, metres, facing +Z."""
import numpy as np
from scipy.spatial.transform import Rotation as R
KEEP = ['Hips', 'Spine1', 'Spine2', 'Chest', 'Neck1', 'Head', 'LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand', 'RightShoulder', 'RightArm', 'RightForeArm', 'RightHand', 'LeftLeg', 'LeftShin', 'LeftFoot', 'LeftToeBase', 'RightLeg', 'RightShin', 'RightFoot', 'RightToeBase']
REST = None
def rest(path):
    """the rest pose comes with the 100STYLE files only; other people get the same body with their own leg length"""
    global REST
    d = np.load(path, allow_pickle=True); REST = dict(names=[str(n) for n in d['joint_names']], at=d['rest_joints'].astype(float), up=d['joint_parents'].astype(int), ground=float(d['rest_ground_y']))
def load(path, fps=60):
    d = np.load(path, allow_pickle=True); P = d['poses'].astype(float); T = d['transl'].astype(float); N = len(P); up = REST['up']
    L = R.from_rotvec(P.reshape(-1, 3)).as_matrix().reshape(N, 77, 3, 3); G = np.zeros_like(L)
    for j in range(77): G[:, j] = L[:, j] if j == 0 or up[j] < 0 else G[:, up[j]] @ L[:, j]
    f = float(d['fps']) if 'fps' in d.files else fps
    return dict(G=G, T=T, fps=f)
def places(m, leg=1.0, body=1.0):
    """joint places with the legs `leg` times as long"""
    G, T = m['G'], m['T']; up, at, nm = REST['up'], REST['at'], REST['names']; X = np.zeros((len(T), 77, 3)); X[:, 0] = T
    for j in range(1, 77):
        s = leg if any(k in nm[j] for k in ('Shin', 'Foot', 'Toe')) else body
        X[:, j] = X[:, up[j]] + np.einsum('nij,j->ni', G[:, up[j]], (at[j] - at[up[j]]) * s)
    return X
def idx(n): return REST['names'].index(n)
def leg_scale(ms):
    """the leg length with which the standing foot stands still"""
    best = (9, 1)
    for s in np.arange(0.8, 1.2, 0.01):
        e = []
        for m in ms:
            X = places(m, s)
            for a in ('LeftToeBase', 'RightToeBase'):
                p = X[:, idx(a)]; v = np.linalg.norm(np.diff(p, axis=0), axis=1) * m['fps']; e.append(np.sort(v)[:int(len(v) * .3)].mean())
        q = np.mean(e)
        if q < best[0]: best = (q, s)
    return best

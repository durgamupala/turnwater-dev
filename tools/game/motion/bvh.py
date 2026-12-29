"""Reads a .bvh of ACCAD's Open Motion Project (The Ohio State University, CC BY 3.0) into the same shape as soma.load/places."""
import re, numpy as np
from scipy.spatial.transform import Rotation as R
KEEP = ['Hips', 'ToSpine', 'Spine', 'Spine1', 'Neck', 'Head'] + [s + j for s in ('Left', 'Right') for j in ('Shoulder', 'Arm', 'ForeArm', 'Hand')] + [s + j for s in ('Left', 'Right') for j in ('UpLeg', 'Leg', 'Foot', 'ToeBase')]
def load(path):
    head, data = open(path, errors='replace').read().split('MOTION'); names, off, up, stack = [], [], [], []; last = None
    for l in head.replace('\r', '').split('\n'):
        w = l.split()
        if not w: continue
        if w[0] in ('ROOT', 'JOINT'): last = len(names); names.append(w[1]); up.append(stack[-1] if stack else -1); off.append(None)
        elif w[0] == 'End': last = len(names); names.append(names[stack[-1]] + '_end'); up.append(stack[-1]); off.append(None)
        elif w[0] == '{': stack.append(last)
        elif w[0] == '}': stack.pop()
        elif w[0] == 'OFFSET': off[last] = [float(x) for x in w[1:4]]
    n = int(re.search(r'Frames:\s*(\d+)', data)[1]); fps = 1 / float(re.search(r'Frame Time:\s*([\d.]+)', data)[1])
    V = np.array(re.split(r'Frame Time:\s*[\d.]+', data)[1].split(), float).reshape(n, -1); J = len(names); G = np.zeros((n, J, 3, 3)); X = np.zeros((n, J, 3)); off = np.array(off) / 100; c = 3
    for j in range(J):
        L = np.broadcast_to(np.eye(3), (n, 3, 3))
        if not names[j].endswith('_end'): L = R.from_euler('ZXY', V[:, c:c + 3], degrees=True).as_matrix(); c += 3
        G[:, j] = L if up[j] < 0 else G[:, up[j]] @ L
        X[:, j] = V[:, :3] / 100 if up[j] < 0 else X[:, up[j]] + np.einsum('nij,j->ni', G[:, up[j]], off[j])
    assert c == V.shape[1], (c, V.shape); return dict(G=G, X=X, names=names, off=off, fps=fps)

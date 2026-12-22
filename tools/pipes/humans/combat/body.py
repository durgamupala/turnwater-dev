"""The player's real skin in any pose: ground contact and limb-through-body tests."""
import json
import numpy as np
from scipy.spatial import cKDTree
from rig import *
LIMB = ('hand', 'index', 'middle', 'ring', 'pinky', 'thumb', 'lowerarm')


class Body:
    def __init__(s, path, axe=None, grip=None):
        j, b = read_glb(path); s.sk = Skel(path); sc = j['skins'][0]; me = [n for n in j['nodes'] if 'mesh' in n][0]; pr = j['meshes'][me['mesh']]['primitives'][0]['attributes']   # primitive 0 = skin
        V, N, J, W = (accessor(j, b, pr[k]).astype(float) for k in ('POSITION', 'NORMAL', 'JOINTS_0', 'WEIGHTS_0')); V, N, J, W = V[::2], N[::2], J[::2].astype(int), W[::2]; W /= W.sum(1, keepdims=True)
        s.names = [j['nodes'][i]['name'] for i in sc['joints']]; IB = accessor(j, b, sc['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
        s.kp = s.sk.t[s.sk.ix['pelvis'], 2] / .93155; dom = [s.names[k] for k in J[np.arange(len(J)), W.argmax(1)]]
        # per vertex: weighted sum over its 4 joints of (bone matrix @ inverse bind @ v)
        s.jj = np.array([s.sk.ix[n] for n in s.names])[J]; A = IB[J]; s.v = np.einsum('vkab,vb->vka', A[..., :3, :3], V) + A[..., :3, 3]; s.n = np.einsum('vkab,vb->vka', A[..., :3, :3], N); s.W = W
        s.trunk = np.array([d.startswith(('pelvis', 'spine', 'neck', 'Head', 'thigh', 'calf')) for d in dom]); s.fore = {x: np.array([d.endswith('_' + x) and d.startswith(LIMB) for d in dom]) for x in 'lr'}; s.stone = None
        s.foot = {x: np.array([d in ('foot_' + x, 'ball_' + x) for d in dom]) for x in 'lr'}
        if axe:
            g = json.load(open(grip)); ja, ba = read_glb(axe); n0 = [n for n in ja['nodes'] if n.get('name', '').endswith('LOD0')][0]
            a = accessor(ja, ba, ja['meshes'][n0['mesh']]['primitives'][0]['attributes']['POSITION']).astype(float) * n0.get('scale', [1] * 3) + n0.get('translation', [0] * 3)
            s.stone = (Rot.from_quat(g['quaternion']).apply((a - (a.min(0) + a.max(0)) / 2) * g['scale']) + g['position'])[::5]

    def pose(s, ps):
        q, t = s.sk.q.copy(), s.sk.t.copy()
        for i, n in enumerate(ps.sk.name):
            if n in s.sk.ix and n not in ('root', 'Walker'): q[s.sk.ix[n]] = ps.q[i]
        t[s.sk.ix['pelvis']] = ps.t[ps.sk.ix['pelvis']] * s.kp; s.G, s.P = s.sk.fk(q, t)
        x = np.einsum('vk,vkab,vkb->va', s.W, s.G[s.jj], s.v) + np.einsum('vk,vka->va', s.W, s.P[s.jj]); n = np.einsum('vk,vkab,vkb->va', s.W, s.G[s.jj], s.n); s.x, s.nr = x, n / np.linalg.norm(n, axis=1, keepdims=True); return s
    def low(s, ps): return float(s.pose(ps).x[~(s.fore['l'] | s.fore['r']), 1].min())      # arms are cleared off the ground on their own
    def hits(s, ps, parts=('stone', 'l', 'r')):
        """{part: (depth m, way out, where)} of stone / forearm+hand inside trunk, head and legs, or under the ground"""
        s.pose(ps); tv, tn = s.x[s.trunk], s.nr[s.trunk]; tree = cKDTree(tv); out = {}
        for nm in parts:
            if nm == 'stone' and s.stone is None: continue
            pv = s.stone @ s.G[s.sk.ix['hand_r']].T + s.P[s.sk.ix['hand_r']] if nm == 'stone' else s.x[s.fore[nm]]
            d, i = tree.query(pv, k=3, distance_upper_bound=.10); ok = np.isfinite(d[:, 2])
            res = (0., None, None); low = pv[:, 1].min()
            if low < -.004: res = (float(-low), np.array([0, 1., 0]), pv[pv[:, 1].argmin()])      # pushed into the ground
            if ok.any():
                w, i = pv[ok], i[ok]; ins = -np.max(((w[:, None] - tv[i]) * tn[i]).sum(2), 1); k = np.argsort(ins)[-3:]
                if ins[k[0]] > res[0]: res = (float(ins[k[0]]), tn[i[k]].mean((0, 1)), w[k].mean(0))
            out[nm] = res
        return out

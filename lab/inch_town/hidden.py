# Which triangles nobody can ever see: the body under its clothes, the inner side of a lining. Asked from each one in 64 directions.  python3 hidden.py DIR n
import json, os, sys, numpy as np, open3d as o3d
D, n = sys.argv[1], int(sys.argv[2]); keep = [int(x) for x in os.environ.get('LEGS', '').split(',') if x]; S = o3d.t.geometry.RaycastingScene(); L = []
for k in range(n):
    P = np.fromfile(f'{D}/{k}_P.f32', 'f4').reshape(-1, 3); I = np.fromfile(f'{D}/{k}_hi.u32', 'u4').reshape(-1, 3); L.append((P, I)); S.add_triangles(o3d.core.Tensor(P), o3d.core.Tensor(I))
i = np.arange(96) + .5; ph = np.arccos(1 - 2 * i / 96); th = np.pi * (1 + 5 ** .5) * i; W = np.stack([np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)], 1).astype('f4')
for k, (P, I) in enumerate(L):
    a, b, c = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]; N = np.cross(b - a, c - a); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); seen = np.zeros(len(I), int)
    for w in ((1/3, 1/3), (.1, .1), (.8, .1), (.1, .8)):
        m = a * (1 - w[0] - w[1]) + b * w[0] + c * w[1] + N * .0008; r = np.concatenate([np.repeat(m, len(W), 0), np.tile(W, (len(m), 1))], 1); t = S.cast_rays(o3d.core.Tensor(r.astype('f4')))['t_hit'].numpy().reshape(len(m), -1); seen += (np.isinf(t) & (N @ W.T > .05)).sum(1)
    # one that is just hidden stays if its neighbours are seen: a seam must not open when an arm bends
    at = {}; key = np.round(P * 2e4).astype(int); _, v = np.unique(key, axis=0, return_inverse=True); v = v.ravel(); see = seen >= 3; J = np.fromfile(f'{D}/{k}_J.u8', 'u1').reshape(-1, 4)[I[:, 0], 0]; see |= np.isin(J, keep) # legs under a coat that opens when he walks
    near = np.zeros(v.max() + 1, bool)
    for _ in range(2):
        near[v[I[see]].ravel()] = True; see |= near[v[I]].any(1)
    I[see].tofile(f'{D}/{k}_see.u32'); print(len(I), '>', int(see.sum()), end='; ')

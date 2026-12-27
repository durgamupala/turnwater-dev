"""python3 neck_buttons.py IN.json NEW.json   (points from io.mjs read, for io.mjs write)
1. The first body's own neck stood before the new neck as a dark strap under the chin: it goes in behind it.
2. The left buttons were torn: each becomes its right neighbour, turned to lie on the left side."""
import json, sys, numpy as np
g = json.load(open(sys.argv[1])); out = {}
p = np.array(g['hero_lod0:0']['p']).reshape(-1, 3); at = np.where((p[:, 1] > 0.67) & (np.abs(p[:, 0]) < 0.1))[0]; q = p[at].copy(); axis = np.array([0.0, -0.02])
q[:, [0, 2]] = axis + (q[:, [0, 2]] - axis) * 0.35; q[:, 1] -= 0.02; out['hero_lod0:0'] = {'id': at.tolist(), 'p': q.round(6).ravel().tolist()}
b = g['hero_coat2:1']; p = np.array(b['p']).reshape(-1, 3); n = np.array(b['n']).reshape(-1, 3); idx = np.array(b['i']).reshape(-1, 3); ids, P, N = [], [], []
row = lambda v: 0 if v[1] > 0.15 else 1 if v[1] > -0.05 else 2
groups, faces = {}, []
for i, v in enumerate(p): groups.setdefault((v[0] > 0, row(v)), []).append(i)
for r in range(3):
    R, L = np.array(groups[(True, r)]), np.array(groups[(False, r)]); assert len(R) == len(L) == 39; faces.append(idx[np.isin(idx[:, 0], R)]); faces.append(L[np.searchsorted(R, faces[-1])])
    cr, cl = p[R].mean(0), p[R].mean(0) * [-1, 1, 1]; u = np.linalg.svd(p[R] - cr)[2][2]; u = u if u[2] > 0 else -u; w = u * [-1, 1, 1]; v = np.cross(u, w); c = u @ w; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); M = np.eye(3) + K + K @ K / (1 + c)
    print(r, 'right', cr.round(3), 'was', p[L].mean(0).round(3), 'size', np.ptp(p[R], 0).round(3)); ids += L.tolist(); P += ((p[R] - cr) @ M.T + cl).round(6).ravel().tolist(); N += (n[R] @ M.T).round(5).ravel().tolist()
out['hero_coat2:1'] = {'id': ids, 'p': P, 'n': N, 'i': np.vstack(faces).ravel().tolist()}
json.dump(out, open(sys.argv[2], 'w'))

#!/usr/bin/env python3
"""The film-look soldier, step 4: onto the crowd's bones.   fitfilm.py army.bin out_dir film_a.bin
Reads film0.json, film1.json, film2.json (sbake.py) and writes the crowd's own format (game/src/next/crowd.ts, Near)."""
import json, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from fit import B, J, BACK, NAMES, mat, swing
L = []
for k in range(3):
    f = json.load(open(f'{sys.argv[2]}/film{k}.json')); at = {n: np.array(v) for n, v in f['rest'].items()}; T = {}
    if k == 0: print({n: (at[n].round(3).tolist(), J[n].round(3).tolist()) for n in J if n in at and n.endswith('_l')}, 'missing', [n for n in J if n not in at])
    for s in '_l', '_r':
        for p, c in ('upperarm', 'lowerarm'), ('lowerarm', 'hand'), ('thigh', 'calf'), ('calf', 'foot'), ('foot', 'ball'):
            d0, d1 = at[c + s] - at[p + s], J[c + s] - J[p + s]; R = swing(d0, d1); q = np.linalg.norm(d1) / np.linalg.norm(d0); u = d0 / np.linalg.norm(d0); R = R @ (np.eye(3) + (q - 1) * np.outer(u, u)); T[p + s] = mat(R if p != 'foot' else np.eye(3), at[p + s], J[p + s])
        T['hand' + s] = mat(np.eye(3), at['hand' + s], J['hand' + s]); T['ball' + s] = T['foot' + s]
    # the trunk follows the middle of hips and shoulders, so that a man of another height still joins up
    hip = lambda a: (a['thigh_l'] + a['thigh_r']) / 2; sh = lambda a: (a['upperarm_l'] + a['upperarm_r']) / 2; ky = (sh(J) - hip(J))[1] / (sh(at) - hip(at))[1]; kx = J['upperarm_l'][0] / at['upperarm_l'][0]
    if k == 0: print('trunk', round(ky, 3), 'wide', round(kx, 3), 'hips', hip(at).round(3), hip(J).round(3), 'shoulders', sh(at).round(3), sh(J).round(3))
    def trunk(P):
        t = np.clip((P[:, 1] - hip(at)[1]) / (sh(at) - hip(at))[1], -.4, None)[:, None]; low = hip(J) - hip(at); top = sh(J) - sh(at); low[0] = top[0] = 0; return P + low + (top - low) * np.minimum(t, 1)
    out = {x: [] for x in ('P', 'N', 'UV', 'B', 'W', 'S', 'K', 'F')}; at0 = 0
    for name, o in f['parts'].items():
        P, N, F = np.array(o['P']), np.array(o['N']), np.array(o['F']); m = len(P); full = np.zeros((m, 25))
        if name == 'rifle': full[:, B['rifle']] = 1; Q = P
        else:
            Q = np.zeros_like(P); tr = trunk(P)
            for i, w in enumerate(o['W']):
                w = {a: b for a, b in w.items() if b > 0 and (a in B or a == 'head')}; s = sum(w.values()) or 1
                for a, b in w.items(): a = 'Head' if a == 'head' else a; full[i, B[a]] += b / s; Q[i] += b / s * ((T[a] @ [*P[i], 1])[:3] if a in T else tr[i])
            full[:, B['pelvis']] += full[:, 0]; full[:, 0] = 0
        o2 = np.argsort(-full, 1)[:, :2]; w = np.take_along_axis(full, o2, 1); w = w[:, 0] / np.maximum(w.sum(1), 1e-6)
        out['P'].append(Q); out['N'].append(N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)); out['UV'].append(np.array(o['UV'])); out['B'].append(o2); out['W'].append(w); out['S'].append(np.array(o['S'])); out['K'].append(np.full(m, {'cap': 1, 'slouch': 2, 'tash': 3, 'beard': 4}.get(name, 0))); out['F'].append(F + at0); at0 += m
    L.append({a: np.concatenate(b) for a, b in out.items()})
blob = bytearray(); H = []
def put(a, t): blob.extend(b'\0' * (-len(blob) % 4)); o = len(blob); blob.extend(np.ascontiguousarray(a, dtype=t).tobytes()); return o
for A in L:
    m = len(A['P']); Z = np.zeros(m); H.append(dict(verts=m, index=A['F'].size, P=put(A['P'], '<f4'), N=put(np.c_[np.round(A['N'] * 127), Z], 'i1'), B=put(np.c_[A['B'], np.round(A['W'] * 255), A['K']], 'u1'), S=put(np.c_[A['S'], Z + 255, Z, Z], 'u1'), U=put(np.round(np.clip(A['UV'], 0, 1) * 65535), '<u2'), F=put(A['F'].ravel(), '<u2'))); print(m, len(A['F']), A['P'][A['K'] < 3].min(0).round(3), A['P'].max(0).round(3))
j = json.dumps(H).encode(); j += b' ' * (-len(j) % 4); open(sys.argv[3], 'wb').write(struct.pack('<I', len(j)) + j + blob); print('bytes', len(j) + len(blob))

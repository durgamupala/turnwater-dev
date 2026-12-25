#!/usr/bin/env python3
"""The film-look soldier, step 4: onto the crowd's bones.   fitfilm.py army.bin out_dir film_a.bin
Reads film0.json, film1.json, film2.json (sbake.py) and writes the crowd's own format (game/src/next/crowd.ts, Near)."""
import json, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from fit import B, J, BACK, NAMES, mat, swing
L = []
def crown(head, hair, uv, hF, pic, n, m):
    """the hair on top of his head, seen only when his hat has come off (kit 5): a dome that goes on from what is left under the hat"""
    al = pic[..., 3] > 200; H, W = al.shape; best = None   # a patch of thick hair to take the strands from
    for t in hF:
        a = uv[t]; g = np.array([np.array(w) @ a for w in ((.8, .1, .1), (.1, .8, .1), (.1, .1, .8), (.34, .33, .33), (.5, .5, 0), (0, .5, .5), (.5, 0, .5))]); ok = al[np.clip((g[:, 1] * H).astype(int), 0, H - 1), np.clip((g[:, 0] * W).astype(int), 0, W - 1)].mean(); d = a[1:] - a[0]; ar = abs(d[0, 0] * d[1, 1] - d[0, 1] * d[1, 0]) * ok ** 6
        if best is None or ar > best[0]: best = ar, a
    A = np.concatenate([head, hair]); top = 1.798; cz = (A[(A[:, 1] > 1.69) & (A[:, 1] < 1.74)][:, 2].min() + A[(A[:, 1] > 1.69) & (A[:, 1] < 1.74)][:, 2].max()) / 2; th = np.arange(n) / n * 2 * np.pi; R = []
    for a in th:
        d = np.array([np.sin(a), np.cos(a)]); q = np.c_[A[:, 0], A[:, 2] - cz]; r = q @ d; near = (np.abs(q @ np.array([d[1], -d[0]])) < .022) & (r > .03) & (A[:, 1] > 1.685) & (A[:, 1] < 1.75); R.append(np.percentile(r[near], 80) if near.sum() > 1 else np.nan)
    R = np.array(R); i = np.arange(n); g = ~np.isnan(R); R = np.interp(i, i[g], R[g], period=n); R = (np.roll(R, 1) + 2 * R + np.roll(R, -1)) / 4
    P, U, F = [], [], []
    for k in range(m + 1):
        u = k / m; f = u * np.pi / 2
        for j, a in enumerate(th):
            front = max(0, np.cos(a)) ** 1.5; y0 = 1.690 + .054 * front; c = np.cos(f) ** .8; r = (R[j] + .001) * c * (1 + .018 * np.sin(11 * a + 5 * u + 2 * np.sin(3 * a)) * (0 < k < m)) if k else R[j] - .004; y = y0 + (top - y0) * np.sin(f) ** .9 + .003 * np.sin(5 * a + 9 * u) * (0 < k < m)
            P.append([np.sin(a) * r, y, cz + np.cos(a) * r - .01 * u]); x = abs((j * 6 / n) % 2 - 1) * .8 + .1; w = np.array([1 - u * .8 - .1, (u * .8 + .1) * x, (u * .8 + .1) * (1 - x)]); U.append(w @ best[1])
            if k < m: b = (j + 1) % n; F += [[k * n + j, k * n + b, (k + 1) * n + j], [k * n + b, (k + 1) * n + b, (k + 1) * n + j]]
    P, F = np.array(P), np.array(F); N = np.zeros_like(P); fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    if (fn * (P[F].mean(1) - [0, 1.72, cz])).sum() < 0: F = F[:, ::-1]; fn = -fn
    for c in range(3): np.add.at(N, F[:, c], fn)
    return P, N, np.array(U), F
from PIL import Image
HAND, SLIM, DIVE = .92, .17, .12   # his hands a little smaller; how much of the sleeve's fullness goes; the longest way (m) a finger opens, which the last bytes of N and S hold
SLACK = np.load(sys.argv[2] + '/open.npz') if os.path.exists(sys.argv[2] + '/open.npz') else None   # open.py: the same hands, closed and slack
def slim(Q, full, s):
    """wool is thick, but his upper arm is not a balloon"""
    a, b = J['upperarm' + s], J['lowerarm' + s]; u = (b - a) / np.linalg.norm(b - a); w = full[:, B['upperarm' + s]] + .7 * full[:, B['lowerarm' + s]]; t = (Q - a) @ u; ax = a + t[:, None] * u; d = Q - ax; r = np.linalg.norm(d, axis=1); k = 1 - SLIM * np.clip(w, 0, 1) * np.clip((r - .035) / .025, 0, 1); return ax + d * k[:, None]
PIC = np.asarray(Image.open(sys.argv[2] + '/film.png'))
for k in range(3):
    f = json.load(open(f'{sys.argv[2]}/film{k}.json')); at = {n: np.array(v) for n, v in f['rest'].items()}; T = {}
    if k == 0: print({n: (at[n].round(3).tolist(), J[n].round(3).tolist()) for n in J if n in at and n.endswith('_l')}, 'missing', [n for n in J if n not in at])
    for s in '_l', '_r':
        for p, c in ('upperarm', 'lowerarm'), ('lowerarm', 'hand'), ('thigh', 'calf'), ('calf', 'foot'), ('foot', 'ball'):
            d0, d1 = at[c + s] - at[p + s], J[c + s] - J[p + s]; R = swing(d0, d1); q = np.linalg.norm(d1) / np.linalg.norm(d0); u = d0 / np.linalg.norm(d0); R = R @ (np.eye(3) + (q - 1) * np.outer(u, u)); T[p + s] = mat(R if p != 'foot' else np.eye(3), at[p + s], J[p + s])
        T['hand' + s] = mat(np.eye(3) * HAND, at['hand' + s], J['hand' + s]); T['ball' + s] = T['foot' + s]
    # the trunk follows the middle of hips and shoulders, so that a man of another height still joins up
    hip = lambda a: (a['thigh_l'] + a['thigh_r']) / 2; sh = lambda a: (a['upperarm_l'] + a['upperarm_r']) / 2; ky = (sh(J) - hip(J))[1] / (sh(at) - hip(at))[1]; kx = J['upperarm_l'][0] / at['upperarm_l'][0]
    if k == 0: print('trunk', round(ky, 3), 'wide', round(kx, 3), 'hips', hip(at).round(3), hip(J).round(3), 'shoulders', sh(at).round(3), sh(J).round(3))
    def trunk(P):
        t = np.clip((P[:, 1] - hip(at)[1]) / (sh(at) - hip(at))[1], -.4, None)[:, None]; low = hip(J) - hip(at); top = sh(J) - sh(at); low[0] = top[0] = 0; return P + low + (top - low) * np.minimum(t, 1)
    out = {x: [] for x in ('P', 'N', 'UV', 'B', 'W', 'S', 'K', 'F', 'D')}; at0 = 0; own = {}
    for name, o in f['parts'].items():
        P, N, F = np.array(o['P']), np.array(o['N']), np.array(o['F']); m = len(P); full = np.zeros((m, 25))
        if name == 'rifle': full[:, B['rifle']] = 1; Q = P
        else:
            Q = np.zeros_like(P); tr = trunk(P)
            for i, w in enumerate(o['W']):
                w = {a: b for a, b in w.items() if b > 0 and (a in B or a == 'head')}; s = sum(w.values()) or 1
                for a, b in w.items(): a = 'Head' if a == 'head' else a; full[i, B[a]] += b / s; Q[i] += b / s * ((T[a] @ [*P[i], 1])[:3] if a in T else tr[i])
            full[:, B['pelvis']] += full[:, 0]; full[:, 0] = 0
        way = np.zeros((m, 3))
        if name != 'rifle':
            if name.endswith('casualsuit02'):
                for s in '_l', '_r': Q = slim(Q, full, s)
            if name == 'Human' and SLACK is not None:
                far = np.abs(P[:, 0]) > at['hand_l'][0]
                if far.any(): n_ = np.array([np.linalg.norm(SLACK['shut'] - q, axis=1).argmin() for q in P[far]]); way[far] = (SLACK['slack'] - SLACK['shut'])[n_] * HAND
        own[name] = Q, np.array(o['UV']), F
        o2 = np.argsort(-full, 1)[:, :2]; w = np.take_along_axis(full, o2, 1); w = w[:, 0] / np.maximum(w.sum(1), 1e-6)
        out['P'].append(Q); out['N'].append(N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)); out['UV'].append(np.array(o['UV'])); out['B'].append(o2); out['W'].append(w); out['S'].append(np.array(o['S'])); out['D'].append(way); out['K'].append(np.full(m, {'cap': 1, 'slouch': 2, 'tash': 3, 'beard': 4}.get(name, 0))); out['F'].append(F + at0); at0 += m
    h = own['Human.short02']; P, N, U, F = crown(own['Human'][0], h[0], h[1], h[2], PIC, *((40, 7), (14, 4), (8, 2))[k]); m = len(P); o2 = np.tile([B['Head'], B['neck_01']], (m, 1)); s0 = out['S'][list(f['parts']).index('Human.short02')][0]
    out['P'].append(P); out['N'].append(N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)); out['UV'].append(U); out['B'].append(o2); out['W'].append(np.ones(m)); out['S'].append(np.full(m, s0)); out['D'].append(np.zeros((m, 3))); out['K'].append(np.full(m, 5)); out['F'].append(F + at0)
    L.append({a: np.concatenate(b) for a, b in out.items()})
blob = bytearray(); H = []
def put(a, t): blob.extend(b'\0' * (-len(blob) % 4)); o = len(blob); blob.extend(np.ascontiguousarray(a, dtype=t).tobytes()); return o
for A in L:
    m = len(A['P']); D = np.round(np.clip(A['D'] / DIVE, -1, 1) * 127); H.append(dict(verts=m, index=A['F'].size, P=put(A['P'], '<f4'), N=put(np.c_[np.round(A['N'] * 127), D[:, 0]], 'i1'), B=put(np.c_[A['B'], np.round(A['W'] * 255), A['K']], 'u1'), S=put(np.c_[A['S'], np.where(A['K'] == 5, 118 + 62 * ((np.arange(m) * 7919) % 5) / 4, 255), D[:, 1] + 128, D[:, 2] + 128], 'u1')   # strands: darker and lighter side by side
    , U=put(np.round(np.clip(A['UV'], 0, 1) * 65535), '<u2'), F=put(A['F'].ravel(), '<u2'))); print(m, len(A['F']), A['P'][A['K'] < 3].min(0).round(3), A['P'].max(0).round(3))
j = json.dumps(H).encode(); j += b' ' * (-len(j) % 4); open(sys.argv[3], 'wb').write(struct.pack('<I', len(j)) + j + blob); print('bytes', len(j) + len(blob))

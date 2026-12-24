#!/usr/bin/env python3
"""The people factory's soldier and townspeople, fitted to the crowd's own bones (game/src/next/crowd.ts), as its two nearest detail levels.

  node dump.mjs                (needs @gltf-transform/core, /extensions and /functions; writes /tmp/sol/*.json and the textures)
  fit.py army.bin soldier.bin  (needs numpy)
  fit.py army.bin sol_a.bin soldiers1905 A                the 1905 men: one body (A, B or C), both hats, the rifle, three details each
  fit.py army.bin m_heavy.bin civ_m_heavy_v3 m_heavy      a man or woman of the town: the dumped file's name, then his mesh's

The crowd's joints are read back out of its baked poses. Each part of the soldier is moved from his own joint to the crowd's,
his fingers are closed into a fist, and the rifle is laid along the crowd's rifle bone, so every clip fits him as it is.
"""
import json, struct, sys
import numpy as np

NAMES = 'root pelvis spine_01 spine_02 spine_03 clavicle_l upperarm_l lowerarm_l hand_l clavicle_r upperarm_r lowerarm_r hand_r neck_01 Head thigh_l calf_l foot_l ball_l thigh_r calf_r foot_r ball_r rifle spark'.split(); B = {n: i for i, n in enumerate(NAMES)}
PAR = {'upperarm': 'clavicle', 'lowerarm': 'upperarm', 'hand': 'lowerarm', 'thigh': 'pelvis', 'calf': 'thigh', 'foot': 'calf', 'ball': 'foot'}
b = open(sys.argv[1], 'rb').read(); n = struct.unpack('<I', b[:4])[0]; h = json.loads(b[4:4 + n])
A = np.frombuffer(b, '<f2', h['rows'] * 25 * 12, 4 + n + h['pose']).reshape(h['rows'], 25, 3, 4).astype(float); J = {}
for p, q in PAR.items():   # a joint is the one point that both of its bones carry to the same place in every pose
    for s in '_l', '_r': D = A[:, B[p + s]] - A[:, B[q + s if q != 'pelvis' else q]]; J[p + s] = np.linalg.lstsq(D[:, :, :3].reshape(-1, 3), -D[:, :, 3].reshape(-1), rcond=None)[0]

BACK = np.array([0, 0, -0.048])   # the crowd stands this much further back over its feet
def rot(ax, a): ax = np.array(ax, float) / np.linalg.norm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
def swing(a, b): a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); c = np.cross(a, b); s = np.linalg.norm(c); return np.eye(3) if s < 1e-8 else rot(c, np.arctan2(s, a @ b))
def mat(R, at, to): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = to - R @ at; return M

KIT05 = {'hat_cap': 1, 'hat_slouch': 2}   # which bit of a man's kit shows it (crowd.ts)
def soldier(f, who='soldier', raw=False):
    S = f[who]; g = lambda k, w, src=S: np.array(src[k], float).reshape(-1, w); names = S['names']; jw = {k: np.array(m).reshape(4, 4).T for k, m in zip(names, S['jw'])}; at = {k: m[:3, 3] for k, m in jw.items()}; up = dict(zip(names, S['parent']))
    # a shorter or taller body is first brought to the crowd's leg length; Kin.size in crowd.ts makes them small again
    up_ = J['thigh_l'][1] / at['thigh_l'][1] if who != 'soldier' and not raw else 1; print(who, 'made', round(up_, 3), 'times as tall'); at = {k: v * up_ for k, v in at.items()}; jw = {k: np.r_[np.c_[m[:3, :3], m[:3, 3] * up_], m[3:]] for k, m in jw.items()}; ib = [np.array(m).reshape(4, 4).T for m in S['ib']]; ib = [np.r_[np.c_[m[:3, :3], m[:3, 3] * up_], m[3:]] for m in ib]
    T = {}
    for s, m in ('_l', 1), ('_r', -1):
        for p, c in ('upperarm', 'lowerarm'), ('lowerarm', 'hand'), ('thigh', 'calf'), ('calf', 'foot'), ('foot', 'ball'):
            d0, d1 = at[c + s] - at[p + s], J[c + s] - J[p + s]; R = swing(d0, d1); k = np.linalg.norm(d1) / np.linalg.norm(d0); u = d0 / np.linalg.norm(d0); R = R @ (np.eye(3) + (k - 1) * np.outer(u, u)); T[p + s] = mat(R if p != 'foot' else np.eye(3), at[p + s], J[p + s])
        T['hand' + s] = mat(np.eye(3) * 0.95, at['hand' + s], J['hand' + s]); T['ball' + s] = T['foot' + s]
    for k in names:
        if k in T: continue
        q = k
        while q and not q.startswith(('hand', 'root')): q = up.get(q)
        if q and q.startswith('hand'):   # fingers close; each joint turns what is beyond it
            m = -1 if k.endswith('_l') else 1; M = np.eye(4); c = k; amt = {'01': 1.05, '02': 1.25, '03': 0.8}
            while c != q:
                part = c.split('_')[1]
                if part in amt: M = mat(rot((0, 0, 1), m * amt[part]) if not c.startswith('thumb') else rot((1, 0, 0.6 * m), 0.45), at[c], at[c]) @ M
                c = up[c]
            T[k] = T[q] @ M
        else: T[k] = mat(np.eye(3), np.zeros(3), BACK)
    crowd = {k: next(B[q] for q in chain(k, up) if q in B) for k in names}
    W, I = g('W', 4), g('J', 4).astype(int); W = W / W.sum(1, keepdims=True); K = np.array([T[k] @ jw[k] @ m for k, m in zip(names, ib)])
    M = np.einsum('vk,vkij->vij', W, K[I]); P = np.einsum('vij,vj->vi', M, np.c_[g('P', 3) * up_, np.ones(len(W))])[:, :3]; N = np.einsum('vij,vj->vi', np.linalg.inv(M[:, :3, :3]).transpose(0, 2, 1), g('N', 3)); F = g('I', 3).astype(int); bone = np.array([crowd[k] for k in names])[I]
    full = np.zeros((len(P), 25)); [np.add.at(full, (np.arange(len(P)), bone[:, i]), W[:, i]) for i in range(4)]; full[:, B['pelvis']] += full[:, B['root']]; full[:, 0] = 0
    o = np.argsort(-full, 1)[:, :2]; w = np.take_along_axis(full, o, 1); w = w[:, 0] / w.sum(1)
    # what takes which dye: the coat's, the pack's, the helmet's
    if raw: return dict(P=P, N=N / np.linalg.norm(N, axis=1, keepdims=True), F=F, UV=g('UV', 2), B=o, W=w)
    if who != 'soldier': return townsman(P, N, F, g('UV', 2), o, w)
    comp = pieces(P, F); slot = np.full(len(P), 8)
    for c in np.unique(comp):
        q = P[comp == c]; lo, hi = q.min(0), q.max(0)
        if hi[2] < -0.09 and lo[1] > 0.95 and hi[1] < 1.45: slot[comp == c] = 9
        elif lo[1] > 1.62 and hi[1] > 1.8: slot[comp == c] = 10
        elif lo[1] > 1.05 and hi[0] - lo[0] < 0.08: slot[comp == c] = 12   # the straps over the shoulders
        elif hi[1] < 1.0 and lo[1] < 0.16 and hi[1] > 0.8: slot[comp == c] = 13   # trousers
    P = P + N / np.linalg.norm(N, axis=1, keepdims=True) * np.where(slot == 8, 0.013, np.where(slot == 12, 0.02, 0))[:, None] * np.clip((np.where(np.abs(P[:, 0]) > 0.55, 0, 1.53) - P[:, 1]) / 0.05, 0, 1)[:, None]   # a thicker coat: he looked thin from thirty metres
    X, n1, F1, U1 = rifle(f['rifle']); k = len(P); P = np.r_[P, X]; N = np.r_[N, n1]; F = np.r_[F, F1 + k]; UV = np.r_[g('UV', 2), U1]; o = np.r_[o, np.full((len(X), 2), B['rifle'])]; w = np.r_[w, np.ones(len(X))]; slot = np.r_[slot, np.full(len(X), 11)]
    return dict(P=P, N=N / np.linalg.norm(N, axis=1, keepdims=True), F=F, UV=UV, B=o, W=w, S=slot, man=k)
def rifle(G):   # laid along the crowd's rifle bone
    g = lambda k, w, src=G: np.array(src[k], float).reshape(-1, w); Q = g('P', 3, G); GK = np.array(G['jw'][G['names'].index('hand_r')]).reshape(4, 4).T @ np.array(G['ib'][G['names'].index('hand_r')]).reshape(4, 4).T
    X = (np.c_[Q, np.ones(len(Q))] @ GK.T)[:, :3]; n1 = g('N', 3, G) @ np.linalg.inv(GK[:3, :3]); X = X - X.mean(0); vt = np.linalg.svd(X, full_matrices=False)[2]; z = vt[0] * np.sign(vt[0][2]); t = X @ z; y = vt[1]; butt = t < t.min() + 0.25; y = y * -np.sign((X[butt] @ y).mean() - (X[t > 0] @ y).mean()); R = np.stack([np.cross(y, z), y, z])
    X = X @ R.T; X[:, 2] += 0.86 - X[:, 2].max(); X[:, 1] += 0.018 - X[X[:, 2] > 0.6][:, 1].mean(); X[:, 0] -= X[:, 0].mean(); return X, n1 @ R.T, g('I', 3, G).astype(int), g('UV', 2, G)
def crease(A, most=78):   # the light meshes came with normals smoothed round the hem of the coat, which lit it like a lamp: each corner takes only the faces that nearly share its plane
    P, F = A['P'], A['F']; t = P[F]; g = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.linalg.norm(g, axis=1); ok = a > 1e-9; F, g, a = F[ok], g[ok], a[ok]; u = g / a[:, None]
    m = A['N'][F].mean(1); u = u * np.where((u * m).sum(1) < 0, -1, 1)[:, None]; at = np.unique(np.round(P, 4), axis=0, return_inverse=True)[1].ravel(); near = {}
    for i, f in enumerate(F):
        for v in f: near.setdefault(at[v], []).append(i)
    key, src, nrm, out = {}, [], [], np.zeros_like(F)
    for i, f in enumerate(F):
        for c, v in enumerate(f):
            q = np.array(near[at[v]]); q = q[u[q] @ u[i] > np.cos(np.radians(most))]; n = (u[q] * a[q, None]).sum(0); n = n / np.linalg.norm(n); k = (int(v), *np.round(n, 1)); 
            if k not in key: key[k] = len(src); src.append(v); nrm.append(n)
            out[i, c] = key[k]
    return {**{k: A[k][src] for k in ('P', 'UV', 'B', 'W')}, 'N': np.array(nrm), 'F': out}
def man05(f, who, tail):   # a body whose cloth is grey and takes the coat's dye (slot 8), two hats of which he wears one, and his rifle (an officer has none)
    parts = [(soldier(f, who + tail, True), 0)] + [(soldier(f, n + tail, True), k) for n, k in KIT05.items()]; parts = [(crease(p), k) for p, k in parts] if tail else parts; out = {k: np.concatenate([p[k] for p, _ in parts]) for k in ('P', 'N', 'UV', 'B', 'W')}; at = np.cumsum([0] + [len(p['P']) for p, _ in parts]); out['F'] = np.concatenate([p['F'] + a for (p, _), a in zip(parts, at)]); k = out['man'] = int(at[-1]); out['S'] = np.full(k, 8); out['K'] = np.concatenate([np.full(len(p['P']), q) for p, q in parts])
    if who != 'C': X, n1, F1, U1 = rifle(f['rifle' + tail]); m = len(X); out.update(P=np.r_[out['P'], X], N=np.r_[out['N'], n1 / np.linalg.norm(n1, axis=1, keepdims=True)], UV=np.r_[out['UV'], U1], F=np.r_[out['F'], F1 + k], B=np.r_[out['B'], np.full((m, 2), B['rifle'])], W=np.r_[out['W'], np.ones(m)], S=np.r_[out['S'], np.full(m, 11)], K=np.r_[out['K'], np.zeros(m)])
    return out
def manual(f):   # man.py's soldier: body, cap, slouch hat and rifle share one picture
    k_ = lambda n: next(k for k in f if k.startswith(n)); parts = [(soldier(f, k_(n), True), q) for n, q in (('body', 0), ('cap', 1), ('slouch', 2))]; out = {k: np.concatenate([p[k] for p, _ in parts]) for k in ('P', 'N', 'UV', 'B', 'W')}; at = np.cumsum([0] + [len(p['P']) for p, _ in parts]); out['F'] = np.concatenate([p['F'] + a for (p, _), a in zip(parts, at)]); k = out['man'] = int(at[-1]); out['S'] = np.full(k, 8); out['K'] = np.concatenate([np.full(len(p['P']), q) for p, q in parts])
    X, n1, F1, U1 = rifle(f[k_('rifle')]); m = len(X); out.update(P=np.r_[out['P'], X], N=np.r_[out['N'], n1 / np.linalg.norm(n1, axis=1, keepdims=True)], UV=np.r_[out['UV'], U1], F=np.r_[out['F'], F1 + k], B=np.r_[out['B'], np.full((m, 2), B['rifle'])], W=np.r_[out['W'], np.ones(m)], S=np.r_[out['S'], np.full(m, 11)], K=np.r_[out['K'], np.zeros(m)]); return out
LEGS = [B[f'{k}_{e}'] for k in ('thigh', 'calf') for e in 'lr']
def townsman(P, N, F, UV, o, w):   # the coat takes one dye (slot 14), a headscarf the other (16); face, hands, legs and load keep their own colours (15)
    comp = pieces(P, F); slot = np.full(len(P), 15); size = {c: int((comp == c).sum()) for c in np.unique(comp)}; body = max(size, key=size.get); P, N, o, w = P.copy(), N.copy(), o.copy(), w.copy()
    for c in size:
        m = comp == c; lo, hi = P[m].min(0), P[m].max(0)
        if c == body: trousers = any(P[comp == e][:, 1].min() < 0.2 and P[comp == e][:, 1].max() > 0.8 for e in size if e != body); slot[m & ~np.isin(o[:, 0], [B['Head'], B['neck_01']])] = 14; slot[m & (not trousers) & (P[:, 1] < 0.86) & np.isin(o[:, 0], LEGS)] = 15
        elif lo[1] > 1.3 and hi[1] - lo[1] > 0.2 and hi[0] - lo[0] > 0.2: slot[m] = 16
        elif lo[1] > 0.2 and hi[1] < 1.2 and hi[0] - lo[0] > 0.2: slot[m] = 14
        elif lo[1] < 0.2 and hi[1] > 0.8:   # trousers bend over a hand's width at the knee, not at one line
            e = 'l' if 0.5 * (lo[0] + hi[0]) > 0 else 'r'; q = np.clip((P[m, 1] - J['calf_' + e][1]) / 0.24 + 0.5, 0, 1); q = q * q * (3 - 2 * q); low = P[m, 1] < 0.7; idx = np.where(m)[0][low]; o[idx] = [B['thigh_' + e], B['calf_' + e]]; w[idx] = q[low]
        elif hi[0] < -0.62 and lo[1] > 1.2:   # a case: it hangs from the fist on the crowd's own swinging bone, not stiff from the hand
            top = -0.70; q = P[m]; P[m] = np.c_[-(q[:, 1] - q[:, 1].mean()), q[:, 0] - top, q[:, 2] - 0.5 * (lo[2] + hi[2])]; v = N[m]; N[m] = np.c_[-v[:, 1], v[:, 0], v[:, 2]]; o[m] = B['rifle']; w[m] = 1; print('case', lo, hi)
    leg = trousers & (comp == body) & (P[:, 1] < 0.86) & np.isin(o[:, 0], LEGS); F = F[~leg[F].all(1)]   # his bare legs would poke through the trousers
    keep = np.unique(F); new = np.full(len(P), -1); new[keep] = np.arange(len(keep)); F = new[F]; P, N, UV, o, w, slot = (a[keep] for a in (P, N, UV, o, w, slot))
    return dict(P=P, N=N / np.linalg.norm(N, axis=1, keepdims=True), F=F, UV=UV, B=o, W=w, S=slot, man=len(P))
def chain(k, up):
    while k: yield k; k = up.get(k)
def pieces(P, F):
    k, inv = np.unique(np.round(P, 4), axis=0, return_inverse=True); inv = inv.ravel(); p = list(range(len(k)))
    def f(a):
        while p[a] != a: p[a] = p[p[a]]; a = p[a]
        return a
    for t in inv[F]: a = f(t[0]); p[f(t[1])] = a; p[f(t[2])] = f(a)
    return np.array([f(i) for i in inv])
def shade(P, N, V, F, rays=40, far=0.5):   # how much sky each point sees past the rest of him
    i = np.arange(rays) + 0.5; ph = np.arccos(1 - 2 * i / rays); th = np.pi * (1 + 5 ** 0.5) * i; D = np.stack([np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)], 1); a, e1, e2 = V[F[:, 0]], V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]; O = P + N * 0.012; open_, all_ = np.zeros(len(P)), np.zeros(len(P))
    for d in D:
        c = np.clip(N @ d, 0, 1); pv = np.cross(d, e2); det = (e1 * pv).sum(1); det = np.where(np.abs(det) < 1e-12, 1e-12, det); hit = np.zeros(len(P), bool)
        for s in range(0, len(P), 1500):
            tv = O[s:s + 1500, None] - a[None]; u = (tv * pv).sum(2) / det; qv = np.cross(tv, e1[None]); v = (qv @ d) / det; t = (qv * e2).sum(2) / det; hit[s:s + 1500] = ((u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-3) & (t < far)).any(1)
        open_ += c * ~hit; all_ += c
    return open_ / np.maximum(all_, 1e-6)

if __name__ == '__main__':
    if len(sys.argv) > 4 and sys.argv[4] == 'man': who = 'man'; L = [manual(json.load(open(f'/tmp/sol/{sys.argv[3]}{t}.json'))) for t in ('', '_lod1', '_far')]
    else: src, who = sys.argv[3:5] if len(sys.argv) > 3 else ('soldier_v3', 'soldier')
    if who != 'man': L = [man05(json.load(open(f'/tmp/sol/{src}.json')), who, t) for t in ('', '_lod1', '_far')] if len(who) == 1 else [soldier(json.load(open(f'/tmp/sol/{n}.json')), who) for n in (src, src + '_lod1')]
    # the lighter model lost its helmet's brim, which is what tells a soldier from a man in a cap: it wears the crowd's own helmet, cut to the size of his.
    # (soldier_v3d_lod1 keeps its brim but has 2,585 triangles against 1,424: 40 percent more to draw in a battle's opening, and no difference to see there)
    def helmet(A, fine):
        lod = h['folk']['soldier'][1]; g = lambda t, k, w, c: np.frombuffer(b, t, c * w, 4 + n + lod[k]).reshape(c, w); v = lod['verts']; S = g('u1', 'S', 4, v)[:, 0] == 4; P = g('<f4', 'P', 3, v).astype(float); N = g('i1', 'N', 4, v)[:, :3] / 127.0; F = g('<u2', 'F', 3, lod['index'] // 3).astype(int); F = F[S[F].all(1)]; F = np.cumsum(S)[F] - 1; P, N = P[S].copy(), N[S]
        q = fine['P'][fine['S'] == 10]; lo, hi, l, u = q.min(0), q.max(0), P.min(0), P.max(0); P = (P - l) / (u - l) * (hi - lo) + lo; uv = np.median(fine['UV'][fine['S'] == 10], 0)
        keep = A['S'] != 10; tri = A['F'][keep[A['F']].all(1)]; tri = np.cumsum(keep)[tri] - 1; k = len(P); out = {x: A[x][keep] for x in ('P', 'N', 'UV', 'B', 'W', 'S')}   # the helmet goes first, the rifle stays last
        return dict(P=np.r_[P, out['P']], N=np.r_[N, out['N']], UV=np.r_[np.tile(uv, (k, 1)), out['UV']], B=np.r_[np.full((k, 2), B['Head']), out['B']], W=np.r_[np.ones(k), out['W']], S=np.r_[np.full(k, 10), out['S']], F=np.r_[F, tri + k], man=k + A['man'] - int((~keep).sum()))
    if who == 'soldier': L[1] = helmet(L[1], L[0])
    C = L[min(1, len(L) - 1)]; m = C['F'][(C['F'] < C['man']).all(1)]; blob = bytearray(); H = []
    def put(a, t): blob.extend(b'\0' * (-len(blob) % 4)); o = len(blob); blob.extend(np.ascontiguousarray(a, dtype=t).tobytes()); return o
    for A in L:
        ao = np.ones(len(A['P'])); k = A['man']; ao[:k] = 0.3 + 0.7 * shade(A['P'][:k], A['N'][:k], C['P'], m); Z = 0 * ao
        H.append(dict(verts=len(ao), index=A['F'].size, P=put(A['P'], '<f4'), N=put(np.c_[np.round(A['N'] * 127), Z], 'i1'), B=put(np.c_[A['B'], np.round(A['W'] * 255), A.get('K', Z)], 'u1'), S=put(np.c_[A['S'], np.round(ao * 255), Z, Z], 'u1'), U=put(np.round(np.clip(A['UV'], 0, 1) * 65535), '<u2'), F=put(A['F'].ravel(), '<u2'))); print(H[-1]['verts'], A['F'].shape, A['P'].min(0), A['P'].max(0), {s: int((A['S'] == s).sum()) for s in np.unique(A['S'])}, 'shade', ao[:k].mean())
    j = json.dumps(H).encode(); j += b' ' * (-len(j) % 4); open(sys.argv[2], 'wb').write(struct.pack('<I', len(j)) + j + blob); print('bytes', len(j) + len(blob))

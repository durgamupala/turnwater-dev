"""hands with enough faces and their own skin picture: finehand.py a|b|c film_IN.bin film_OUT.bin HANDUV.npz SKIN.png film_IN.webp film_IN_n.webp [OUTDIR]
The whole man was made coarse in one go while his hands were fists, which left 380 uneven faces a hand and a picture smeared between the fingers. Here the hand of the
MakeHuman body (handuv.py: open, every place on the skin picture known) is made coarser on its own, evenly, laid into the three ways of holding (grips.npz) and put on his arm.
Run it after regrip.py hands; elbow.py can be run before or after. OUTDIR gets film_X.webp and film_X_n.webp."""
import sys, os, json, struct, numpy as np, fast_simplification
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Ro
HERE = os.path.dirname(os.path.abspath(__file__)); MAN, IN, OUT, HUV, SKIN, COL, NOR = sys.argv[1:8]; DIR = (sys.argv + [os.path.dirname(OUT)])[8] if len(sys.argv) > 8 else os.path.dirname(OUT); FACES = (1150, 340)
g, z = np.load(HERE + '/grips.npz'), np.load(HUV); nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
d = open(IN, 'rb').read(); k = struct.unpack('<I', d[:4])[0]; H = json.loads(d[4:4 + k]); b = d[4 + k:]; op = np.load(os.path.dirname(HUV) + f'/open_{MAN}.npz')
def bary(p, T):
    """nearest place on each triangle: weights and distance"""
    a, e0, e1 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; w = p - a; A, B_, C, D, E = (e0 * e0).sum(1), (e0 * e1).sum(1), (e1 * e1).sum(1), (w * e0).sum(1), (w * e1).sum(1); q = np.maximum(A * C - B_ * B_, 1e-18); s, t = (C * D - B_ * E) / q, (A * E - B_ * D) / q; c = np.clip(np.stack([1 - s - t, s, t], 1), 0, 1); c /= c.sum(1, keepdims=True); return c, np.linalg.norm((c[:, :, None] * T).sum(1) - p, axis=1)
def fat(shape, flat, W, sel):
    """linear blending makes a bent finger thin at its joints. Each bone's turn is read back from its own skin, and the joints are blended as turns instead"""
    out = shape.copy(); names = [n for n in range(W.shape[1]) if sel[n]]; Q, X = {}, {}
    for n in names:
        i = W[:, n] > .97
        if i.sum() < 6: i = W[:, n] > np.sort(W[:, n])[-8]
        a, c = flat[i], shape[i]; ca, cc = a.mean(0), c.mean(0); u, s, v = np.linalg.svd((a - ca).T @ (c - cc)); R = (v.T @ np.diag([1, 1, np.linalg.det(v.T @ u.T)]) @ u.T); Q[n] = Ro.from_matrix(R).as_quat(); X[n] = cc - R @ ca
    w = W[:, names]; s = w.sum(1); hand = np.array([a.startswith('hand') for a in np.array(NAMES)[names]]); mixed = np.where((s > .98) & (w.max(1) < .97) & (w[:, hand].sum(1) < .02))[0]; moved = 0
    for i in mixed:
        n1 = names[int(w[i].argmax())]; q = np.zeros(4); 
        for n, v in zip(names, w[i]): q += v * Q[n] * (1 if Q[n] @ Q[n1] >= 0 else -1)
        R = Ro.from_quat(q / np.linalg.norm(q)).as_matrix(); """the turn's centre stays where the bones agree: the middle of the finger there""" ; m = sum(v * (Ro.from_quat(Q[n]).as_matrix() @ mid[i] + X[n]) for n, v in zip(names, w[i])) / s[i]; p = m + R @ (flat[i] - mid[i]); moved = max(moved, np.linalg.norm(p - out[i])); out[i] = p
    print('  joints filled, at most %.1f mm' % (moved * 1000)); return out
def sleeve(L):
    """the open end goes on 7 cm into the sleeve, a little narrower"""
    e = np.concatenate([L['F'][:, [0, 1]], L['F'][:, [1, 2]], L['F'][:, [2, 0]]]); j = L['J'][e]; have = {(a, b) for a, b in j}; rim = e[[(b, a) not in have for a, b in j]]; rim = rim[(np.abs(L['flat'][rim][:, :, 0]) < .66).all(1)]; v = np.unique(rim); r = {a: len(L['A']) + i for i, a in enumerate(v)}; c = L['flat'][v].mean(0); to = c + (L['flat'][v] - c) * .9; to[:, 0] = np.sign(c[0]) * .55; step = to - L['flat'][v]
    n = L['J'].max() + 1; loose = np.array([(b, a) not in have for a, b in j]).sum(); ends = set(L['J'][rim][:, 0]) ^ set(L['J'][rim][:, 1]); print('  open edges', loose, 'used', len(rim), 'ends that do not meet', len(ends), [L['flat'][np.where(L['J'] == e_)[0][0]].round(3).tolist() for e_ in ends]); ju = {a: n + i for i, a in enumerate(np.unique(L['J'][v]))}; L['F'] = np.r_[L['F'], [(b, a, r[a]) for a, b in rim], [(b, r[a], r[b]) for a, b in rim]]; L['J'] = np.r_[L['J'], [ju[x] for x in L['J'][v]]]
    for x in ('flat', 'A', 'S', 'slack'): L[x] = np.r_[L[x], L[x][v] + step]
    L['UV'] = np.r_[L['UV'], L['UV'][v]]; print('  rim', len(rim)); return L
parts, tex = {}, []
for side, q in ('_l', 8), ('_r', 12):
    me = g[f'{MAN}{side}_me']; new = np.full(len(me), -1); new[me] = np.arange(me.sum()); keep = me[z['F']].all(1); F = new[z['F'][keep]]; UV = z['UV'][keep]; flat, shut, A, S = (g[f'{MAN}{side}_{n}'].astype(float) for n in ('flat', 'shut', 'A', 'S')); W = z['W'][me]; names = [str(n) for n in z['names']]
    if side == '_l' and MAN != 'c': th = W[:, [n for n, a in enumerate(names) if not a.startswith('hand') and a.endswith(side)]].sum(1)[:, None]; S = S * (1 - th) + (flat + g[f'c{side}_S'] - g[f'c{side}_flat']) * th   # carrying, the search had bent thumb and forefinger flat across the palm: he holds it as man c does
    NAMES = names; sel = [n.endswith(side) for n in names]; """the middle line of the finger beside each point"""; mid = flat.copy(); fing = [n for n, a in enumerate(names) if a.endswith(side) and not a.startswith('hand')]
    for i in np.where(W[:, fing].sum(1) > .3)[0]:
        f = names[fing[int(W[i, fing].argmax())]].split('_')[0]; own = [n for n in fing if names[n].startswith(f)]; m = np.linalg.norm(flat - flat[i], axis=1) < .016; m &= W[:, own].sum(1) > .3; ax = nrm(flat[W[:, own[2]] > .5].mean(0) - flat[W[:, own[0]] > .5].mean(0)); t = np.abs((flat[m] - flat[i]) @ ax) < .004; c = flat[m][t].mean(0); mid[i] = c
    A, S = fat(A, flat, W, sel), fat(S, flat, W, sel); near = cKDTree(op['shut']); far = near.query(z['shut'][me])[1]; slack = shut + (op['slack'] - op['shut'])[far] * .92
    """the forearm end is under the sleeve: it takes the nearest place of the hand's own piece of the picture"""; island = UV[:, :, 1].max(1) < .5; hv = np.unique(F[island]); uvv = np.zeros((len(flat), 2)); uvv[F[island].ravel()] = UV[island].reshape(-1, 2); t = cKDTree(flat[hv]); hp, hu_ = flat[F[island]].reshape(-1, 3), UV[island].reshape(-1, 2); t = cKDTree(hp)
    for i in np.where(~island)[0]: c0 = hu_[t.query(flat[F[i]].mean(0))[1]]; ok = np.linalg.norm(hu_ - c0, axis=1) < .03; UV[i] = hu_[ok][cKDTree(hp[ok]).query(flat[F[i]])[1]]   # all three corners on the same side of the cut
    parts[side] = dict(q=q, F=F, UV=UV, flat=flat, A=A, S=S, slack=slack, island=island); lev = []
    for n in FACES:
        P, f = fast_simplification.simplify(flat.astype('f4'), F.astype('i4'), target_count=n, agg=3); T = flat[F]; ct = cKDTree(T.mean(1)); C = P[f].mean(1); fn = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]]); Fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); st = {x: [] for x in ('flat', 'A', 'S', 'slack', 'UV')}; idx = {}; tri = []; J = []
        for c, t_, n_ in zip(C, f, fn):
            near = ct.query(c, 24)[1]; near = near[(Fn[near] @ n_) > 0] if ((Fn[near] @ n_) > 0).any() else near; w, dist = bary(c, T[near]); home = near[dist.argmin()]; T2 = T[home]; row = []; hu = UV[home]
            e = np.linalg.pinv(np.stack([T2[1] - T2[0], T2[2] - T2[0]], 1))
            for v in t_:
                nn = ct.query(P[v], 24)[1]; w, dist = bary(P[v], T[nn]); best = dist.argmin(); ok = np.where(dist < dist[best] + .0004)[0]; guess = hu[0] + (hu[1:] - hu[0]).T @ (e @ (P[v] - T2[0])); u = (w[ok][:, :, None] * UV[nn[ok]]).sum(1); j = ok[np.linalg.norm(u - guess, axis=1).argmin()]; uv = (w[j][:, None] * UV[nn[j]]).sum(0)
                if np.linalg.norm(uv - guess) > .02: uv = guess
                key = (int(v), *np.round(uv * 700).astype(int))
                if key not in idx:
                    idx[key] = len(J); J.append(v); vf = F[nn[best]]; st['flat'].append(P[v]); st['UV'].append(uv)
                    for x, y in (('A', A), ('S', S), ('slack', slack)): st[x].append(w[best] @ y[vf])
                row.append(idx[key])
            tri.append(row)
        L = {x: np.array(y) for x, y in st.items()}; L['F'] = np.array(tri); L['J'] = np.array(J); L = sleeve(L); P = P if len(P) > L['J'].max() else np.zeros((L['J'].max() + 1, 3)); fa = L['A'][L['F']]; fa = np.cross(fa[:, 1] - fa[:, 0], fa[:, 2] - fa[:, 0]); acc = np.zeros((len(P), 3)); [np.add.at(acc, L['J'][L['F'][:, c]], fa) for c in range(3)]; L['N'] = nrm(acc[L['J']]); lev.append(L); print(MAN, side, 'faces', len(tri), 'points', len(J))
    parts[side]['lev'] = lev
# ---- the picture: where this hand's piece lies on his picture is read from the coarse hand
C = Image.open(COL).convert('RGBA'); SZ = C.size[0]; col = np.asarray(C).astype('f4').copy(); no = np.asarray(Image.open(NOR).convert('RGB')).astype('f4').copy(); skin = Image.open(SKIN).convert('RGB'); K = skin.size[0]; sk = np.asarray(skin).astype('f4')
at = lambda L, t, x, n: np.frombuffer(b, t, L['verts'] * n, L[x]).reshape(-1, n)
for side in '_l', '_r':
    p = parts[side]; L = H[0]; P, Bn, S0, U = at(L, '<f4', 'P', 3), at(L, 'u1', 'B', 4), at(L, 'u1', 'S', 4), at(L, '<u2', 'U', 2) / 65535; me = np.where((Bn[:, 0] == p['q']) & (S0[:, 0] == 15))[0]; ref = g[f'{MAN}{side}_A'].astype(float); T = cKDTree(ref); dd, i = T.query(P[me]); me, i = me[dd < .002], i[dd < .002]
    cand = [[] for _ in range(len(ref))]
    for f, u, o in zip(p['F'], p['UV'], p['island']):
        if o: [cand[v].append(w) for v, w in zip(f, u)]
    X, Y = [], []
    for v, u in zip(i, U[me]):
        for c in {tuple(np.round(c, 5)) for c in cand[v]}: X.append((*c, 1)); Y.append(u)
    X, Y = np.array(X), np.array(Y); rng = np.random.default_rng(1); best = (0,)
    for _ in range(3000):
        r = rng.choice(len(X), 3, replace=False)
        if abs(np.linalg.det(X[r])) < 1e-5: continue
        M = np.linalg.solve(X[r], Y[r]); e = np.linalg.norm(X @ M - Y, axis=1) < .004
        if e.sum() > best[0]: best = e.sum(), e
    M = np.linalg.lstsq(X[best[1]], Y[best[1]], rcond=None)[0]; print(side, 'place on the picture fits', best[0], 'of', len(X), M.round(3).tolist()); p['M'] = M
    # paint: old colour's average, new detail
    im = Image.new('L', (SZ, SZ)); dr = ImageDraw.Draw(im); pts = np.c_[p['UV'][p['island']].reshape(-1, 2), np.ones(p['island'].sum() * 3)] @ M * SZ
    for t in pts.reshape(-1, 3, 2): q_ = [tuple(x) for x in t]; dr.polygon(q_, fill=255); dr.line(q_ + q_[:1], fill=255, width=5)
    m = np.asarray(im) > 0; y, x = np.where(m); inv = np.linalg.inv(np.c_[M, [0, 0, 1]]); src = np.c_[(x + .5) / SZ, (y + .5) / SZ, np.ones(len(x))] @ inv; sx, sy = np.clip(src[:, 0] * K - .5, 0, K - 2), np.clip((1 - src[:, 1]) * K - .5, 0, K - 2); small = np.asarray(skin.resize((K, K))).astype('f4'); i, j = sx.astype(int), sy.astype(int); fx, fy = (sx - i)[:, None], (sy - j)[:, None]; v = small[j, i] * (1 - fx) * (1 - fy) + small[j, i + 1] * fx * (1 - fy) + small[j + 1, i] * (1 - fx) * fy + small[j + 1, i + 1] * fx * fy
    old = np.median(col[y, x, :3], 0); mid_ = np.median(v, 0); v = np.clip((v - mid_) * 1.0 + old, 0, 255); col[y, x, :3] = v; col[y, x, 3] = 255; no[y, x] = (128, 128, 255); print('  colour', old, 'was on the skin picture', mid_)
Image.fromarray(col.astype('u1')).save(f'{DIR}/film_{MAN}.webp', quality=86, exact=True, alpha_quality=80); Image.fromarray(no.astype('u1')).save(f'{DIR}/film_{MAN}_n.webp', quality=82)
# ---- put them on his arms
def body(P, F, seed):
    """all points of the same skin as the hand: not the cuffs, which have the same dye number"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    w = np.unique(P.round(5), axis=0, return_inverse=True)[1].ravel(); e = np.r_[F[:, [0, 1]], F[:, [1, 2]]].astype(int); c = connected_components(coo_matrix((np.ones(len(e)), (w[e[:, 0]], w[e[:, 1]])), shape=(w.max() + 1,) * 2))[1][w]; return np.isin(c, np.bincount(c[seed]).argmax())
blob = bytearray(); out = []
def put(a, t): blob.extend(b'\0' * (-len(blob) % 4)); o = len(blob); blob.extend(np.ascontiguousarray(a, dtype=t).tobytes()); return o
for l, L in enumerate(H):
    P, N, Bn, S, U, F, Hh = at(L, '<f4', 'P', 3), at(L, 'i1', 'N', 4), at(L, 'u1', 'B', 4), at(L, 'u1', 'S', 4), at(L, '<u2', 'U', 2), np.frombuffer(b, '<u2', L['index'], L['F']).reshape(-1, 3), at(L, '<i2', 'H', 4)
    if l < len(FACES):
        for side in '_l', '_r':
            p = parts[side]; q = p['q']; s = 1 if side == '_l' else -1; old = body(P, F, cKDTree(g[f'{MAN}{side}_A'].astype(float)).query(P)[0] < .003) & (P[:, 0] * s > .60); drop = old[F].any(1); Q = p['lev'][l]; n = len(Q['A']); x = Q['flat'][:, 0] * s; w = np.interp(x, [.6, .62, .64, .66, .685], [0, .25, .75, .93, 1]); one = w >= .5; bn = np.c_[np.where(one, q, q - 1), np.where(one, q - 1, q), np.round(255 * np.where(one, w, 1 - w)), np.zeros(n)]; D = np.clip((Q['slack'] - Q['A']) / .12, -1, 1) * 127; way = Q['S'] - Q['A']
            uv = np.c_[Q['UV'], np.ones(n)] @ p['M']; F = np.r_[F[~drop], Q['F'] + len(P)]; print(l, side, 'out', drop.sum(), 'in', len(Q['F'])); P = np.r_[P, Q['A']]; N = np.r_[N, np.c_[np.round(Q['N'] * 127), np.round(D[:, 0])]]; Bn = np.r_[Bn, bn]; S = np.r_[S, np.c_[np.full(n, 15), np.full(n, 255), np.round(D[:, 1:]) + 128]]; U = np.r_[U, np.round(np.clip(uv, 0, 1) * 65535)]; Hh = np.r_[Hh, np.c_[np.round(way / .16 * 32767), np.zeros(n)]]
        used = np.unique(F); r = np.zeros(len(P), int); r[used] = np.arange(len(used)); F = r[F.astype(int)]; P, N, Bn, S, U, Hh = (a[used] for a in (P, N, Bn, S, U, Hh))
    out.append(dict(verts=len(P), index=F.size, P=put(P, '<f4'), N=put(N, 'i1'), B=put(Bn, 'u1'), S=put(S, 'u1'), U=put(U, '<u2'), F=put(F.ravel(), '<u2'), H=put(Hh, '<i2')))
j = json.dumps(out).encode(); j += b' ' * (-len(j) % 4); open(OUT, 'wb').write(struct.pack('<I', len(j)) + j + blob); print('bytes', 4 + len(j) + len(blob), 'was', len(d))

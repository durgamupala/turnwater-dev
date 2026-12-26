"""a fallen man lies, he does not hang: lie.py IN.bin OUT.bin, after stand.py
The falls left arms, legs and rifle 5 to 15 cm over the stones. While he comes to rest every limb sinks from its joint until it touches the street or his own body:
the upper part at shoulder or hip, then the whole limb rolls about it so that forearm and shin come down with their hinges as they were, then the last few degrees at elbow, knee, wrist, ankle."""
import sys, os, json, struct, numpy as np; IN, OUT = sys.argv[1:3]; import view; from view import BN, F, P, H, wt; from scipy.spatial import cKDTree
C, R = view.load(IN); R = R.astype(float); D = np.where(BN[:, 2] > 127, BN[:, 0], BN[:, 1]); FD = D[F]; LEFT = np.array([-1, 1, 1])
LIMBS = [dict(b=(6, 7, 8), j=((.211, 1.428, -.073), (.393, 1.403, -.067), (.64, 1.41, -.07)), most=(40, 75, 14, 40)), dict(b=(15, 16, (17, 18)), j=((.111, .92, -.05), (.093, .533, -.076), (.111, .08, -.07)), most=(26, 60, 9, 32))]
LIMBS += [dict(b=tuple((np.array(x) + 4).tolist() if isinstance(x, tuple) else x + 4 for x in l['b']), j=tuple(tuple(LEFT * p) for p in l['j']), most=l['most']) for l in LIMBS]
all_ = lambda *x: [int(q) for y in x for q in np.atleast_1d(y)]; SOFT = .010
def skin(M, i=slice(None)): return np.einsum('vij,vj->vi', M[BN[i, 0]], H[i]) * wt[i] + np.einsum('vij,vj->vi', M[BN[i, 1]], H[i]) * (1 - wt[i])
def rot(ax, a): ax = ax / np.linalg.norm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
def turn(M, bones, p, ax, a):
    N = M.copy(); r = rot(ax, a)
    for b in bones: N[b, :3, :3] = r @ M[b, :3, :3]; N[b, :3, 3] = r @ (M[b, :3, 3] - p) + p
    return N
def cover(q, T):
    a, b, c = T[None, :, 0] - q[:, None], T[None, :, 1] - q[:, None], T[None, :, 2] - q[:, None]; A, B, E = [np.sqrt((x * x).sum(2)) for x in (a, b, c)]
    return np.arctan2((a * np.cross(b, c)).sum(2), A * B * E + (a * b).sum(2) * E + (b * c).sum(2) * A + (c * a).sum(2) * B).sum(1) / (2 * np.pi)
def deep(M, bones, T, tree):   # how far these parts lie in the rest of him
    i = np.where(np.isin(D, bones))[0][::2]; q = skin(M, i); e, _ = tree.query(q); m = (e > .006) & (e < .1); i = i[m][::max(1, m.sum() // 60)]
    if not len(i): return 0.
    q = skin(M, i); e, _ = tree.query(q); s = cover(q, T) > .6; return e[s].max() if s.any() else 0.
def sink(M, bones, low, p, ax, most, T, tree, was):   # turn until `low` is on the ground, no further than it may, and not into himself
    i = np.isin(D, low); k = np.isin(D, bones); h = lambda a: skin(turn(M, bones, p, ax, a), i)[:, 1].min() + .8 * skin(turn(M, bones, p, ax, a), k)[:, 1].mean(); g = lambda a: skin(turn(M, bones, p, ax, a), k)[:, 1].min(); lim = min(-.004, g(0) - .001); best = 0.
    if g(0) < -.006:   # it is in the ground: up, the shorter way
        for a in np.radians(most) * np.linspace(0, 1, 26)[1:]:
            for s in (1, -1):
                if g(a * s) >= -.004 and deep(turn(M, bones, p, ax, a * s), bones, T, tree) <= was + SOFT: return a * s
        return max((np.radians(most) * u for u in np.linspace(-1, 1, 21)), key=g)
    for s in (1, -1):   # the shorter way down
        for a in np.radians(most) * np.linspace(0, 1, 26)[1:] * s:
            if g(a) < lim or deep(turn(M, bones, p, ax, a), bones, T, tree) > was + SOFT: break
            if h(a) < h(best) - .002: best = a
    return best
def limbs(M):
    M = M.copy(); G = []
    for l in LIMBS:
        a, b, c = [all_(x) for x in l['b']]; j = [np.array(p) for p in l['j']]; all3 = a + b + c; T = skin(M)[F[(~np.isin(FD, all3 + [23, 24])).all(1)]]; tree = cKDTree(T.mean(1)); at = lambda q, k: (M[q[0]] @ np.r_[j[k], 1])[:3]; was = deep(M, all3, T, tree)
        def do(bones, low, p, ax, most):
            nonlocal M
            x = sink(M, bones, low, p, ax, most, T, tree, was)
            if x: M = turn(M, bones, p, ax, x); G.append((bones, x, ax))
        s, e = at(a, 0), at(a, 1); d = e - s; do(all3, a, s, np.cross([0, 1, 0], d), l['most'][0])
        s, e = at(a, 0), at(a, 1); do(all3, b, s, e - s, l['most'][1])
        e, w = at(b, 1), at(b, 2); do(b + c, b, e, np.cross([0, 1, 0], w - e), l['most'][2])
        w = at(b, 2); m = skin(M, np.isin(D, c)).mean(0); do(c, c, w, np.cross([0, 1, 0], m - w), l['most'][3])
    return M
TRUNK = [1, 2, 3, 4, 5, 9]; BODY = [b for b in range(1, 23)]
def bed(M, f):   # the whole man turns a little and comes down until chest and hips rest: f of that way
    t = np.where(np.isin(D, TRUNK))[0][::2]; q = skin(M, t); c = q.mean(0); best = (1e9, 0, 0)
    for a in np.radians(np.linspace(-12, 12, 13)):
        for b in np.radians(np.linspace(-12, 12, 13)):
            y = ((rot(np.array([1., 0, 0]), a) @ rot(np.array([0, 0, 1.]), b) @ (q - c).T)[1]); v = y.mean() - y.min() + .15 * (abs(a) + abs(b))
            if v < best[0]: best = (v, a, b)
    _, a, b = best; N = turn(turn(M, BODY, c, np.array([0, 0, 1.]), b * f), BODY, c, np.array([1., 0, 0]), a * f); N[BODY, 1, 3] -= max(0, skin(N, t)[:, 1].min()) * f
    return N
LIFT = {'DownBack': 6}   # his right hand rests on his chest, and the third man's chest is thicker: degrees it stays higher
def settle(a):   # as far down as he can lie without being in the stones or in himself
    M, f = a; N = bed(M, f); h = np.where(np.isin(D, [13, 14]))[0]; neck = (N[4] @ np.array([0, 1.5, -.05, 1]))[:3]
    if skin(N, h)[:, 1].min() < -.004 or skin(N, h)[:, 1].min() > .01:   # the head lies, or is lifted out of the ground
        T = skin(N)[F[(~np.isin(FD, [13, 14, 23, 24])).all(1)]]; tree = cKDTree(T.mean(1)); d = skin(N, h).mean(0) - neck; x = sink(N, [13, 14], [14], neck, np.cross([0, 1, 0], d), 24, T, tree, deep(N, [13, 14], T, tree))
        if x: N = turn(N, [13, 14], neck, np.cross([0, 1, 0], d), x)
    N = limbs(N); y = skin(N)[D != 23, 1].min(); bad = 0
    for l in LIMBS:
        b = all_(*l['b']); T_ = lambda X: skin(X)[F[(~np.isin(FD, b + [23, 24])).all(1)]]; A, B = T_(M), T_(N); bad = max(bad, deep(N, b, B, cKDTree(B.mean(1))) - deep(M, b, A, cKDTree(A.mean(1))))
    return N, f, y, bad
def flat(M):   # the rifle: down on one point, then on a second
    g = np.where(D == 23)[0]; N = M.copy(); q = skin(N, g); N[23, 1, 3] -= q[:, 1].min(); q = skin(N, g); p = q[q[:, 1].argmin()]; d = q.mean(0) - p; ax = np.cross([0, 1, 0], d); best = N
    for a in np.radians(np.linspace(0, 25, 126)[1:]):
        for s in (1, -1):
            K = turn(N, [23], p, ax, a * s); y = skin(K, g)
            if y[:, 1].min() >= -.004 and y[:, 1].mean() < skin(best, g)[:, 1].mean(): best = K
    return best
def frac(M, N, w):   # the way from M to N, w of it, each bone turned about where it is
    from scipy.spatial.transform import Rotation as Q
    O = M.copy()
    for b in range(1, 25):
        if abs(np.linalg.det(M[b, :3, :3])) < 1e-6: continue
        d = N[b, :3, :3] @ np.linalg.inv(M[b, :3, :3]); v = Q.from_matrix(d).as_rotvec()
        if np.linalg.norm(v) < 1e-5 and np.allclose(M[b], N[b]): continue
        i = D == b; c = np.r_[P[i].mean(0), 1] if i.any() else np.r_[0, 0, 0, 1]; p, q = (M[b] @ c)[:3], (N[b] @ c)[:3]; r = Q.from_rotvec(v * w).as_matrix(); O[b, :3, :3] = r @ M[b, :3, :3]; O[b, :3, 3] = p + (q - p) * w - O[b, :3, :3] @ c[:3]
    return O
if __name__ == '__main__':
    from multiprocessing import Pool; names = [n for n in C if n.startswith('Down') and n in os.environ.get('ONLY', n).split(',')]; T = R.copy()
    FS = [1, .7, .4, 0]
    with Pool(4) as pool: res = pool.map(settle, [(R[C[n]['at'] + C[n]['n'] - 1], f) for n in names for f in FS], 1)
    E = []
    for i, n in enumerate(names):
        q = res[i * len(FS):(i + 1) * len(FS)]; print(n, *['%.1f: ground %.1f cm, in himself %.1f' % (f, y * 100, b * 100) for _, f, y, b in q], sep=' | '); E.append(next((N for N, f, y, b in q if y > -.02 and b < .02), q[-1][0]))
    for n, N in zip(names, E):
        if n in LIFT: b = [10, 11, 12]; j = (N[10] @ np.array([-.211, 1.428, -.073, 1]))[:3]; d = skin(N, D == 12).mean(0) - j; N = max((turn(N, b, j, np.cross([0, 1, 0], d), np.radians(LIFT[n]) * k) for k in (1, -1)), key=lambda X: skin(X, D == 12)[:, 1].mean())
        a, k = C[n]['at'], C[n]['n']; M = R[a + k - 1]; N = flat(N); dt = C[n]['dur'] / (k - 1); hips = (R[a:a + k, 1] @ np.r_[0, .95, 0, 1])[:, :3]; t0 = next(i for i in range(k) if (np.linalg.norm(hips[i:] - hips[-1], axis=1) < .07).all()); span = max(6, min(k - 1 - t0, round(.55 / dt))); gun = (R[a:a + k, 23] @ np.r_[0, 0, .2, 1])[:, :3]; g0 = next(i for i in range(k) if (np.linalg.norm(gun[i:] - gun[-1], axis=1) < .05).all())
        t0 = min(t0, k - 1 - span); low0 = skin(M)
        for i in range(k):
            u = np.clip((i - t0) / span, 0, 1); w = u * u * (3 - 2 * u); v = np.clip((i - min(g0, k - 8)) / 7, 0, 1); v = v * v * (3 - 2 * v)
            if w <= 0 and v <= 0: continue
            X = R[a + i].copy()
            # the same turn as in the last picture, as much of it as he has come to rest
            Z = X.copy()
            for b in range(1, 25):
                if abs(np.linalg.det(M[b, :3, :3])) > 1e-6: r = N[b, :3, :3] @ np.linalg.inv(M[b, :3, :3]); Z[b, :3, :3] = r @ X[b, :3, :3]; Z[b, :3, 3] = r @ (X[b, :3, 3] - M[b, :3, 3]) + N[b, :3, 3]
            A = frac(X, Z, w); A[23] = frac(X, Z, v)[23]; T[a + i] = A; y = skin(A)[:, 1]; T[a + i, 1:, 1, 3] += max(0, -.006 - y[D != 23].min()); T[a + i, 23, 1, 3] += max(0, -.002 - skin(T[a + i])[D == 23, 1].min())
        y = skin(T[a + k - 1])[:, 1]; print('%-11s from %.2f s' % (n, t0 * dt), *['%s %.0f>%.0f' % (nm, low0[np.isin(D, b), 1].min() * 100, y[np.isin(D, b)].min() * 100) for nm, b in [('chest', (3, 4)), ('hips', (1, 2)), ('head', 14), ('foreL', 7), ('handL', 8), ('foreR', 11), ('handR', 12), ('thighL', 15), ('shinL', 16), ('footL', (17, 18)), ('thighR', 19), ('shinR', 20), ('footR', (21, 22)), ('rifle', 23)]])
    b = open(IN, 'rb').read(); k = 4 + struct.unpack('<I', b[:4])[0]; h = json.loads(b[4:k]); k += h.get('pose', 0); T[:, 0] = R[:, 0]; open(OUT, 'wb').write(b[:k] + T.astype('<f2').tobytes() + b[k + h['rows'] * 600:])

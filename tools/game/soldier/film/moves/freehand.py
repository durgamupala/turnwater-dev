"""a fallen man's hand comes out of his coat: freehand.py MOVES.bin (in place) Clip:r|l
lie.py works on man a; the others have thicker chests, and the open hand of the dead is wider than the closed one. For all three men at once: the smallest turn of the arm
at shoulder and elbow that leaves no part of the hand in his chest and still lets it lie on him."""
import sys, struct, json, numpy as np; from multiprocessing import Pool; from scipy.spatial import cKDTree
import view; from lie import rot, turn, cover, frac
PUB = view.PUB
def man(m):
    d = open(f'{PUB}film_{m}.bin', 'rb').read(); k = struct.unpack('<I', d[:4])[0]; L = json.loads(d[4:4 + k])[0]; g = lambda t, x, n: np.frombuffer(d, t, L['verts'] * n, 4 + k + L[x]).reshape(-1, n); P, N, B, S = g('<f4', 'P', 3).astype(float), g('i1', 'N', 4), g('u1', 'B', 4), g('u1', 'S', 4); F = np.frombuffer(d, '<u2', L['index'], 4 + k + L['F']).reshape(-1, 3)
    P = P + np.c_[N[:, 3], S[:, 2].astype(int) - 128, S[:, 3].astype(int) - 128] / 127 * .12 * np.isin(B[:, :1], (7, 8, 11, 12)); F = F[np.isin(B[:, 3], (0, 1))[F].all(1)]; return np.c_[P, np.ones(len(P))], B, F, np.where(B[:, 2] > 127, B[:, 0], B[:, 1])
MEN = {m: man(m) for m in 'abc'}
def skin(m, M, i): H, B, F, D = MEN[m]; w = B[i, 2:3] / 255.; return np.einsum('vij,vj->vi', M[B[i, 0]], H[i]) * w + np.einsum('vij,vj->vi', M[B[i, 1]], H[i]) * (1 - w)
def arm(M, side, a, r, e):
    u, f, h = (6, 7, 8) if side == 'l' else (10, 11, 12); k = 1 if side == 'l' else -1; j = [np.array([k * x, y, z]) for x, y, z in ((.211, 1.428, -.073), (.393, 1.403, -.067), (.72, 1.385, -.06))]; at = lambda b, p: (M[b] @ np.r_[p, 1])[:3]; s, w = at(u, j[0]), at(h, j[2]); M = turn(M, [u, f, h], s, np.cross(w - s, [0, 1, 0]), np.radians(a)); w = at(h, j[2])
    if r: w = (M[h] @ np.r_[j[2], 1])[:3]; M = turn(M, [u, f, h], s, w - s, np.radians(r))
    el, w = (M[u] @ np.r_[j[1], 1])[:3], (M[h] @ np.r_[j[2], 1])[:3]; return turn(M, [f, h], el, np.cross(w - el, [0, 1, 0]), np.radians(e)) if e else M
def rate(M, side):
    f, h = (7, 8) if side == 'l' else (11, 12); u = f - 1; bad, gap, low = [], [], 9
    for m, (H, B, F, D) in MEN.items():
        T = skin(m, M, np.arange(len(H)))[F[(~np.isin(D[F], (f, h, 23, 24))).all(1)]]; tr = cKDTree(T.mean(1)); i = np.where(D == h)[0][::12]; q = skin(m, M, i); near = T[np.unique(np.concatenate(tr.query(q, 250)[1]))]; c = cover(q, T) > .5; bad.append(c.mean()); gap.append(tr.query(q)[0].min()); i = np.where(D == f)[0][::3]; bad[-1] += .25 * (cover(skin(m, M, i), T) > .5).mean(); low = min(low, q[:, 1].min())
    return max(bad), max(gap), low
def job(a): M, side, x = a; b, g, low = rate(arm(M, side, *x), side); return b * 8 + max(0, g - .02) * 12 + max(0, .0 - low) * 40 + (abs(x[0]) + .6 * abs(x[1]) + abs(x[2])) / 150, b, g, low, x
if __name__ == '__main__':
    f = sys.argv[1]; C, R = view.load(f); R = R.copy(); O = R.copy()
    with Pool(4) as pool:
        for spec in sys.argv[2:]:
            n, side = spec.split(':'); c = C[n]; a, k = c['at'], c['n']; M = R[a + k - 1]; print(n, side, 'now: covered %.2f, gap %.3f, low %.3f' % rate(M, side)); X = [(p, r, e) for p in (-10, 0, 8, 16, 24) for r in (-60, -40, -20, 0, 20, 40, 60) for e in (-10, 0, 12, 24)]; best = min(pool.map(job, [(M, side, x) for x in X], 4)); x = best[4]; X = [(x[0] + p, x[1] + r, x[2] + e) for p in (-4, 0, 4) for r in (-10, 0, 10) for e in (-6, 0, 6)]; best = min(pool.map(job, [(M, side, x) for x in X], 4)); print('  turned (shoulder, roll, elbow)', best[4], 'covered %.2f, gap %.3f, low %.3f' % best[1:4]); N = arm(M, side, *best[4]); b = [6, 7, 8] if side == 'l' else [10, 11, 12]; dt = c['dur'] / (k - 1); span = max(6, round(.7 / dt))
            for i in range(max(0, k - 1 - span), k):
                hips = 1; u = np.clip((i - (k - 1 - span)) / (span * .8), 0, 1); w = u * u * (3 - 2 * u); O[a + i] = R[a + i]; O[a + i] = arm(R[a + i], side, *(np.array(best[4]) * w))
    b = open(f, 'rb').read(); k = 4 + struct.unpack('<I', b[:4])[0]; h = json.loads(b[4:k]); k += h.get('pose', 0); O[:, 0] = R[:, 0]; open(f, 'wb').write(b[:k] + O.astype('<f2').tobytes() + b[k + h['rows'] * 600:])

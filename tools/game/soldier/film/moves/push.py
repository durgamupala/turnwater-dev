"""where the rifle lies inside his body, how far it has to come out: push.py moves.bin push.npy [again: adds to what is there]
For every picture the points of the rifle that lie in coat, neck, legs or upper arms, and the shortest way out for the deepest; the way is made smooth over the movement. regrip.py then brings the hands along (PUSH=push.npy)."""
import sys, os, json, numpy as np; from multiprocessing import Pool
MOVES, OUT = sys.argv[1:3]; import view; from view import F, P, BN, H, wt; from scipy.spatial import cKDTree
C, R = view.load(MOVES); BODY = F[(~np.isin(np.where(BN[F][..., 2] > 127, BN[F][..., 0], BN[F][..., 1]), [7, 8, 11, 12, 23])).all(1)]; GUN = F[(BN[F][..., 0] == 23).all(1)]; T = P[GUN]; rng = np.random.default_rng(0); a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); i = rng.choice(len(T), 900, p=a / a.sum()); u = rng.random((900, 2)); u[u.sum(1) > 1] = 1 - u[u.sum(1) > 1]; DOTS = np.c_[T[i, 0] + (T[i, 1] - T[i, 0]) * u[:, :1] + (T[i, 2] - T[i, 0]) * u[:, 1:], np.ones(900)]
ALLOW = .008
def cover(q, T):
    a, b, c = T[None, :, 0] - q[:, None], T[None, :, 1] - q[:, None], T[None, :, 2] - q[:, None]; A, Bb, Cc = [np.sqrt((x * x).sum(2)) for x in (a, b, c)]; return np.arctan2((a * np.cross(b, c)).sum(2), A * Bb * Cc + (a * b).sum(2) * Cc + (b * c).sum(2) * A + (c * a).sum(2) * Bb).sum(1) / (2 * np.pi)
def out(r):
    M = R[r]; Q = np.einsum('vij,vj->vi', M[BN[:, 0]], H) * wt + np.einsum('vij,vj->vi', M[BN[:, 1]], H) * (1 - wt); T = Q[BODY]; s = np.concatenate([T.mean(1), T[:, 0] * .6 + T[:, 1] * .2 + T[:, 2] * .2, T[:, 0] * .2 + T[:, 1] * .6 + T[:, 2] * .2, T[:, 0] * .2 + T[:, 1] * .2 + T[:, 2] * .6]); tree = cKDTree(s); g = DOTS @ M[23].T; d = np.zeros(3); first = 0; lo, hi = T.min((0, 1)), T.max((0, 1))
    for it in range(8):
        q = g + d; near = np.where(((q > lo) & (q < hi)).all(1))[0]
        if not len(near): break
        e, j = tree.query(q[near]); m = (e > ALLOW) & (e < .13); near, e, j = near[m], e[m], j[m]
        if not len(near): break
        k = np.arange(len(e))[::max(1, len(e) // 200)]; ins = cover(q[near[k]], T) > .6
        if not ins.any(): break
        k = k[ins]; first = first or e[k].max(); w = e[k] / e[k].max(); v = s[j[k]] - q[near[k]]; v = v[w > .7].mean(0); n = np.linalg.norm(v); d = d + v * (1 + .004 / max(n, .004)) if n > .003 else d + (s[j[k[0]]] - q[near[k[0]]])
    return d, first
if __name__ == '__main__':
    old = np.load(OUT) if os.path.exists(OUT) and len(sys.argv) > 3 else np.zeros((len(R), 3)); jobs = [(n, i) for n, c in C.items() if n != 'Hat' for i in range(c['at'], c['at'] + c['n'], 2) if not (n.startswith('Down') and i - c['at'] > 14)]
    with Pool(4) as p: res = p.map(out, [j[1] for j in jobs], 8)
    D = np.zeros((len(R), 3)); say = []
    for n, c in C.items():
        k = [(i - c['at'], r) for (m, i), r in zip(jobs, res) if m == n]
        if not k: continue
        x = np.array([a for a, _ in k]); d = np.array([r[0] for _, r in k]); t = np.arange(c['n']); e = np.stack([np.interp(t, x, d[:, q]) for q in range(3)], 1); g = np.hanning(9)[1:-1]; g /= g.sum(); mode = 'wrap' if c['loop'] else 'edge'; e = np.stack([np.convolve(np.pad(e[:, q], 3, mode), g, 'valid') for q in range(3)], 1)
        if n.startswith('Down'): e *= (1 - np.clip((t - 4) / 10, 0, 1))[:, None]
        D[c['at']:c['at'] + c['n']] = e; say.append('%-10s deepest %.1f cm, moved up to %.1f' % (n, max(r[1] for _, r in k) * 100, np.linalg.norm(e, axis=1).max() * 100))
    np.save(OUT, old + D); print('\n'.join(say))

"""where the butt sits best against the shoulder, for every way of aiming: pocket.py moves.bin"""
import sys, numpy as np; sys.argv = [sys.argv[0], sys.argv[1], '/dev/null']; import push; from push import *
BODY = F[(~np.isin(np.where(BN[F][..., 2] > 127, BN[F][..., 0], BN[F][..., 1]), [6, 7, 8, 10, 11, 12, 23])).all(1)]
def deep(a):
    r, R_, U, Z = a; M = R[r]; Q = np.einsum('vij,vj->vi', M[BN[:, 0]], H) * wt + np.einsum('vij,vj->vi', M[BN[:, 1]], H) * (1 - wt); T = Q[BODY]; s = np.concatenate([T.mean(1), T[:, 0] * .6 + T[:, 1] * .2 + T[:, 2] * .2, T[:, 0] * .2 + T[:, 1] * .6 + T[:, 2] * .2, T[:, 0] * .2 + T[:, 1] * .2 + T[:, 2] * .6]); q = DOTS[::3] @ M[23].T + M[23][:, :3] @ [-R_, U, Z]; lo, hi = T.min((0, 1)), T.max((0, 1)); q = q[((q > lo) & (q < hi)).all(1)]; e, j = cKDTree(s).query(q); m = e > .004; q, e = q[m], e[m]; i = cover(q, T) > .6; eye = M[14] @ [-.033, 1.664, .09, 1]; g = M[23][:, :3].T @ (eye - M[23][:, 3]) - [-R_, U, Z]; return (e[i].max() if i.any() else 0), *g
if __name__ == '__main__':
    rows = [C[n]['at'] + k for n in ('AimA', 'AimB', 'AimC', 'AimD', 'FireB') for k in (0, C[n]['n'] // 2)]; W = [(a, u, z) for a in (0, .015, .03, .045, .06) for u in (-.03, 0) for z in (0, .03, .06, .09, .12, .15)]
    with Pool(4) as p: res = np.array(p.map(deep, [(r, *w) for w in W for r in rows], 4)).reshape(len(W), len(rows), 4)
    o = np.argsort([(d[:, 0].clip(.01).max() + .12 * z + .25 * a + .1 * abs(u)) for d, (a, u, z) in zip(res, W)])
    print('now', (res[W.index((0, 0, 0))][:, 0] * 100).round(1), 'right eye from the bore, in the rifle: left up ahead', (res[W.index((0, 0, 0))][::2, 1:] * 100).round(0).tolist())
    for i in o[:8]: print(W[i], (res[i][:, 0] * 100).round(1))

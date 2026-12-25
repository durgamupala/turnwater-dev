"""does the rifle go through his body? thru.py moves.bin [Clip or Clip>Clip:seconds, as the game blends from one into the other ...]: for every picture, how much of the rifle's middle line lies inside him (cm)"""
import sys, numpy as np, view
from view import F, P, BN, H, wt
C, R = view.load(sys.argv[1]); HAND = [7, 8, 11, 12, 23]   # his hands and forearms may touch it, and 23 is the rifle itself
f = F[~np.isin(BN[F][..., 0], HAND).any(1)]
L0, L1 = np.array([0, -.055, -.38, 1]), np.array([0, .012, .84, 1])
def pose(c, t): i = C[c]; s = min(t / i['dur'], 1) * (i['n'] - 1); r = int(s); w = s - r; return R[i['at'] + r] * (1 - w) + R[i['at'] + min(r + 1, i['n'] - 1)] * w
def within(M):
    Q = np.einsum('vij,vj->vi', M[BN[:, 0]], H) * wt + np.einsum('vij,vj->vi', M[BN[:, 1]], H) * (1 - wt); best = 0
    for off in (0,):
        a, b = M[23] @ L0, M[23] @ L1; d = b - a; n = np.linalg.norm(d); A, B, G = Q[f[:, 0]], Q[f[:, 1]], Q[f[:, 2]]; e1, e2 = B - A, G - A; p = np.cross(d, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); s = a - A; u = (s * p).sum(1) * inv; q = np.cross(s, e1); v = (q @ d) * inv; t = (e2 * q).sum(1) * inv
        h = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t < 1); T = np.sort(t[h])
        best = max(best, (T[-1] - T[0]) * n * 100 if len(T) > 1 else 0)
    return best
for a in sys.argv[2:] if __name__ == "__main__" else []:
    if '>' in a: x, y = a.split('>'); y, t0 = y.split(':'); t0 = float(t0)
    else: x, y, t0 = None, a, 0
    o = []
    for t in np.arange(0, min(C[y]['dur'], 2.2), 1 / 15):
        M = pose(y, t)
        if x and t < .16: k = t / .16; k = k * k * (3 - 2 * k); M = pose(x, t0) * (1 - k) + M * k
        o.append(within(M))
    print(a, ' '.join('%d' % v for v in o))

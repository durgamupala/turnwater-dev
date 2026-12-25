"""where the rifle goes when a man falls: tries many ways of letting go of it for one fall and keeps those where it falls clear of him. gun.py DownBackB 200"""
import sys, io, contextlib, numpy as np, json
from multiprocessing import Pool
name, many = sys.argv[1], int(sys.argv[2]); sys.argv = ['x', 'out/m.bin']
import thru, view
from moves import *
import moves as m
from falls import best, BEST
S = {}; UP = [.02]
def ini():
    with contextlib.redirect_stdout(io.StringIO()): m.starts()
    S.update(m.START)
SK = ~np.isin(view.BN[:, 0], [7, 8, 11, 12, 23]); IX = np.where(SK)[0][::3]; AL = np.c_[0 * np.linspace(-.38, .84, 14), np.linspace(-.05, .01, 14), np.linspace(-.38, .84, 14), np.ones(14)]
def look(P):
    gap, ins, turn = [], [], 0
    for i in range(4, len(P), 2):
        M = m.row(P[i]); Q = np.einsum('vij,vj->vi', M[view.BN[IX, 0]], view.H[IX]) * view.wt[IX] + np.einsum('vij,vj->vi', M[view.BN[IX, 1]], view.H[IX]) * (1 - view.wt[IX]); G = AL @ M[23].T; gap.append(np.sqrt(((G[:, None] - Q[None]) ** 2).sum(2)).min()); ins.append(thru.within(M))
    for a, b in zip(P, P[1:]): turn += np.arccos(np.clip(a.rifle[:, 2] @ b.rifle[:, 2], -1, 1))
    return np.array(gap), np.array(ins), np.degrees(turn), P[-1].rifle[1, 2]
def one(s):
    r = np.random.default_rng(s); c = dict(BEST[name])
    if s: c.update(kick=tuple((r.uniform(-1, 1, 3) * [6, 5, 4]).round(2)), toss=tuple((r.uniform(-1, 1, 3) * [1.2, .4, .6] + [0, .2, 0 if name == 'DownKnee' else .5]).round(2)), rl=round(r.uniform(.05, .16), 3), rr=round(r.uniform(.12, .26), 3))
    with contextlib.redirect_stdout(io.StringIO()): P = best(S, c)
    g, i, t, fl = look(P); k = {q: c[q] for q in ('kick', 'rl', 'rr')}; k['toss'] = c.get('toss', (0, 0, 0)); M = m.row(P[-1]); up = max(min((M[b] @ [x, 0, z, 1])[1], (M[b] @ [x, .08, z, 1])[1]) for b, x, z in ((18, .1, .13), (17, .1, -.05), (22, -.1, .13), (21, -.1, -.05))) - P[-1].p[1]; k['boots'] = round(float(up), 2)   # the rifle must not knock his legs into the air either
    fore = max(max((p.rifle @ [0, 0, z, 1])[2] for z in (-.36, .84)) for p in P[8:]) if name == 'DownKnee' else 0; k['fore'] = round(float(fore), 2)   # there is a wall of sandbags before a man who kneels
    return 6 * max(0, fore - .62) + 15 * max(0, up - UP[0]) + i.max() * .1 + 3 * max(0, .12 - g[4:].min()) / .12 + max(0, t - 110) / 60 + 4 * abs(fl), k, g.round(2)[::2].tolist(), float(i.max()), round(t), round(float(fl), 2)
if __name__ == '__main__':
    with Pool(4, ini) as p: R = p.map(one, range(many), 4)
    print('now', R[0])
    for q in sorted(R, key=lambda q: q[0])[:3]: print(q)

"""python3 cuff.py hero.json new.json
His sleeves ended in points that hung down like a torn bag. Here the last hand's breadth of each sleeve becomes a round cuff: an even edge all round the wrist, no corner out of the line."""
import json, sys, numpy as np
src = open(__file__.replace('cuff.py', 'fit.py')).read().split("def label(")[0].replace("H, Br = (json.load(open(f)) for f in sys.argv[1:3])", "H = json.load(open(sys.argv[1]))"); exec(src)
c = part(H['hero_coat2:0']); out = {}
for e in 'lr':
  h, M, s, el = frame(c, e); A = (c['p'] - h) @ M / s; w = own(c, ['lowerarm_' + e, 'hand_' + e]); on = (w > 0.5) & (A[:, 1] > el[1] + 0.03) & (np.hypot(A[:, 0], A[:, 2]) < 0.14)
  k, first, back = np.unique(np.round(A, 5), axis=0, return_index=True, return_inverse=True); back = back.ravel(); F = back[c['i']]; F = F[on[first][F].all(1)]
  E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, n = np.unique(E, axis=0, return_counts=True); rim = u[n == 1]; r = np.unique(rim); r = r[k[r][:, 1] > -0.09]; th = np.degrees(np.arctan2(k[r][:, 2], k[r][:, 0])); o = np.argsort(th)
  y0, y1 = -0.1, 0.014; mid = (k[r][:, [0, 2]].max(0) + k[r][:, [0, 2]].min(0)) / 2; axes = np.array([0.045, 0.036]); g = np.linspace(-np.pi, np.pi, 181)
  ring = lambda P: np.arctan2(P[:, 2] - mid[1], P[:, 0] - mid[0]); t = ring(k[r]); o = np.argsort(t); rad = np.hypot(k[r][:, 0] - mid[0], k[r][:, 2] - mid[1])
  dy = np.interp(g, t[o], (y1 - k[r][:, 1])[o], period=2 * np.pi); want = 1 / np.hypot(np.cos(g) / axes[0], np.sin(g) / axes[1]); size = want / np.interp(g, t[o], rad[o], period=2 * np.pi); edge = np.interp(g, t[o], k[r][:, 1][o], period=2 * np.pi)
  print(e, len(r), 'points on the edge; it ran from', k[r][:, 1].min().round(3), 'to', k[r][:, 1].max().round(3), 'and stood off', rad.min().round(3), 'to', rad.max().round(3))
  for name in ('hero_coat2:0', 'hero_coat2:1'):
    q = part(H[name]); h, M, s, el = frame(q, e); A = (q['p'] - h) @ M / s; w = own(q, ['lowerarm_' + e, 'hand_' + e]); id = np.where((w > 0.5) & (A[:, 1] > y0) & (np.hypot(A[:, 0], A[:, 2]) < 0.14))[0]
    if not len(id): print(name, 'nothing there'); continue
    B = A[id]; a = ring(B); u = np.clip((B[:, 1] - y0) / (np.interp(a, g, edge) - y0), 0, 1); u = u * u * (3 - 2 * u); f = 1 + (np.interp(a, g, size) - 1) * u; B[:, 0] = mid[0] + (B[:, 0] - mid[0]) * f; B[:, 2] = mid[1] + (B[:, 2] - mid[1]) * f; B[:, 1] += np.interp(a, g, dy) * u; new = (B * s) @ M.T + h
    P = q['p'].copy(); P[id] = new; _, ff, bb = np.unique(np.round(q['p'], 5), axis=0, return_index=True, return_inverse=True); bb = bb.ravel(); W = P[ff]; T3 = bb[q['i']]; N = np.zeros_like(W); fn = np.cross(W[T3[:, 1]] - W[T3[:, 0]], W[T3[:, 2]] - W[T3[:, 0]]); [np.add.at(N, T3[:, x], fn) for x in range(3)]; N = N[bb]; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12; N = N[id]; N *= np.where((N * q['n'][id]).sum(1) < 0, -1, 1)[:, None]
    z = out.setdefault(name, {'id': [], 'p': [], 'n': []}); z['id'] += id.tolist(); z['p'] += new.ravel().tolist(); z['n'] += N.ravel().tolist(); print(name, e, len(id))
json.dump(out, open(sys.argv[2], 'w'))

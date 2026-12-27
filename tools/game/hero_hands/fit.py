"""python3 fit.py hero.json bram.json new.json [picture.png]
The hero's hands had slid 5.5 cm out along his arms, away from their bones, so his fingers bent in the palm. Here each hand is laid back on its bones: it takes the shape
and the weights of Bram's hand (same bones, right joints), keeps its own points and picture; the sleeves come back with it, so that his arm has a man's length."""
import json, sys, numpy as np, scipy.sparse as S
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree as T
H, Br = (json.load(open(f)) for f in sys.argv[1:3]); FI = ['index', 'middle', 'ring', 'pinky', 'thumb']; PALM = 5; NARROW = np.array([0.95, 1, 0.96])
def part(m):
  return {**{k: np.array(m[k], float).reshape(-1, c) for k, c in (('p', 3), ('n', 3), ('w', 4))}, 'j': np.array(m['j']).reshape(-1, 4), 'i': np.array(m['i']).reshape(-1, 3), 'b': m['bones'], 'J': np.array([np.linalg.inv(np.array(x).reshape(4, 4).T)[:3, 3] for x in np.array(m['ib']).reshape(-1, 16)])}
def frame(m, e):
  j = lambda s: m['J'][m['b'].index(f'{s}_{e}')]; h = j('hand'); y = j('middle_03') - h; y /= np.linalg.norm(y); s = j('index_01') - j('pinky_01'); s -= y * (s @ y); s /= np.linalg.norm(s); k = np.linalg.norm(j('lowerarm') - h) / 0.27
  M = np.stack([s, y, np.cross(s, y)], 1); return h, M, k, (j('lowerarm') - h) @ M / k
def own(m, names): return (m['w'] * np.isin(m['j'], [m['b'].index(n) for n in names])).sum(1)
def label(m, e, much=0.5):
  f = np.stack([own(m, [f'{x}_0{q}_{e}' for q in (1, 2, 3)]) for x in FI], 1); return np.where(f.max(1) > much, f.argmax(1), PALM)
def normals(P, F):
  n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); N = np.zeros_like(P); [np.add.at(N, F[:, q], n) for q in range(3)]; return N / (np.linalg.norm(N, axis=1)[:, None] + 1e-12)
def surface(P, N, F, L, W, step=0.0007):
  """points all over the skin, with where each lies: its triangle and place in it"""
  a, b, c = (P[F[:, q]] for q in range(3)); n = np.ceil(np.maximum(np.linalg.norm(b - a, axis=1), np.linalg.norm(c - a, axis=1)) / step).astype(int).clip(1, 60); t, u = [], []
  for q, k in enumerate(n): g = np.array([(i / k, j / k) for i in range(k + 1) for j in range(k + 1 - i)]); t.append(np.full(len(g), q)); u.append(g)
  t, u = np.concatenate(t), np.concatenate(u); B = np.stack([1 - u.sum(1), u[:, 0], u[:, 1]], 1); mix = lambda A: (A[F[t]] * B[:, :, None]).sum(1); nn = mix(N); return mix(P), nn / (np.linalg.norm(nn, axis=1)[:, None] + 1e-9), L[F[t]].min(1), mix(W)
def run(hero, ref, e, first=None):
  h, M, k, el = frame(hero, e); near = own(hero, [n for n in hero['b'] if n.endswith('_' + e) and n.split('_')[0] in FI + ['hand', 'lowerarm']]) > 0.5; id = np.where(near)[0]; A = (hero['p'][id] - h) @ M / k; good = (np.hypot(A[:, 0], A[:, 2]) < 0.13) & (A[:, 1] > el[1] + 0.02) & (A[:, 1] < 0.4); id = id[good]; A = A[good]
  lab = label(hero, e, 0.6)[id]; key, first_i, w_ = np.unique(np.round(A, 5), axis=0, return_index=True, return_inverse=True); w_ = w_.ravel(); V = A[first_i]; L = lab[first_i]; m = len(V)
  where = -np.ones(len(hero['p']), int); where[id] = w_; F = where[hero['i']]; F = F[(F >= 0).all(1)]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
  if first is not None: # the far figure goes where the near one went
    v0, l0, v1, w1 = first; D = np.zeros_like(V); WW = np.zeros((m, w1.shape[1]))
    for l in range(6):
      q = L == l; s = l0 == l
      if q.any(): d, i = T(v0[s]).query(V[q], k=min(3, s.sum())); d = d.reshape(q.sum(), -1); i = i.reshape(q.sum(), -1); g = 1 / (d + 1e-4) ** 2; g /= g.sum(1)[:, None]; D[q] = ((v1 - v0)[s][i] * g[:, :, None]).sum(1); WW[q] = (w1[s][i] * g[:, :, None]).sum(1)
    X, Wn = V + D, WW
  else:
    h2, M2, k2, _ = frame(ref, e); C = (ref['p'] - h2) @ M2 / k2 * NARROW; lr = label(ref, e); names = hero['b']; col = {b: names.index(b) for b in ref['b'] if b in names}; RW = np.zeros((len(C), len(names)))
    for q in range(4): np.add.at(RW, (np.arange(len(C)), [col.get(ref['b'][x], 0) for x in ref['j'][:, q]]), ref['w'][:, q])
    ok = (np.hypot(C[:, 0], C[:, 2]) < 0.1) & (C[:, 1] > -0.12) & (C[:, 1] < 0.25); Fr = ref['i'][ok[ref['i']].all(1)]; ck, ci, cw = np.unique(np.round(C, 5), axis=0, return_index=True, return_inverse=True); Nr = normals(ck, cw.ravel()[Fr])[cw.ravel()]
    if (Nr[ok] * ((ref['n'] @ M2)[ok])).sum() < 0: Nr = -Nr
    SP, SN, SL, SW = surface(C, Nr, Fr, lr, RW); hand = V[:, 1] > 0.075; X = V.copy(); tree = [T(SP[(SL == l) | (SL == PALM)]) if l < 5 else T(SP) for l in range(6)]; pick = [np.where((SL == l) | (SL == PALM))[0] if l < 5 else np.arange(len(SP)) for l in range(6)]
    # each finger is first laid on its fellow by itself, the palm by the palm
    X = V * [1, 1, 1] - [0.009, 0.055, 0.004 if e == 'l' else -0.004]
    for l in range(5):
      q = L == l; s = SL == l; y = lambda P: P[P[:, 1] > np.quantile(P[:, 1], 0.45)]; a, b = V[q], SP[s]; tip = lambda P: P[P[:, 1] > P[:, 1].max() - 0.012].mean(0); f = np.clip((V[q][:, 1] - 0.15 if l < 4 else V[q][:, 1] - 0.10) / 0.05, 0, 1)[:, None]; X[q] = X[q] * (1 - f) + (V[q] + tip(b) - tip(a)) * f
    X[~hand] = V[~hand] - (X * 0 + [0.009, 0.055, 0])[~hand] * np.clip((V[~hand][:, 1:2] - el[1] - 0.03) / 0.2, 0, 1)
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); G = S.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (m, m)).tocsr(); G = ((G + G.T) > 0).astype(float); Lp = S.identity(m) - S.diags(1 / np.maximum(np.asarray(G.sum(1)).ravel(), 1)) @ G; LL = (Lp.T @ Lp).tocsc(); fixed = V[:, 1] < -0.12
    nv = normals(V, F); sign = 1 if (nv * (hero['n'][id][first_i] @ M)).sum() > 0 else -1
    for a in np.geomspace(60, 0.15, 60):
      N = normals(X, F) * sign; P = np.zeros_like(X); w = np.zeros(m)
      for l in range(6):
        q = np.where((L == l) & (X[:, 1] > -0.03))[0]
        if not len(q): continue
        d, i = tree[l].query(X[q], k=24); i = pick[l][i]; dot = (SN[i] * N[q][:, None]).sum(2); c = d + np.where(dot < 0.2, 0.05, 0) + 0.004 * (1 - dot); b = c.argmin(1); r = np.arange(len(q)); P[q] = SP[i[r, b]]; w[q] = np.where(dot[r, b] > 0.2, 1, 0) * np.exp(-(d[r, b] / 0.02) ** 2)
      w = np.where(fixed, 5, w); P[fixed] = X[fixed]; X = X + splu((a * LL + S.diags(w + 1e-4)).tocsc()).solve(w[:, None] * (P - X))
    Wn = np.zeros((m, len(names))); d = np.zeros(m)
    for l in range(6): q = np.where(L == l)[0]; dd, i = tree[l].query(X[q], k=6); Wn[q] = SW[pick[l][i]].mean(1); d[q] = dd[:, 0]
    up = X[:, 1] < -0.03; la = names.index('lowerarm_' + e); ow = np.zeros((m, len(names))); [np.add.at(ow, (np.arange(m), hero['j'][id][first_i][:, q]), hero['w'][id][first_i][:, q]) for q in range(4)]; low = X[:, 1] < -0.1; Wn[low] = ow[low]; on = X[:, 1] > 0.0
    print(e, m, 'points; off Bram\'s hand by', (np.quantile(d[on], [0.5, 0.9, 0.99, 1]) * 1000).round(2), 'mm; tip', X[:, 1].max().round(3))
  # torn bits of an old shirt cuff stood out round the wrist like thorns: they go inside the arm
  from scipy.sparse.csgraph import connected_components; E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]]]); _, c = connected_components(S.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (m, m)), directed=False); big = np.bincount(c).argmax(); bit = (c != big) & (X[:, 1] < 0.08); X = np.where(bit[:, None], [0, -0.06, 0], X); print('thorns put away', bit.sum())
  o = np.argsort(-Wn, axis=1)[:, :4]; ww = np.take_along_axis(Wn, o, 1); ww /= ww.sum(1)[:, None]; NN = normals(X, F); old = hero['n'][id] @ M
  if (NN[w_] * old).sum() < 0: NN = -NN
  new = (X[w_] * k) @ M.T + h
  return {'id': id, 'p': new, 'n': NN[w_] @ M.T, 'j': o[w_], 'w': ww[w_]}, (V, L, X, Wn), (X, F)
out, show = {}, {}
near, far, coat, but = (part(H[k]) for k in ('hero_lod0:0', 'hero_lod1:0', 'hero_coat2:0', 'hero_coat2:1')); ref = part(Br['bram_lod0:0'])
for e in 'lr':
  a, first, show[e] = run(near, ref, e); b, _, show[e + '1'] = run(far, ref, e, first)
  for k, g in (('hero_lod0:0', a), ('hero_lod1:0', b)): o = out.setdefault(k, {q: [] for q in 'id p n j w'.split()}); [o[q].extend(np.asarray(g[q]).ravel().tolist()) for q in o]
  for k, c in (('hero_coat2:0', coat), ('hero_coat2:1', but)):
    h, M, s, el = frame(c, e); A = (c['p'] - h) @ M / s; w = own(c, ['lowerarm_' + e]); id = np.where((w > 0.5) & (A[:, 1] > el[1] + 0.03))[0]
    if not len(id): continue
    u = np.clip((A[id][:, 1] - el[1] - 0.03) / (0.075 - el[1] - 0.03), 0, 1.1); A[id] -= np.outer(u, [0.007, 0.05, 0]); o = out.setdefault(k, {'id': [], 'p': []}); o['id'] += id.tolist(); o['p'] += ((A[id] * s) @ M.T + h).ravel().tolist(); print(k, e, len(id), 'sleeve ends at', np.quantile(A[id][:, 1], [0.95, 1]).round(3))
for k, o in out.items(): assert np.abs(o['p']).max() <= 1
json.dump(out, open(sys.argv[3], 'w'))
if len(sys.argv) > 4:
  import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.collections import PolyCollection
  fig, ax = plt.subplots(2, 4, figsize=(24, 14))
  for r, e in enumerate('lr'):
    for c, (s, a, b, d, g) in enumerate([(e, 0, 1, 2, 1), (e, 0, 1, 2, -1), (e, 2, 1, 0, 1), (e + '1', 0, 1, 2, 1)]):
      X, F = show[s]; Q = X[F]; Q = Q[Q[:, :, 1].min(1) > -0.04]; Q = Q[np.argsort(g * Q[:, :, d].mean(1))]; n = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9; sh = 0.4 + 0.55 * np.abs(n[:, d]); ax[r, c].add_collection(PolyCollection(Q[:, :, [a, b]], facecolors=[(x, x * .85, x * .75) for x in sh], edgecolors='k', linewidths=0.15)); h, M, k, _ = frame(near, e)
      for f, co in zip(FI, 'rgbmc'): q = np.array([(near['J'][near['b'].index(f'{f}_0{i}_{e}')] - h) @ M / k for i in (1, 2, 3)]); ax[r, c].plot(q[:, a], q[:, b], '-o', c=co)
      ax[r, c].autoscale(); ax[r, c].set_aspect('equal'); ax[r, c].grid(alpha=.4)
  plt.tight_layout(); plt.savefig(sys.argv[4], dpi=60)

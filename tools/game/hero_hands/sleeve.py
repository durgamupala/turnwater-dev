"""python3 sleeve.py hero.json new.json
His coat sleeves were one tube, 16 cm wide from the shoulder to the hand, and bent like a stuffed bag. Here they are cut like a real overcoat's:
full at the upper arm, narrower at the elbow, narrow at the wrist; and the bend happens at the elbow, not over a hand's length of arm."""
import json, sys, numpy as np
src = open(__file__.replace('sleeve.py', 'fit.py')).read().split("def surface(")[0].replace("H, Br = (json.load(open(f)) for f in sys.argv[1:3])", "H = json.load(open(sys.argv[1]))"); exec(src)
AT = [-0.24, -0.16, -0.06, 0.0, 0.08, 0.16, 0.24]; WIDE = [0, 0.079, 0.075, 0.070, 0.067, 0.061, 0.054]  # from the elbow along the arm, and how far the cloth stands off its middle there; the coat is made 1.21 times as big as he is, so 0.07 is 5.8 cm
c = part(H['hero_coat2:0']); out = {}
def along(m, e):
  j = lambda s: m['J'][m['b'].index(f'{s}_{e}')]; A, E, C = j('upperarm'), j('lowerarm'), j('hand'); v = (C - A) / np.linalg.norm(C - A); t = (m['p'] - E) @ v; return E, v, t, own(m, [f'{s}_{e}' for s in ('upperarm', 'lowerarm', 'hand')]), np.linalg.norm(C - E)
for e in 'lr':
  E, v, t, arm, L = along(c, e); R = c['p'] - E - np.outer(t, v); on = arm > 0.6; g = np.arange(-0.26, L + 0.04, 0.01); mid, size = [], []
  for y in g:
    q = R[on & (abs(t - y) < 0.022)]; m = (q.max(0) + q.min(0)) / 2 if len(q) > 6 else mid[-1]; mid.append(m); size.append(np.linalg.norm(q - m, axis=1).mean() if len(q) > 6 else size[-1])
  mid, size = np.array(mid), np.array(size); k = np.ones(3) / 3; size = np.convolve(np.pad(size, 1, 'edge'), k, 'valid'); mid = np.stack([np.convolve(np.pad(mid[:, i], 1, 'edge'), k, 'valid') for i in range(3)], 1)
  for name in ('hero_coat2:0', 'hero_coat2:1'):
    m = part(H[name]); E, v, t, arm, L = along(m, e); id = np.where((arm > 0.6) & (t > -0.24) & (t < L + 0.02))[0]
    if not len(id): continue
    T = t[id]; M = np.stack([np.interp(T, g, mid[:, i]) for i in range(3)], 1); want = np.interp(T, AT, WIDE) / np.interp(T, g, size); fade = np.clip((T + 0.24) / 0.09, 0, 1); fade = fade * fade * (3 - 2 * fade)
    # the cuff has its own shape already: it only stays
    f = 1 + (np.minimum(want, 1) - 1) * fade * np.clip((L + 0.005 - T) / 0.05, 0, 1); r = m['p'][id] - E - np.outer(T, v); P = E + np.outer(T, v) + M + (r - M) * f[:, None]
    P0 = m['p'].copy(); m['p'][id] = P; key, back = np.unique(np.round(P0, 5), axis=0, return_inverse=True); back = back.ravel(); pos = np.zeros_like(key); pos[back] = m['p']; N = normals(pos, back[m['i']])[back] if len(m['i']) else m['n']
    if (N[id] * m['n'][id]).sum() < 0: N = -N
    old = normals(key, back[m['i']])[back]; old = -old if (old[id] * m['n'][id]).sum() < 0 else old; n = m['n'][id] + N[id] - old[id]; n /= np.linalg.norm(n, axis=1)[:, None]
    W, J = m['w'][id].copy(), m['j'][id].copy(); lo, up = m['b'].index('lowerarm_' + e), m['b'].index('upperarm_' + e); s = np.clip((T + 0.03) / 0.07, 0, 1); s = s * s * (3 - 2 * s); near = np.clip((T + 0.2) / 0.06, 0, 1) * np.clip((0.2 - T) / 0.06, 0, 1)
    for q in range(len(id)):
      if near[q] <= 0: continue
      a = {}; [a.__setitem__(j, a.get(j, 0) + w) for j, w in zip(J[q], W[q]) if w > 0]; both = a.get(lo, 0) + a.get(up, 0); rest = {j: w for j, w in a.items() if j not in (lo, up)}; new = a.get(lo, 0) * (1 - near[q]) + both * s[q] * near[q]; a = {**rest, lo: new, up: both - new}; top = sorted(a.items(), key=lambda x: -x[1])[:4]; top += [(0, 0)] * (4 - len(top)); J[q] = [x[0] for x in top]; W[q] = [x[1] for x in top]; W[q] /= W[q].sum()
    o = out.setdefault(name, {'id': [], 'p': [], 'n': [], 'j': [], 'w': []}); o['id'] += id.tolist(); [o[k].extend(x.ravel().tolist()) for k, x in (('p', P), ('n', n), ('j', J), ('w', W))]; print(e, name, len(id), 'points, narrowed to', f.min().round(2))
# the end of his bare arm inside the sleeve was as wide as the old sleeve
for name in ('hero_lod0:0', 'hero_lod1:0'):
  for e in 'lr':
    m = part(H[name]); E, v, t, arm, L = along(m, e); r = m['p'] - E - np.outer(t, v); d = np.linalg.norm(r, axis=1); id = np.where((arm > 0.6) & (t > 0) & (t < L - 0.035) & (d > 0.03))[0]
    if not len(id): continue
    k = np.clip((L - 0.035 - t[id]) / 0.02, 0, 1); f = 1 + (0.03 / d[id] - 1) * k; o = out.setdefault(name, {'id': [], 'p': []}); o['id'] += id.tolist(); o['p'] += (E + np.outer(t[id], v) + r[id] * f[:, None]).ravel().tolist(); print(e, name, len(id), 'points of the bare arm drawn in')
json.dump(out, open(sys.argv[2], 'w'))

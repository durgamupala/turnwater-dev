"""The face of stone that has just been broken: python3 torn.py TEXDIR
A plain patch of a rock scan (Poly Haven, dry_riverbed_rock, CC0), laid over itself many times until no joint, crack or
seam is left. With the scan as it is, every torn block carries joints of a wall and looks like planks. Writes TEXDIR/own_torn."""
import json, os, sys

import numpy as np
from PIL import Image

tex = sys.argv[1]; src = f'{tex}/dry_riverbed_rock/'; out = f'{tex}/own_torn'; os.makedirs(out, exist_ok=True); N = 1024
A = [np.asarray(Image.open(f'{src}{k}_1k.jpg').convert('RGB'), 'f4') for k in ('Diffuse', 'nor_gl', 'Rough')]; x0, x1, y0, y1 = 70, 470, 385, 545          # one big stone without a joint
r = np.random.default_rng(5); S = 140; g = np.minimum(np.arange(S) + .5, S - np.arange(S) - .5) / (S * .28); g = np.clip(g, 0, 1); g = g * g * (3 - 2 * g); m = np.minimum(g[:, None], g[None]); O = [np.zeros((N, N, 3), 'f4') for _ in A]
at = [(i * 85 + r.integers(-12, 12), j * 85 + r.integers(-12, 12)) for i in range(13) for j in range(13)]; r.shuffle(at)
for y, x in at:
    u, v = r.integers(x0, x1 - S), r.integers(y0, y1 - S); Y, X = np.ix_((y + np.arange(S)) % N, (x + np.arange(S)) % N)
    for o, a in zip(O, A): o[Y, X] += (a[v:v + S, u:u + S] - o[Y, X]) * m[..., None]
O[0] = np.clip((O[0] - O[0].mean((0, 1))) * 1.15 + O[0].mean((0, 1)), 0, 255)
for o, k in zip(O, ('Diffuse', 'nor_gl', 'Rough')): Image.fromarray(o.astype('u1')).save(f'{out}/{k}_1k.jpg', quality=93)

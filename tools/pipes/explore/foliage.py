"""A picture of leaves for woods, hedges and bushes seen from some way off, painted here (nothing borrowed): layer on layer of leaves,
dark and bluish at the bottom, light and warm on top, gathered in clumps so that a flat face reads as many small crowns.
python3 foliage.py TEXDIR   -> TEXDIR/own_foliage/{Diffuse,nor_gl,Rough}_1k.jpg, m.json"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
N = 1024; out = os.path.join(sys.argv[1], 'own_foliage'); os.makedirs(out, exist_ok=True); r = np.random.default_rng(5)
col = Image.new('RGB', (N, N), (23, 32, 18)); hgt = Image.new('L', (N, N), 0); dc, dh = ImageDraw.Draw(col), ImageDraw.Draw(hgt)
clumps = [((i + r.uniform(.1, .9)) * N / 7, (j + r.uniform(.1, .9)) * N / 7, r.uniform(72, 112)) for i in range(7) for j in range(7)]; ang = lambda a, b: (a - b + N / 2) % N - N / 2
LAYERS = [((27, 38, 21), 60, 4200), ((41, 57, 28), 105, 3000), ((60, 80, 37), 150, 2300), ((84, 105, 48), 200, 1700), ((112, 132, 62), 245, 900)]
for k, (c, h, n) in enumerate(LAYERS):
    for _ in range(n):
        x, y = r.random(2) * N; d = min(math.hypot(ang(x, cx), ang(y, cy)) / R for cx, cy, R in clumps)
        if k and d > 1.45 - .20 * k + r.uniform(-.1, .1): continue          # the higher the layer, the nearer to the middle of a clump
        a = r.random() * math.pi; l = r.uniform(9, 17); w = l * r.uniform(.42, .62); s = r.uniform(.84, 1.16); f = tuple(int(min(255, v * s * q)) for v, q in zip(c, (r.uniform(.94, 1.10), 1, r.uniform(.9, 1.1))))
        P = [(l * math.cos(t) * (1 if abs(math.cos(t)) < .8 else 1.12), w * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)[:-1]]
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                if not (-30 < x + ox < N + 30 and -30 < y + oy < N + 30): continue
                Q = [(x + ox + p * math.cos(a) - q * math.sin(a), y + oy + p * math.sin(a) + q * math.cos(a)) for p, q in P]; dc.polygon(Q, fill=f); dh.polygon(Q, fill=int(h * s) if h * s < 255 else 255)
soft = lambda im, s: np.asarray(Image.fromarray(np.tile(np.asarray(im), (2, 2) + (1,) * (np.asarray(im).ndim - 2))).filter(ImageFilter.GaussianBlur(s)))[N // 2:N // 2 + N, N // 2:N // 2 + N]          # wraps
roll = lambda a: np.roll(a, (N // 2, N // 2), (0, 1)); C = roll(soft(col, .8)); H = roll(soft(hgt, 1.6)).astype('f4') / 255
x = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * 5; y = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) * 5; m = np.dstack([-x, y, np.ones_like(x)]); m = m / np.linalg.norm(m, axis=2, keepdims=True) * .5 + .5
Image.fromarray(C).save(out + '/Diffuse_1k.jpg', quality=93); Image.fromarray((m * 255).astype('u1')).save(out + '/nor_gl_1k.jpg', quality=93); Image.new('RGB', (N, N), (205,) * 3).save(out + '/Rough_1k.jpg'); U = 'file://' + os.path.abspath(out); json.dump(dict(i=dict(dimensions=[6000, 6000]), f={q: {'1k': {'jpg': {'url': f'{U}/{q}_1k.jpg'}}} for q in ('Diffuse', 'Rough', 'nor_gl')}), open(out + '/m.json', 'w'))

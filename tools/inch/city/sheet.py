# The pictures of the city on the hill, all from pictures that are already in the game: python3 tools/inch/city/sheet.py HOUSEATLAS TOWERATLAS TREES OUTDIR
# (the first two are the colour pictures inside town_house_a.glb and town_clock_tower.glb; TREES is inch/air/air_trees.ktx2 as png)
import sys, os, numpy as np
from PIL import Image, ImageFilter
G = os.path.join(os.path.dirname(__file__), '../../../game/public/'); H, T, TR, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
op = lambda p, s=None: (lambda a: a.resize((s, s), Image.LANCZOS) if s else a)(Image.open(p).convert('RGB')); arr = lambda i: np.asarray(i).astype(float) / 255; img = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('uint8'))
def tone(a, sat, mul): g = a @ np.array([.3, .59, .11]); return (g[..., None] + (a - g[..., None]) * sat) * np.array(mul)
s = np.zeros((1536, 1024, 3)); h = arr(op(H, 1024)).copy()
h[0:256, 256:512] = tone(h[0:256, 256:512], .4, (1.12, 1.03, .88)); h[256:512, 0:256] = tone(h[256:512, 0:256], .32, (1.5, 1.3, 1.06))  # brick and clay tiles: brown, nothing red
h[0:256, 768:] = tone(h[0:256, 768:], 1, (1.35, 1.35, 1.38)); h[256:512, 512:768] = tone(h[256:512, 512:768], .8, (1.6, 1.55, 1.5)); s[:1024] = h; s[1024:, :512] = arr(op(T, 512))
bur = arr(op(G + 'foot/bags/burlap.webp', 256)); cre = arr(op(G + 'next/home/crease_d.webp', 256)); s[1024:1280, 512:768] = (.86 + (tone(bur, .25, (1, 1, 1)) - .45) * .5) * np.array([.98, .95, .86]) * (.55 + cre * .75)
s[1024:1280, 768:] = tone(arr(op(G + 'tex/pbr/rough_wood_d.webp', 256)), .9, (1.25, 1.14, .98)); q = s[1024:1280, 768:]
for i in range(8): q[:, i * 32:i * 32 + 2] *= .45; q[:, i * 32 + 2:i * 32 + 32] *= .86 + .28 * ((i * 37 % 11) / 11)
s[1280:, 512:768] = tone(arr(op(G + 'tex/pbr/thatch_roof_angled_d.webp', 256)), 1, (2.3, 2.02, 1.6)); s[1280:, 768:] = arr(op(G + 'tex/pbr/dry_riverbed_rock_d.webp', 256)) * .5 + arr(op(G + 'battle/soil.webp', 256)) * .6
img(s).save(OUT + '/sheet.webp', quality=86, method=6)
for n, f, q in [('grass', 'foot/grass_a.webp', 80), ('mud', 'tex/pbr/brown_mud_02_d.webp', 80), ('pave', 'next/home/cobble_d.webp', 82)]: op(G + f, 512).save(f'{OUT}/{n}.webp', quality=q, method=6)
t = Image.open(TR).convert('RGBA'); t.save(OUT + '/trees.webp', quality=84, method=6, exact=True)
# the lie of the land, 260 m across: red = bare earth, green = dry grass, blue = shade and light (gullies running down, sheep tracks across, hummocks)
N = 1024; R = np.random.default_rng(4); y, x = np.mgrid[0:N, 0:N] / N * 260 - 130; r = np.hypot(x, y); a = np.arctan2(y, x)
def noise(px, py, seed):
    g = np.random.default_rng(seed).random((256, 256)); X = np.floor(px).astype(int); Y = np.floor(py).astype(int); u = px - X; v = py - Y; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); f = lambda i, j: g[(Y + j) % 256, (X + i) % 256]
    return (f(0, 0) * (1 - u) + f(1, 0) * u) * (1 - v) + (f(0, 1) * (1 - u) + f(1, 1) * u) * v
def fbm(px, py, seed, o=5): t = 0; w = 0
fb = lambda px, py, sd, o=5: sum(noise(px * 2 ** k, py * 2 ** k, sd + k) * .5 ** k for k in range(o)) / sum(.5 ** k for k in range(o))
wx = x + 14 * (fb(x / 30, y / 30, 1) - .5) * 2; wy = y + 14 * (fb(x / 30, y / 30, 11) - .5) * 2; big = fb(wx / 34, wy / 34, 21); mid = fb(wx / 9, wy / 9, 31); fine = fb(x / 2.2, y / 2.2, 41, 4)
aw = a + .25 * (fb(x / 24, y / 24, 51) - .5); gul = np.abs(fb(aw * 9 + 40, r / 60, 61, 3) - .5) * 2; gully = np.clip(1 - gul / .13, 0, 1) * np.clip((r - 25) / 30, 0, 1) * np.clip((118 - r) / 25, 0, 1)
rw = r + 7 * (fb(x / 18, y / 18, 71) - .5) * 2; track = np.clip(1 - np.abs((rw / 9.5) % 1 - .5) / .07, 0, 1) * np.clip((fb(x / 20, y / 20, 81) - .48) * 9, 0, 1)
top = np.clip((19 - r + 6 * (mid - .5)) / 7, 0, 1); bare = np.clip((big - .56) * 5 + (mid - .5) * 2.4, 0, .75) + gully * .55 + track * .6 + top * .85 + np.clip((fine - .66) * 3, 0, .4)
dry = np.clip(.5 + (fb(wx / 22, wy / 22, 91) - .5) * 3.2 + (fine - .5) * .8, 0, 1); hum = fb(x / 5, y / 5, 101, 5); gx = np.gradient(ndi := hum * 9 + mid * 14 + fine * 2.2 - gully * 5, axis=1); gy = np.gradient(ndi, axis=0)
shade = np.clip(.5 + (gx * .8 + gy * .45) * 1.5 - gully * .12, 0, 1); scrub = np.clip((fb(x / 6, y / 6, 111, 4) - .63) * 9, 0, 1) * np.clip((r - 60) / 40, 0, 1); shade = shade * (1 - .45 * scrub); bare *= 1 - scrub
img(np.stack([bare, dry, shade], -1)).save(OUT + '/land.webp', quality=82, method=6)

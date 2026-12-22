#!/usr/bin/env python3
"""Deck surface maps for the Highward fight deck (numpy + PIL). Real Poly Haven CC0 scans (2k jpg, PH_DIR) resized and
graded in the IMAGE (a Mix-multiply tint never reaches the glb: highward 20 Dec), plus three procedural maps of things
that are drawn, not scanned: steel bar grating, PV module glass, the blank wayfinding pylon face (no text, no brand).
  python3 tex_deck.py PH_DIR OUT_DIR"""
import sys, os, math
import numpy as np
from PIL import Image, ImageFilter
PH, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
def lin(a): return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
def srgb(a): a = np.clip(a, 0, 1); return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(a, 1 / 2.4) - 0.055)
def save(a, name, mode='RGB'): Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), mode).save(os.path.join(OUT, name)); print('TEX', name, a.shape)
def scan(k, size, sat=1.0, gain=1.0, warm=(1, 1, 1)):
  d = np.asarray(Image.open(os.path.join(PH, '%s_Diffuse_2k.jpg' % k)).convert('RGB').resize((size, size), Image.LANCZOS)) / 255.0
  L = lin(d); g = L.mean(2, keepdims=True); L = (g + (L - g) * sat) * gain * np.array(warm)[None, None, :]
  save(srgb(L), k + '_d.png')
  for m in ('nor_gl', 'arm'):
    im = Image.open(os.path.join(PH, '%s_%s_2k.jpg' % (k, m))).convert('RGB').resize((size, size), Image.LANCZOS)
    im.save(os.path.join(OUT, '%s_%s.png' % (k, 'n' if m == 'nor_gl' else 'arm')))
  print('SCAN', k, size, 'mean lin %.3f' % L.mean())
scan('large_floor_tiles_02', 2048, sat=0.45, gain=1.0, warm=(1.05, 1.0, 0.93))   # round 3: at 1.3 the plaza read blown white from the hall
scan('granite_tile_04', 1024, sat=0.2, gain=1.9, warm=(1.05, 1.0, 0.92))   # pale silver-grey granite (was a dark blue slab in the fight plaza)
scan('rectangular_paving', 1024, sat=0.55, gain=0.95)
scan('wood_floor_deck', 1024, sat=0.12, gain=1.7, warm=(1.0, 0.98, 0.95))   # silver-weathered hardwood: the red-brown grade read as a rust mosaic from range (round 3 D4)
scan('worn_asphalt', 1024, sat=0.3, gain=1.1)

# steel bar grating: 30 mm bar pitch, 100 mm cross-bar pitch, bars 5 mm thick seen from above; dark void under it
N = 512; tile_m = 0.6; px = tile_m / N; yy, xx = np.mgrid[0:N, 0:N] * px
bar = (np.abs(((xx + 0.015) % 0.03) - 0.015) < 0.0028); cross = (np.abs(((yy + 0.05) % 0.1) - 0.05) < 0.0035)
h = np.maximum(bar * 1.0, cross * 0.85)
hb = np.asarray(Image.fromarray((h * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))) / 255.0
steel = np.array([0.33, 0.33, 0.32]); void = np.array([0.025, 0.025, 0.028])
rng = np.random.default_rng(3); grime = 1 - 0.18 * np.asarray(Image.fromarray((rng.random((64, 64)) * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC)) / 255.0
col = void[None, None] * (1 - hb[..., None]) + steel[None, None] * hb[..., None] * grime[..., None]
save(srgb(col), 'grating_d.png')
gy, gx = np.gradient(hb * 6.0); n = np.dstack([-gx, gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
save(n * 0.5 + 0.5, 'grating_n.png')
arm = np.dstack([0.4 + 0.6 * hb, 0.55 - 0.2 * hb, 0.9 * hb]); save(arm, 'grating_arm.png')

# PV module: 6 x 10 monocrystalline cells (156 mm, chamfered corners) behind glass, silver busbars, white backsheet gaps
N = 512; W_, H_ = 1.0, 1.65; img = np.zeros((N, N, 3)); yy, xx = np.mgrid[0:N, 0:N] / N
cx, cy = xx * 6, yy * 10; fx, fy = cx % 1, cy % 1
cell = (fx > 0.03) & (fx < 0.97) & (fy > 0.03) & (fy < 0.97) & ((np.minimum(fx, 1 - fx) + np.minimum(fy, 1 - fy)) > 0.12)
img[:] = np.array([0.55, 0.56, 0.58])                        # backsheet between cells
img[cell] = np.array([0.018, 0.024, 0.05])                    # cell (dark blue-black)
bus = cell & ((np.abs(fx - 0.25) < 0.008) | (np.abs(fx - 0.5) < 0.008) | (np.abs(fx - 0.75) < 0.008))
img[bus] = np.array([0.45, 0.45, 0.46])
fing = cell & (np.abs((fy * 40) % 1 - 0.5) < 0.05); img[fing] = img[fing] * 0.6 + 0.4 * np.array([0.12, 0.13, 0.16])
frame = (xx < 0.012) | (xx > 0.988) | (yy < 0.007) | (yy > 0.993); img[frame] = np.array([0.3, 0.3, 0.31])
save(srgb(img), 'pv_d.png')

# wayfinding pylon face: an abstract district map (rings = islands, lines = bridges and the tram), arrow pictograms; no text
N = 512; yy, xx = np.mgrid[0:N, 0:N] / N; img = np.zeros((N, N, 3)) + np.array([0.012, 0.016, 0.022])
def ring(cx, cy, r, w, col):
  d = np.abs(np.hypot(xx - cx, (yy - cy) * 0.5) - r); m = np.clip(1 - d / w, 0, 1)[..., None]; return m * np.array(col)
def seg(x0, y0, x1, y1, w, col):
  p = np.dstack([xx - x0, (yy - y0) * 0.5]); dv = np.array([x1 - x0, (y1 - y0) * 0.5]); t = np.clip((p @ dv) / (dv @ dv), 0, 1)
  q = p - t[..., None] * dv; d = np.hypot(q[..., 0], q[..., 1]); return np.clip(1 - d / w, 0, 1)[..., None] * np.array(col)
img += ring(0.35, 0.3, 0.12, 0.006, (0.5, 0.62, 0.7)) + ring(0.72, 0.42, 0.1, 0.006, (0.5, 0.62, 0.7))
img += seg(0.47, 0.32, 0.62, 0.4, 0.008, (0.95, 0.78, 0.45)) + ring(0.35, 0.3, 0.05, 0.004, (0.6, 0.6, 0.62))
img += seg(0.1, 0.6, 0.35, 0.36, 0.004, (0.4, 0.75, 0.6))
for k, yv in enumerate((0.7, 0.8, 0.9)):   # three arrow pictograms (left, ahead, right) on the lower panel
  cxk = 0.5; ang = (-1, 0, 1)[k] * math.pi / 2
  ax, ay = math.sin(ang), -math.cos(ang)
  img += seg(cxk - 0.06 * ax, yv - 0.03 * ay, cxk + 0.06 * ax, yv + 0.03 * ay, 0.012, (0.9, 0.9, 0.88))
  img += seg(cxk + 0.06 * ax, yv + 0.03 * ay, cxk + 0.06 * ax - 0.04 * (ax * 0.7 - ay * 0.7), yv + 0.03 * ay - 0.02 * (ay * 0.7 + ax * 0.7), 0.012, (0.9, 0.9, 0.88))
  img += seg(cxk + 0.06 * ax, yv + 0.03 * ay, cxk + 0.06 * ax - 0.04 * (ax * 0.7 + ay * 0.7), yv + 0.03 * ay - 0.02 * (ay * 0.7 - ax * 0.7), 0.012, (0.9, 0.9, 0.88))
save(np.clip(img, 0, 1), 'sign_e.png')

# cast stone (planters, bed kerbs, benches, the parapet upstand) from the pipeline's own scan, 1k; bed soil 512
HWT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tex2k')
for src, dst, size in (('smooth_concrete_floor', 'cast', 1024),):
  for m in ('n', 'arm'):
    Image.open(os.path.join(HWT, '%s_%s.webp' % (src, m))).convert('RGB').resize((size, size), Image.LANCZOS).save(os.path.join(OUT, '%s_%s.png' % (dst, m)))
  # tex2k's copy is graded to the bridge's warm sandstone (lin 0.09/0.05/0.02): regrade to pale cast stone from its luminance
  d = lin(np.asarray(Image.open(os.path.join(HWT, '%s_d.webp' % src)).convert('RGB').resize((size, size), Image.LANCZOS)) / 255.0)
  g = d.mean(2, keepdims=True); g = g / g.mean() * 0.27; save(srgb(g * np.array([1.03, 1.0, 0.95])[None, None, :]), dst + '_d.png')
  print('CAST', src, '->', dst, size)
GT = os.environ.get('GAME_TEX', '/home/user/g6/game/public/tex/pbr')
for m in ('d', 'n'):
  Image.open(os.path.join(GT, 'brown_mud_02_%s.webp' % m)).convert('RGB').resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, 'soil_%s.png' % m))
scan('leafy_grass', 1024, sat=0.8, gain=0.75, warm=(0.62, 1.0, 0.55))   # sedum / meadow mat on the cell roof (mottled per vertex in roof.py)

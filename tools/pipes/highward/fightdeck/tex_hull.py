#!/usr/bin/env python3
"""Hull weathering bake for hw_district_island (fight-deck round, 22 Dec). numpy + PIL only.
One UNIQUE map over the whole cell cladding (u = bearing 0..2pi, v = height 0..H): the review (batch2 D4) found the
tiled exterior_wall_cladding scan at 0.06 repeats drew a woven moire and blocky brick-tone blotches ("pixel mosaic").
A real painted shell weathers by where water runs, so the map is drawn from the build's own layout: panel rows and
bay plates (faint joint lines), soft paint-batch tones per plate, rain streaks that start under every ledge that sheds
water (roof scuppers, galleries, ring girders) and fade downward, a sun-faded crown, a grimier bowl under the cloud
line. Everything is soft-edged (gaussian, mip friendly): no texel-sized blocks anywhere.
  python3 tex_hull.py SPEC.json OUT_PREFIX [W H]   -> OUT_PREFIX_d.png (sRGB) + OUT_PREFIX_layout.json"""
import sys, json, math
import numpy as np
from PIL import Image
spec = json.load(open(sys.argv[1])); F = spec['fit']; OUT = sys.argv[2]
W = int(sys.argv[3]) if len(sys.argv) > 3 else 4096; H = int(sys.argv[4]) if len(sys.argv) > 4 else 2048
HT = float(spec.get('size', 375.0))   # v spans 0..HT metres
rng = np.random.default_rng(int(F.get('seed', 7)) + 1222)
D, Dt = F['keel_d'], F['tip_d']; HB = float(F.get('keel_panel_m', 20.0)); NB = 32; NS = int(F.get('keel_strips', 1))
zs = [Dt * (k / 8) ** 2 for k in range(2, 9)] + [Dt + HB * k for k in range(1, int((D - Dt) / HB) + 1)]
if zs[-1] < D - 1.0: zs.append(D - 1.0)
zs = sorted(set(round(z, 3) for z in zs)); bands = F.get('keel_bands') or [1.0]

px_u = 2 * math.pi * 96.0 / W   # metres per texel round the drum
px_v = HT / H
def blur(a, sx, sy):
  """gaussian blur, wrapped in u (the hull is a ring), mirrored in v"""
  h, w = a.shape; b = np.concatenate([a, a[::-1]], 0)
  fy = np.fft.fftfreq(2 * h)[:, None]; fx = np.fft.fftfreq(w)[None, :]
  g = np.exp(-2 * (math.pi ** 2) * ((fx * sx) ** 2 + (fy * sy) ** 2))
  return np.real(np.fft.ifft2(np.fft.fft2(b) * g))[:h]
def fbm(oct_, base, amp=0.5):
  out = np.zeros((H, W)); a = 1.0; s = base; tot = 0
  for _ in range(oct_):
    n = blur(rng.standard_normal((H, W)), s, s * px_u / px_v)   # isotropic in metres
    n /= n.std() + 1e-9; out += a * n; tot += a; a *= amp; s /= 2.0
  return out / tot
def row(z): return int(round((1 - z / HT) * (H - 1)))
z_of = (1 - (np.arange(H) + 0.5) / H) * HT   # height of each image row (row 0 = top)

base = np.full((H, W), 1.0)
# paint batches per plate (bay x row), soft: +-3.5 % and the spec's colour bands (counted down from the deck)
for j in range(len(zs) - 1):
  z0, z1 = zs[j], zs[j + 1]; r0, r1 = row(z1), row(z0)
  bnd = bands[(len(zs) - 2 - j) % len(bands)] if zs[j] >= Dt else 1.0
  for i in range(NB):
    c0, c1 = int(W * i / NB), int(W * (i + 1) / NB)
    base[r0:r1, c0:c1] = bnd * (1.0 + rng.uniform(-0.035, 0.035))
base[row(zs[0]):, :] = 1.0
base = blur(base, 1.2, 1.2)   # plate edges soft (no hard steps the bilinear filter turns into stairs)
# joint lines: row joints and the plate seams inside each bay (faint), antialiased 1.5 texel
joint = np.zeros((H, W))
for z in zs:
  joint[max(0, row(z) - 1):row(z) + 1, :] = 1.0
for i in range(NB * NS):
  c = int(round(W * i / (NB * NS))) % W
  joint[:, c] = np.maximum(joint[:, c], 0.45 if i % NS else 1.0)
joint[row(Dt * (2 / 8) ** 2):, :] *= 0.4
joint = blur(joint, 0.7, 0.7); joint /= max(joint.max(), 1e-6)
# soft mottle (large) + fine paint mottle
mott = 0.06 * fbm(4, 60.0) + 0.02 * fbm(3, 8.0)
# rain streaks: sources are the ledges that shed water
streak = np.zeros((H, W))
def streaks(z_src, n, length_m, strength, width_px=(0.8, 2.4), cols=None):
  r0 = row(z_src)
  if r0 >= H - 2: return
  cs = cols if cols is not None else rng.uniform(0, W, n)
  for c in cs:
    L = length_m * rng.uniform(0.4, 1.3) / px_v; s = strength * rng.uniform(0.4, 1.0)
    rr = np.arange(r0, min(H, r0 + int(L * 2.2)))
    if len(rr) < 2: continue
    prof = s * np.exp(-(rr - r0) / max(L, 1.0)) * (0.75 + 0.25 * np.sin((rr - r0) * rng.uniform(0.02, 0.08) + rng.uniform(0, 6)))
    wd = rng.uniform(*width_px); cc = int(c) % W
    for dc in range(-int(3 * wd) - 1, int(3 * wd) + 2):
      wgt = math.exp(-0.5 * (dc / wd) ** 2)
      streak[rr, (cc + dc) % W] += prof * wgt
NS_ = int(F.get('roof_scuppers', 24))
streaks(D, 0, 80.0, 0.32, (3.0, 6.0), cols=[W * (k + 0.5) / NS_ for k in range(NS_)])   # under every roof scupper
streaks(D, 110, 20.0, 0.09, (3.0, 8.0))                             # roof edge drip line
for zg in (D - 6.0, D - 46.0): streaks(zg - 0.6, 80, 14.0, 0.08, (3.0, 8.0))   # service galleries
rm = float(F.get('keel_ring_m', 60.0))
for zr in [Dt + rm * k for k in range(int((D - Dt) / rm) + 1)]: streaks(zr, 70, 22.0, 0.08, (3.0, 8.0))
for z in zs[:-1]: streaks(z, 25, 8.0, 0.05, (3.0, 7.0))              # each plate row lip
for k in range(NB):                                                   # down every frame rib
  streaks(D - 1.0, 0, 140.0, 0.08, (2.0, 3.5), cols=[W * k / NB + rng.uniform(-3, 3)])
# broad wash fields: water sheets down whole plates in a few places (wide, faint)
for c in rng.uniform(0, W, 40): 
  z0 = rng.uniform(Dt, D); r0 = row(z0); L = rng.uniform(20, 60) / px_v; wd = rng.uniform(8, 30)
  rr = np.arange(r0, min(H, r0 + int(L * 2))); cc = np.arange(-int(3 * wd), int(3 * wd) + 1)
  streak[np.ix_(rr, (int(c) + cc) % W)] += 0.05 * np.exp(-(rr - r0) / L)[:, None] * np.exp(-0.5 * (cc / wd) ** 2)[None, :]
streak = blur(streak, 2.5, 3.0)
# light: the sun-faded crown, the grimier bowl under the cloud line, a darker belly toward the tip lamp
light = 1.0 + 0.05 * np.clip((z_of - (D - 40)) / 40, 0, 1)[:, None]
belly = 1.0 - 0.16 * np.clip((Dt - z_of) / Dt, 0, 1)[:, None] ** 1.4 - 0.05 * np.clip((Dt + 30 - z_of) / 60, 0, 1)[:, None]
belly = belly * (1.0 - 0.06 * np.clip(fbm(3, 30.0), -1, 1) * np.clip((Dt - z_of) / Dt, 0, 1)[:, None])
tone = base * (1 + mott) * light * belly * (1 - 0.16 * joint) * (1 - np.clip(streak, 0, 0.6))
paint = np.array(F.get('skin', (0.215, 0.215, 0.21)))   # linear albedo of the paint
grime = np.array([0.82, 0.8, 0.76])                         # streaks lean warm-grey (soot + dust), never black
st = np.clip(streak, 0, 0.6)[..., None]
lin = tone[..., None] * paint[None, None, :] * (1 - st * (1 - grime)[None, None, :])
lin = np.clip(lin, 0.02, 0.6)
srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1 / 2.4) - 0.055)
Image.fromarray((srgb * 255 + 0.5).astype(np.uint8), 'RGB').save(OUT + '_d.png')
json.dump({'W': W, 'H': H, 'HT': HT, 'zs': zs, 'NB': NB, 'NS': NS, 'mean_lin': float(lin.mean()),
           'texel_m': [px_u, px_v]}, open(OUT + '_layout.json', 'w'))
print('HULL_TEX', OUT + '_d.png', W, H, 'mean lin %.3f' % lin.mean(), 'texel %.2f x %.2f m' % (px_u, px_v))

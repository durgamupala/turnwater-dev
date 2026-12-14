#!/usr/bin/env python3
"""Synthetic field shot for the paste gate's planted-fault tests (numpy + PIL, CPU, no Blender; job 43, 12 Dec).
A lumpy stone (real Poly Haven rock_face_03 texture) on real forest_ground_04 litter, sun from the left plus sky light,
cast shadow, soft contact occlusion, leaves and twigs (cut from the same ground photo) laid over the base, lens blur and
sensor grain: what a good composite looks like. Writes OUT.png and prop_shot's UPMASK twin OUT.png.up.png (subject pixels
red where they face up, green elsewhere). Each fault changes one thing a real paste-up gets wrong:
  floating   stone 22 px above the ground, shadow off to the side, no occlusion, no litter
  sunk       stone pushed 30 px into the ground, cut by a straight line
  blot       a black painted-on blot under the base instead of occlusion
  cutout     stone rendered sharp over a ground photo blurred 2.6 px
  clean_cg   no sensor grain on the stone (a clean CG render over a grainy photo)
  blue_shade stone lit by a clear midday sky, pasted into a golden-hour plate (use with warm=True)
  clean_line nothing on the ground breaks the base line (no litter)"""
import os
import numpy as np
from PIL import Image
TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'public', 'tex', 'pbr')
FAULTS = ('floating', 'sunk', 'blot', 'cutout', 'clean_cg', 'blue_shade', 'clean_line')

def lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
def blur(a, r):
  k = int(3 * r) + 1; t = np.arange(-k, k + 1); w = np.exp(-t * t / (2 * r * r)); w /= w.sum()
  a = np.pad(a, ((k, k), (k, k), (0, 0)), mode='reflect')
  a = sum(w[i] * a[i:i + a.shape[0] - 2 * k] for i in range(2 * k + 1))
  return sum(w[i] * a[:, i:i + a.shape[1] - 2 * k] for i in range(2 * k + 1))
def _tex(name, size): return lin(np.asarray(Image.open(os.path.join(TEX, name)).convert('RGB').resize((size, size)), np.float32) / 255)

def shot(path, fault=None, seed=3, warm=False, subject='rock_face_03_d.webp'):
  assert fault in (None,) + FAULTS, fault
  rng = np.random.default_rng(seed); H, W = 360, 480
  g = _tex('forest_ground_04_d.webp', 640)[:H, :W]
  rock = _tex(subject, 400); rockt = np.zeros((H, W, 3), np.float32); rockt[:, :400] = rock[:H]; rockt[:, 400:] = rock[:H, :80]
  sun = np.array([1.0, 0.95, 0.85]) * 2.2; sky = np.array([0.55, 0.65, 0.85]) * 0.55
  if warm: sun = np.array([1.0, 0.8, 0.55]) * 2.2; sky = np.array([0.8, 0.62, 0.45]) * 0.55   # golden-hour plate
  cx, base_y, rx, ry = 240, 300, 95, 75
  lift = {'floating': -22, 'sunk': 30}.get(fault, 0); cy = base_y - ry + lift
  Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
  u = (X - cx) / rx; v = (Y - cy) / ry; r2 = u * u + v * v
  ang = np.arctan2(v, u); wob = 1 + 0.06 * np.sin(3 * ang + 1) + 0.04 * np.sin(7 * ang); obj = r2 < wob ** 2   # lumpy outline
  nz = np.sqrt(np.clip(1 - r2 / wob ** 2, 0, 1)); N = np.stack([u, v, nz * 1.2], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True)
  Ld = np.array([-0.6, -0.55, 0.58]); Ld /= np.linalg.norm(Ld); cosl = np.clip(N @ Ld, 0, 1)
  skyl = np.array([0.45, 0.6, 1.0]) * 0.55 if fault == 'blue_shade' else sky
  sub = rockt * (sun * cosl[..., None] + skyl * (0.6 + 0.4 * nz[..., None]))
  sh = (((X - (cx + rx * 0.8)) / (rx * 1.2)) ** 2 + ((Y - (base_y - 22 + lift)) / 16) ** 2) < 1   # cast shadow, right and back
  if fault == 'floating': sh = (((X - (cx + rx * 1.4)) / (rx * 1.2)) ** 2 + ((Y - (base_y + 10)) / (ry * 0.25)) ** 2) < 1
  ground = g * np.where(sh[..., None], sky, sun * 0.62 + sky)
  base = np.full(W, -1); cols = np.where(obj.any(0))[0]
  for x in cols: base[x] = np.where(obj[:, x])[0].max()
  ao = np.ones((H, W), np.float32)
  if fault not in ('floating', 'sunk'):
    for x in cols:
      d = Y[:, x] - base[x]; m = (d > -6) & (d < 40)
      ao[m, x] = (1 - 1.0 * (d[m] < 14)) if fault == 'blot' else 1 - 0.5 * np.exp(-np.maximum(d[m], 0) / 6)
  img = np.where(obj[..., None], sub, ground); mask = obj.copy()
  if fault == 'sunk': cut = base_y + 4; m = obj & (Y > cut); img[m] = ground[m]; mask = obj & ~(Y > cut)
  if fault not in ('floating', 'sunk', 'clean_line'):   # litter over the base edge, cut from the same ground photo
    gsrc = g * (sun * 0.62 + sky)
    for _ in range(70):
      x0 = int(rng.uniform(cols.min() + 4, cols.max() - 4)); y0 = int(base[x0]) - int(rng.uniform(0, 5))
      a, b = rng.uniform(2.5, 6), rng.uniform(1.5, 3); th = rng.uniform(0, np.pi)
      dx, dy = X - x0, Y - y0; xr = dx * np.cos(th) + dy * np.sin(th); yr = -dx * np.sin(th) + dy * np.cos(th)
      lm = (xr / a) ** 2 + (yr / b) ** 2 < 1; sx, sy = int(rng.uniform(0, W - 20)), int(rng.uniform(0, H - 20))
      img[lm] = gsrc[np.clip(Y[lm] - y0 + sy, 0, H - 1).astype(int), np.clip(X[lm] - x0 + sx, 0, W - 1).astype(int)]; mask &= ~lm
  img = img * np.where(mask[..., None], 1.0, ao[..., None])
  out = srgb(img / 1.6)
  out = np.where(mask[..., None], out, blur(out, 2.6)) if fault == 'cutout' else blur(out, 0.8)
  grain = rng.normal(0, 0.018, (H, W, 1)).astype(np.float32) * np.ones((1, 1, 3), np.float32) + rng.normal(0, 0.006, (H, W, 3))
  if fault == 'clean_cg': grain = np.where(mask[..., None], 0, grain)
  Image.fromarray((np.clip(out + grain, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path)
  up = np.zeros((H, W, 3), np.uint8); upf = mask & (N[..., 1] < -0.45); up[upf, 0] = 255; up[mask & ~upf, 1] = 255
  Image.fromarray(up).save(path + '.up.png'); return path

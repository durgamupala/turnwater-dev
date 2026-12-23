#!/usr/bin/env python3
"""Battlefield props shared atlas (town round, 22-23 Dec): ONE 512 px texture set (base colour + OpenGL normal) for every
battlefield piece in the fields outside Deadstill (camp tents, camp kit, dry-stone field walls, post-and-rail fences),
so each piece is one material / one draw call and all of them share the same image data.

  python3 atlas.py OUT [--src DIR]     -> OUT/bf_atlas_d.png, OUT/bf_atlas_n.png, OUT/cells.json

cells.json: {'cells': {name: {'uv': [x0, y0, x1, y1] (image space, v down, usable area inside a 4 px pad),
'size_m': metres the cell spans (u, v) or None}}} - the same format as buildings/town/mesh.py Atlas reads.
Sources: Poly Haven CC0 scans (rock_face_03 for stone, weathered_planks for timber, rough_linen for the canvas
weave relief); everything else is drawn here. Per-piece tone, mud, moss, lichen and soot ride on COLOR_0 (a linear
multiplier), so the cells are kept light and fairly neutral: a multiplier can only darken.
"""
import json, os, sys, urllib.request
import numpy as np
from PIL import Image, ImageFilter

A = 512
UA = {'User-Agent': 'tw-pipeline'}
PAD = 4
# name: (x, y, w, h, kind, size_m)
CELLS = {
  'stone':  (0, 0, 256, 256, 'scan', (0.9, 0.9)),
  'canvas': (256, 0, 256, 256, 'canvas', (2.0, 2.0)),
  'wood':   (0, 256, 256, 128, 'wood', (1.2, 0.30)),
  'moss':   (0, 384, 128, 128, 'gen', None),
  'earth':  (128, 384, 128, 128, 'gen', None),
  'iron':   (256, 256, 64, 64, 'gen', None),
  'rope':   (320, 256, 64, 64, 'gen', None),
  'wool':   (384, 256, 64, 64, 'gen', None),
  'blanket': (448, 256, 64, 64, 'gen', None),
  'ash':    (256, 320, 64, 64, 'gen', None),
  'ember':  (320, 320, 64, 64, 'gen', None),
  'walnut': (384, 320, 64, 64, 'gen', None),
  'steel':  (448, 320, 64, 64, 'gen', None),
  'core':   (256, 384, 64, 64, 'gen', None),
  'leather': (320, 384, 64, 64, 'gen', None),
  'khaki':  (384, 384, 64, 64, 'gen', None),
  'crate':  (448, 384, 64, 64, 'gen', None),
  'rubber': (256, 448, 64, 64, 'gen', None),
  'paint':  (320, 448, 64, 64, 'gen', None),
  'straw':  (384, 448, 64, 64, 'gen', None),
  'soot':   (448, 448, 64, 64, 'gen', None),
}
SCANS = {'stone': 'rock_face_03', 'wood': 'weathered_planks', 'canvas': 'rough_linen'}

def lin(a): return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
def srgb(a): a = np.clip(a, 0, 1); return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)

def fetch(src, asset):
  out = {}
  for k in ('Diffuse', 'nor_gl'):
    p = os.path.join(src, '%s_%s_1k.jpg' % (asset, k))
    if not os.path.exists(p):
      f = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + asset, headers=UA), timeout=60).read())
      open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(f[k]['1k']['jpg']['url'], headers=UA), timeout=120).read())
    out[k] = np.asarray(Image.open(p).convert('RGB')).astype(np.float32) / 255.0
  return out

def rs(a, w, h):
  return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS)).astype(np.float32) / 255.0

def fbm(h, w, seed, oct=5, base=4):
  r = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
  for o in range(oct):
    n = base * 2 ** o; g = r.random((n + 1, n + 1)).astype(np.float32)
    out += amp * np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(np.float32) / 255.0
    tot += amp; amp *= 0.5
  return out / tot

def grade(lin_rgb, mean, tint, contrast=1.0):
  """lin_rgb: linear colour; push luminance to mean (linear), keep relative detail * contrast, tint (rgb multipliers)"""
  L = lin_rgb.mean(-1, keepdims=True); m = L.mean()
  Ln = mean * (1 + contrast * (L / max(m, 1e-4) - 1))
  return np.clip(Ln * np.array(tint, np.float32), 0, 1)

def build(out, src):
  os.makedirs(out, exist_ok=True); os.makedirs(src, exist_ok=True)
  D = np.zeros((A, A, 3), np.float32); Nn = np.zeros((A, A, 3), np.float32); Nn[...] = (0.5, 0.5, 1.0)
  cells = {}
  for name, (x, y, w, h, kind, size) in CELLS.items():
    r = np.random.default_rng(abs(hash(name)) % 2 ** 31)
    nrm = None
    if kind == 'scan':     # stone: dry boulder scan, a 0.9 m window, regraded to a cool mid grey (linear 0.30)
      s = fetch(src, SCANS[name]); d = lin(rs(s['Diffuse'], w, h)); nrm = rs(s['nor_gl'], w, h)
      col = grade(d, 0.205, (1.12, 1.0, 0.84), contrast=0.85)   # round 2: warm weathered gritstone (the cool boulder scan read as blue marble)
      # crustose lichen: pale grey-green and ochre spots (a COLOR_0 multiplier can only darken, so lichen lives here)
      sp1 = fbm(h, w, 71, 4, 16); sp2 = fbm(h, w, 72, 3, 24)
      li = 0.55 * np.clip((sp1 - 0.70) * 9, 0, 1)[..., None]; oc = 0.6 * np.clip((sp2 - 0.76) * 9, 0, 1)[..., None]
      col = col * (1 - li) + np.array((0.33, 0.34, 0.28), np.float32) * li
      col = col * (1 - oc) + np.array((0.36, 0.28, 0.12), np.float32) * oc
      nrm = 0.5 + (nrm - 0.5) * 0.6; nrm[..., 2] = 1.0   # glb_audit albedo: half the used texels must stay under linear 0.3
    elif kind == 'wood':   # silver-grey weathered split/sawn timber, grain along u: anisotropic noise + checks (drawn,
      # the plank scan's joints and nail heads would run along every rail)
      g = np.zeros((h, w), np.float32)
      for k, (sy, amp) in enumerate(((2, 0.12), (6, 0.18), (24, 0.3), (64, 0.3), (160, 0.25))):   # low-frequency blobs read as milky smears on rails
        n_ = r.random((sy + 1, 5 + k)).astype(np.float32)
        g += amp * np.asarray(Image.fromarray((n_ * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(np.float32) / 255.0
      g /= 1.15; fine = fbm(h, w, 5, 3, 8)
      checks = np.zeros((h, w), np.float32)
      for _ in range(5):   # weather checks: thin dark splits along the grain
        y0 = r.integers(4, h - 4); x0 = r.integers(0, w - 60); L = r.integers(40, 140)
        checks[y0:y0 + 1, x0:x0 + L] = 0.5
      checks = np.asarray(Image.fromarray((checks * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))).astype(np.float32) / 255
      L_ = 0.21 * (1 + 0.85 * (g - 0.5) + 0.35 * (fine - 0.5)) * (1 - 0.35 * checks)   # 0.75 read as black dashes on gate bars at 2.6 m
      col = np.clip(L_[..., None] * np.array((1.08, 0.97, 0.80), np.float32), 0, 1)   # warm weathered oak (cool olive-grey read wrong)
      hgt = g * 0.6 - checks * 1.5; gy, gx = np.gradient(hgt * 6)
      nrm = np.dstack([0.5 - gx * 0.5, 0.5 + gy * 0.5, np.ones_like(gx)]); nrm[..., :2] = np.clip(nrm[..., :2], 0, 1)
    elif kind == 'canvas':   # weathered cotton duck: off-white, broad mottling + faint weave from the linen scan
      s = fetch(src, SCANS[name]); wv = rs(s['Diffuse'], w, h).mean(-1); wv = (wv - wv.mean()) / (wv.std() + 1e-4)
      m = fbm(h, w, 11, 5, 3); st = fbm(h, w, 12, 4, 6)
      L = 0.25 * (1 + 0.05 * (m - 0.5) * 2 + 0.07 * wv - 0.08 * np.clip(st - 0.62, 0, 1) * 4)   # round 2: panels map continuously, so weave + stains can live here   # near-flat: quads map their own windows, so mottling here showed as a patchwork; tone lives in COLOR_0
      col = np.clip(L[..., None] * np.array((1.06, 0.97, 0.80), np.float32), 0, 1)
      nrm = rs(s['nor_gl'], w, h); nrm = 0.5 + (nrm - 0.5) * 0.35; nrm[..., 2] = np.sqrt(np.clip(1 - ((nrm[..., 0] - .5) * 2) ** 2 - ((nrm[..., 1] - .5) * 2) ** 2, 0, 1)) * 0.5 + 0.5
    else:
      n1 = fbm(h, w, r.integers(1e6), 4, 4); n2 = fbm(h, w, r.integers(1e6), 3, 12)
      base = {'moss': (0.13, 0.17, 0.05), 'earth': (0.11, 0.085, 0.06), 'iron': (0.055, 0.052, 0.05), 'rope': (0.40, 0.33, 0.22),
              'wool': (0.16, 0.145, 0.12), 'blanket': (0.30, 0.07, 0.05), 'ash': (0.30, 0.29, 0.27), 'ember': (0.55, 0.16, 0.03),
              'walnut': (0.075, 0.042, 0.022), 'steel': (0.09, 0.09, 0.095), 'core': (0.035, 0.033, 0.03), 'leather': (0.16, 0.085, 0.04),
              'khaki': (0.22, 0.19, 0.13), 'crate': (0.20, 0.15, 0.10), 'rubber': (0.06, 0.062, 0.055), 'paint': (0.08, 0.10, 0.07),
              'straw': (0.55, 0.45, 0.24), 'soot': (0.03, 0.028, 0.026)}[name]
      v = 1 + 0.35 * (n1 - 0.5) + 0.25 * (n2 - 0.5)
      if name == 'blanket':   # grey army blanket with a dark red stripe band in the cell's middle third
        yy = np.linspace(0, 1, h)[:, None]; stripe = ((yy > 0.38) & (yy < 0.62)).astype(np.float32)
        b = np.array((0.24, 0.23, 0.21)) * (1 - stripe[..., None]) + np.array(base) * stripe[..., None]
        col = b * v[..., None]
      elif name == 'crate':   # sawn deal boards (grain along u), dark joints every 16 px, nail heads near the joints
        gr = np.zeros((h, w), np.float32); rr_ = np.random.default_rng(5)
        for sy, amp in ((3, 0.5), (12, 0.3), (40, 0.25)):
          n_ = rr_.random((sy + 1, 4)).astype(np.float32); gr += amp * np.asarray(Image.fromarray((n_ * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(np.float32) / 255.0
        gr /= 1.05; yy = (np.arange(h) % 16)[:, None]; j = (yy < 1).astype(np.float32) * np.ones((1, w), np.float32)
        nail = np.zeros((h, w), np.float32)
        for y0 in range(3, h, 16):
          for x0 in (5, w - 6): nail[y0:y0 + 2, x0:x0 + 2] = 1
        col = np.array(base) * ((0.75 + 0.5 * gr) * (1 - 0.65 * j) * (1 - 0.5 * nail) * v)[..., None]
      elif name == 'ember':
        col = np.array(base) * (0.6 + 0.8 * n2)[..., None]; col[..., 0] = np.clip(col[..., 0], 0, 1)
      else:
        col = np.array(base) * v[..., None]
      col = np.clip(col, 0, 1).astype(np.float32)
    D[y:y + h, x:x + w] = col
    if nrm is not None: Nn[y:y + h, x:x + w] = nrm[..., :3]
    cells[name] = {'uv': [(x + PAD) / A, (y + PAD) / A, (x + w - PAD) / A, (y + h - PAD) / A], 'size_m': list(size) if size else None, 'px': [x, y, w, h]}
  Image.fromarray((srgb(D) * 255 + 0.5).astype(np.uint8)).save(os.path.join(out, 'bf_atlas_d.png'))
  Image.fromarray((np.clip(Nn, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(out, 'bf_atlas_n.png'))
  json.dump({'px': A, 'cells': cells}, open(os.path.join(out, 'cells.json'), 'w'), indent=1)
  print('ATLAS', out, len(cells), 'cells')

if __name__ == '__main__':
  a = sys.argv[1:]; out = a[0]; src = a[a.index('--src') + 1] if '--src' in a else os.path.join(out, 'src')
  build(out, src)

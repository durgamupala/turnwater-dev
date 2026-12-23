#!/usr/bin/env python3
"""Town material atlas (Deadstill, town round 22 Dec): every stone, slate, timber and iron surface of the town's
buildings in ONE 2048 px texture set (base colour, OpenGL normal, glTF metal-roughness), so a building is one draw call
with one material, and the houses reuse the tower's materials. Also written at 1024 px for the far (LOD1) versions.

Cells come from Poly Haven CC0 scans (api.polyhaven.com, dl.polyhaven.org) or are generated here:
  tile   a whole tiling scan, kept tileable: the cell is padded with WRAPPED texels (PAD), so mipmaps of a face that ends
         on the tile edge pull in the scan's own opposite edge, never the next cell (no coloured seams at distance).
         Geometry using a tile cell is cut on the scan's world-size grid (cells.json 'size_m') and maps each piece into
         [0, 1] of the cell (town/mesh.py Region) - an atlas cell can not repeat by itself.
  crop   one block of dressed stone cut out of the ashlar scan between its joints (quoins, sills, lintels, steps,
         copings): a joint line never crosses a quoin face. Padded by edge clamp.
  gen    drawn here: clock dial (no numerals, no text), painted iron, bell bronze, verdigris copper, lead.
Writes OUT/town_atlas_{2048,1024}_{d,n,mr}.png + OUT/cells.json (uv rect of each cell's usable area, world size).
  python3 atlas.py OUT [--src DIR]        (DIR: Poly Haven 2k jpgs, fetched when missing)
"""
import json, os, sys, math, urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

UA = {'User-Agent': 'tw-pipeline'}
A = 2048
# name: (kind, source asset or None, x, y, w, h, pad, world size m (tile) or crop box in the 2k source (x0,y0,x1,y1), rough range, metal)
CELLS = {
  'rubble':  ('tile', 'old_stone_wall',      0,    0, 1024, 1024, 16, 2.0, None, 0.0),   # random rubble, lime mortar (2 m scan)
  'ashlar':  ('tile', 'medieval_blocks_03',  1024, 0, 1024, 1024, 16, 2.0, None, 0.0),
  'slate':   ('tile', 'roof_slates_03',      0, 1024, 512, 512, 12, (3.0, 2.486), (0.62, 0.82), 0.0),
  'planks':  ('tile', 'weathered_planks',    512, 1024, 512, 512, 12, 2.0, None, 0.0),
  'dial':    ('gen',  None,                  1024, 1024, 512, 512, 8, None, None, 0.0),
  'dressed0': ('crop', 'medieval_blocks_03', 1536, 1024, 512, 256, 8, (300, 24, 948, 388), None, 0.0),
  'dressed1': ('crop', 'medieval_blocks_03', 1536, 1280, 512, 256, 8, (600, 436, 1332, 800), None, 0.0),
  'dressed2': ('crop', 'medieval_blocks_03', 1536, 1536, 512, 256, 8, (1200, 850, 2010, 1224), None, 0.0),
  'dressed3': ('crop', 'medieval_blocks_03', 1536, 1792, 512, 256, 8, (664, 1274, 1516, 1640), None, 0.0),
  'dressed4': ('crop', 'medieval_blocks_03', 1024, 1536, 512, 256, 8, (400, 1690, 1016, 2032), None, 0.0),
  'plaster': ('tile', 'painted_plaster_wall', 512, 1536, 512, 512, 12, 2.0, None, 0.0),
  'iron':    ('gen',  'rusty_metal_02',      0, 1536, 256, 256, 8, 1.0, None, 0.0),
  'bronze':  ('gen',  'rusty_metal_02',      256, 1536, 256, 256, 8, 1.0, None, 1.0),
  'verdigris': ('gen', 'green_metal_rust',   0, 1792, 256, 256, 8, 1.0, None, 0.0),
  'lead':    ('gen',  'rusty_metal_02',      256, 1792, 256, 256, 8, 1.0, None, 0.0),
  'oak':     ('tile', 'weathered_planks',    1024, 1792, 256, 256, 8, 2.0, None, 0.0),   # door leaf, louvres: same scan, darker tone (gen tint below)
  'soot':    ('tile', 'medieval_blocks_03',  1280, 1792, 256, 256, 8, 2.0, None, 0.0),   # inside the belfry / room boxes behind glass: the ashlar, dark
}

# a scan that is not tileable as a whole: the tiling part of it (roof_slates_03 has a ridge row at the top and a lead
# edge at the bottom; 24 courses of 70.7 px between them repeat)
SRC_BOX = {'slate': (0, 200, 2048, 1897)}

def lin(a): return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
def srgb(a): a = np.clip(a, 0, 1); return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)

def fetch(src, asset):
  out = {}
  for k, key in (('d', 'Diffuse'), ('n', 'nor_gl'), ('r', 'Rough')):
    p = os.path.join(src, '%s_%s_2k.jpg' % (asset, key))
    if not os.path.exists(p):
      f = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + asset, headers=UA), timeout=60).read())
      open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(f[key]['2k']['jpg']['url'], headers=UA), timeout=120).read())
    out[k] = np.asarray(Image.open(p).convert('RGB' if k != 'r' else 'L')).astype(np.float32) / 255.0
  return out

def resize(a, w, h):
  ch = a.shape[2] if a.ndim == 3 else 1
  im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8).reshape(a.shape[0], a.shape[1]) if ch == 1 else (np.clip(a, 0, 1) * 255).astype(np.uint8))
  return np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255.0

def wrap_pad(a, pad):
  return np.pad(a, ((pad, pad), (pad, pad)) + ((0, 0),) * (a.ndim - 2), mode='wrap')
def edge_pad(a, pad):
  return np.pad(a, ((pad, pad), (pad, pad)) + ((0, 0),) * (a.ndim - 2), mode='edge')

STONE_HUE = np.array([1.13, 0.99, 0.80])   # one local stone for rubble, ashlar and every dressed block: linear rgb / luminance
def stone_palette(d, tone):
  """pull a stone scan onto the town's one stone (a warm grey limestone): luminance pattern kept, chroma mostly replaced
  by STONE_HUE (a quarter of the scan's own colour variation survives), mean luminance set to 0.15 x tone. Rubble,
  ashlar and dressed crops then read as one quarry (review batch8: orange rubble vs grey-beige quoins read as brick)"""
  L_ = lin(d); Y = (L_ * np.array([0.2126, 0.7152, 0.0722])).sum(2, keepdims=True)
  ch = L_ / np.maximum(Y, 1e-4); ch = STONE_HUE + (np.clip(ch, 0.4, 2.0) - ch.reshape(-1, 3).mean(0)) * 0.25
  Y = Y * (0.15 * tone / max(1e-4, float(Y.mean())))
  return srgb(Y * ch)

def noise2(h, w, scale, seed):
  g = np.random.default_rng(seed); s = max(2, int(scale))
  small = g.random((s, s)).astype(np.float32)
  im = Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(max(1.0, w / s / 2.5)))
  a = np.asarray(im).astype(np.float32) / 255.0; return (a - a.min()) / max(1e-6, a.max() - a.min())   # smooth, full 0..1 (no blocky cells)

def gen_dial(n):
  """cream painted iron dial: black chapter ring, 12 bar hour marks, 60 minute ticks, no numerals, no text; weathered"""
  S = 4 * n; im = Image.new('RGB', (S, S), (214, 204, 178)); d = ImageDraw.Draw(im); c = S / 2; R = S / 2 * 0.985
  black = (24, 22, 20)
  d.ellipse([c - R, c - R, c + R, c + R], fill=(36, 33, 30))                # outer black band (to the bezel)
  r1 = R * 0.955; d.ellipse([c - r1, c - r1, c + r1, c + r1], fill=(214, 204, 178))
  ro, ri = R * 0.93, R * 0.86                                              # minute track lines
  for rr, wdt in ((ro, S * 0.006), (ri, S * 0.004)): d.ellipse([c - rr, c - rr, c + rr, c + rr], outline=black, width=int(max(2, wdt)))
  for k in range(60):
    a = 2 * math.pi * k / 60; s_, c_ = math.sin(a), math.cos(a); big = k % 5 == 0
    r_a = R * (0.70 if big else 0.86); r_b = ro; w_ = S * (0.026 if big else 0.006)
    p = lambda r, o: (c + s_ * r + c_ * o, c - c_ * r + s_ * o)
    d.polygon([p(r_a, -w_ / 2), p(r_b, -w_ / 2), p(r_b, w_ / 2), p(r_a, w_ / 2)], fill=black)
  ri2 = R * 0.66; d.ellipse([c - ri2, c - ri2, c + ri2, c + ri2], outline=black, width=int(S * 0.004))
  a = np.asarray(im.resize((n, n), Image.LANCZOS)).astype(np.float32) / 255.0
  # age: grime gathered low on the dial, a little rust bloom, paint mottle
  yy, xx = np.mgrid[0:n, 0:n] / n
  mott = noise2(n, n, 18, 3) * 0.6 + noise2(n, n, 70, 4) * 0.4
  grime = np.clip((yy - 0.45) * 1.4, 0, 1) * (0.35 + 0.65 * noise2(n, n, 10, 5)) * 0.32
  a = a * (1 - grime[..., None] * np.array([0.9, 1.0, 1.15])) * (0.92 + 0.12 * mott[..., None])
  return np.clip(a, 0, 1)

def build(out, src):
  os.makedirs(out, exist_ok=True); os.makedirs(src, exist_ok=True)
  D = np.zeros((A, A, 3), np.float32); N = np.zeros((A, A, 3), np.float32); N[...] = (0.5, 0.5, 1.0)
  MR = np.zeros((A, A, 3), np.float32); MR[..., 0] = 1.0; MR[..., 1] = 0.85
  meta = {}
  for name, (kind, asset, x, y, w, h, pad, size, rr, metal) in CELLS.items():
    iw, ih = w - 2 * pad, h - 2 * pad
    if kind == 'tile':
      s = fetch(src, asset); bx = SRC_BOX.get(name, (0, 0, 2048, 2048))
      d, n, r = (resize(s[k][bx[1]:bx[3], bx[0]:bx[2]], iw, ih) for k in ('d', 'n', 'r'))
      if rr: r = rr[0] + (rr[1] - rr[0]) * (r - r.min()) / max(1e-6, r.max() - r.min())
      if name in ('rubble', 'ashlar', 'soot'): d = stone_palette(d, 1.0 if name != 'rubble' else 0.93)
      if name == 'oak': d = srgb(lin(d) * np.array([0.95, 0.82, 0.7]) * 1.05)                # door/louvre boards: browner oak
      if name == 'soot': d = srgb(lin(d) * 0.22)                                               # chamber walls behind glass/louvres
      if name == 'plaster': d = srgb(lin(d) * np.array([0.78, 0.74, 0.66]))                   # old limewash, not paper white
      if name == 'slate': d = srgb(lin(d) * np.array([0.78, 0.84, 0.92]))                      # blue-grey Welsh-type slate
      P = wrap_pad
    elif kind == 'crop':
      s = fetch(src, asset); x0, y0, x1, y1 = size
      d, n, r = (resize(s[k][y0:y1, x0:x1], iw, ih) for k in ('d', 'n', 'r')); P = edge_pad
      L_ = lin(stone_palette(d, 1.1))
      bl = lin(np.asarray(Image.fromarray((srgb(L_) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9))).astype(np.float32) / 255.0)
      d = srgb((L_ * 0.5 + bl * 0.5) * 0.8)              # dressed (tooled) faces: half the scan's pit contrast, matched to the weathered ashlar
      n = 0.5 + (n - 0.5) * 0.45; n[..., 2] = np.maximum(n[..., 2], 0.5)   # pitched faces read rough, not foamy, close up
    else:
      P = edge_pad
      if name == 'dial':
        d = gen_dial(iw); n = np.zeros((ih, iw, 3), np.float32) + (0.5, 0.5, 1.0); r = np.full((ih, iw), 0.55, np.float32)
      else:
        s = fetch(src, asset); d0, n, r0 = (resize(s[k], iw, ih) for k in ('d', 'n', 'r')); L = lin(d0)
        rust = np.clip(((L[..., 0] - L[..., 2]) * 3.0 - 0.55) * 2.2, 0, 1) * np.clip((noise2(ih, iw, 7, 21) - 0.62) * 3.5, 0, 1)   # only the worst of the scan's rust, in a few patches
        if name == 'iron':      # black painted wrought iron, rust coming through at edges and pits
          base = np.array([0.032, 0.031, 0.030]) * (0.85 + 0.3 * noise2(ih, iw, 24, 11)[..., None])
          d = srgb(base * (1 - rust[..., None]) + np.array([0.13, 0.055, 0.025]) * rust[..., None]); r = 0.68 + 0.2 * rust
          n = 0.5 + (n - 0.5) * 0.5; n[..., 2] = 1.0
        elif name == 'bronze':  # bell metal: dark weathered bronze, patina in the pits
          base = np.array([0.42, 0.28, 0.13]) * (0.75 + 0.4 * noise2(ih, iw, 12, 12)[..., None])   # bright enough to read in the dark belfry
          pat = np.clip(rust * 2.0 + (noise2(ih, iw, 9, 16) - 0.6) * 1.5, 0, 1)[..., None] * 0.5
          d = srgb(base * (1 - pat) + np.array([0.09, 0.2, 0.15]) * pat); r = 0.42 + 0.3 * pat[..., 0]
        elif name == 'verdigris':   # copper weathered to patina (finial, vane, dial bezels)
          g = noise2(ih, iw, 16, 13); g2 = noise2(ih, iw, 60, 14)
          base = np.array([0.075, 0.15, 0.12]) * (0.7 + 0.45 * g[..., None]) * (0.85 + 0.3 * g2[..., None])
          dark = np.clip(1.0 - L.mean(2) * 6, 0, 1)[..., None] * 0.35
          d = srgb(base * (1 - dark) + np.array([0.05, 0.06, 0.045]) * dark); r = np.full((ih, iw), 0.7, np.float32) + 0.15 * g
        elif name == 'lead':        # lead rolls and flashing: dull grey with white carbonate bloom
          g = noise2(ih, iw, 20, 15)
          base = np.array([0.105, 0.11, 0.115]) * (0.85 + 0.3 * g[..., None]) + 0.05 * np.clip(L.mean(2) - 0.35, 0, 1)[..., None]
          d = srgb(base); r = np.full((ih, iw), 0.72, np.float32)
      if name in ('iron', 'bronze', 'verdigris', 'lead'): r = np.clip(r, 0.35, 0.95)
    if d.ndim == 2: d = np.repeat(d[..., None], 3, 2)
    D[y:y + h, x:x + w] = P(d, pad); N[y:y + h, x:x + w] = P(n, pad)
    MR[y:y + h, x:x + w, 1] = P(np.clip(r, 0.45 if metal == 0 and name not in ('iron', 'bronze', 'verdigris', 'lead', 'dial') else 0.3, 1.0), pad)
    MR[y:y + h, x:x + w, 2] = metal
    # uv rect of the usable (unpadded) area; glTF uv: u right, v DOWN from the top-left of the image
    meta[name] = {'kind': kind, 'asset': asset, 'uv': [(x + pad) / A, (y + pad) / A, (x + w - pad) / A, (y + h - pad) / A],
                  'size_m': size if kind == 'tile' else None, 'px': [x, y, w, h], 'pad': pad}
  for S in (2048, 1024):
    for k, a in (('d', D), ('n', N), ('mr', MR)):
      im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
      if S != A: im = im.resize((S, S), Image.LANCZOS)
      im.save(os.path.join(out, 'town_atlas_%d_%s.png' % (S, k)))
  json.dump({'size': A, 'cells': meta, 'source': 'Poly Haven CC0 scans + generated (town/atlas.py)'}, open(os.path.join(out, 'cells.json'), 'w'), indent=1)
  print('ATLAS_DONE', out, len(meta), 'cells')

if __name__ == '__main__':
  a = sys.argv[1:]; src = a[a.index('--src') + 1] if '--src' in a else os.path.join(a[0], 'src')
  build(a[0], src)
